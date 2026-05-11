<template>
  <div class="page-wrapper">
    <!-- 顶部导航栏 -->
    <div class="navbar">
      <div class="navbar-brand">
        <span class="brand-dot"></span>
        <span class="brand-name">Industrial Vision OS</span>
        <span class="brand-tag">AUDITOR</span>
      </div>
      <div class="navbar-user">
        <el-tag type="warning" size="small" class="role-badge">
          {{ roleLabel }}
        </el-tag>
        <span class="username">{{ currentUsername }}</span>
        <el-button text size="small" class="logout-btn" id="btn-logout-auditor" @click="handleLogout">
          <el-icon><SwitchButton /></el-icon>
          退出
        </el-button>
      </div>
    </div>

    <div class="dashboard-wrapper">
      <el-tabs v-model="activeTab" class="mlops-tabs" type="border-card">

      <el-tab-pane label="🛡️ 资产审计与封存" name="audit">
        <el-container class="workspace-layout">
          <el-aside width="320px" class="sidebar">
            <div class="sidebar-header">
              <h3>🛡️ 质检审计中心</h3>
              <p class="subtitle">仅显示 Pending Audit 状态</p>
            </div>
            <div class="image-list" v-loading="isLoadingList">
              <div v-if="imageList.length === 0" class="all-clear">
                <el-icon :size="40" color="#67C23A"><Select /></el-icon>
                <p>当前无积压任务</p>
              </div>
              <div
                v-for="item in imageList" :key="item.id"
                class="image-card" :class="{ active: currentImage && currentImage.id === item.id }"
                @click="selectAuditTask(item)"
              >
                <div class="card-info">
                  <span class="batch">{{ item.batch_number }}</span>
                  <el-tag type="warning" size="small">待审</el-tag>
                </div>
                <div class="card-meta">
                  <span class="model">{{ item.part_model }}</span>
                  <span class="time">{{ item.created_at }}</span>
                </div>
              </div>
            </div>
          </el-aside>

          <el-main class="main-canvas">
            <div v-if="!currentImage" class="empty-state">
              <el-empty description="请选择一项待审计任务" />
            </div>
            <div v-else class="audit-workspace">
              <div class="audit-toolbar">
                <span class="img-title">正在审核: {{ currentImage.batch_number }}</span>
                <div class="actions">
                  <el-button type="danger" plain @click="handleReview('reject')">❌ 打回重标</el-button>
                  <el-button type="success" @click="handleReview('approve')">✅ 审核通过，封存入库</el-button>
                </div>
              </div>
              <div class="canvas-wrapper" ref="wrapperRef" v-loading="isRendering">
                <canvas ref="canvasRef"></canvas>
              </div>
            </div>
          </el-main>
        </el-container>
      </el-tab-pane>

      <el-tab-pane label="🧪 模型演化沙盒 (MLOps)" name="sandbox">
        <div class="sandbox-layout">
          <!-- 左侧控制面板 -->
          <div class="sandbox-sidebar">
            <div class="stage-section" :class="{ active: sandboxView === 'augment' }" @click="sandboxView = 'augment'">
              <div class="stage-num">01</div>
              <div class="stage-info">
                <h4>数据增强阶段</h4>
                <p>提取高价值样本进行物理裂变</p>
              </div>
            </div>

            <div class="stage-section" :class="{ active: sandboxView === 'preview' }" @click="sandboxView = 'preview'">
              <div class="stage-num">02</div>
              <div class="stage-info">
                <h4>增强结果预览</h4>
                <p>查看增强样本与标注掩码</p>
              </div>
            </div>

            <div class="stage-section" :class="{ active: sandboxView === 'train' }" @click="sandboxView = 'train'">
              <div class="stage-num">03</div>
              <div class="stage-info">
                <h4>模型训练阶段</h4>
                <p>实例分割头微调与领域自适应</p>
              </div>
            </div>

            <div class="rollback-box">
              <el-button type="danger" plain icon="RefreshLeft" size="small" @click="handleRollback">
                一键回退至基础模型
              </el-button>
            </div>
          </div>

          <!-- 右侧内容展示区 -->
          <div class="sandbox-content">
            <!-- 数据增强预览与选择 -->
            <div v-if="sandboxView === 'augment'" class="augment-view">
              <div class="view-header">
                <h3>🖼️ 训练资产选取</h3>
                <div class="actions">
                  <el-button type="info" size="small" @click="selectAllTrainingReady">全选所有已封存</el-button>
                  <el-button type="primary" size="small" :loading="isAugmenting" :disabled="isAugmenting" @click="handleAugment">
                    🚀 开始增强 ({{ selectedAssets.length }}项)
                  </el-button>
                  <el-button v-if="isAugmenting" type="danger" size="small" plain @click="handleCancelAugment">
                    ⏹ 终止增强
                  </el-button>
                </div>
              </div>

              <!-- 增强进度面板 -->
              <div v-if="isAugmenting || augmentProgress > 0" class="augment-progress-panel">
                <div class="progress-header">
                  <span>📊 增强进度</span>
                  <span class="progress-text">{{ augmentProgress }}% ({{ augmentLog.length > 0 ? augmentLog[augmentLog.length - 1] : '初始化中...' }})</span>
                </div>
                <el-progress :percentage="augmentProgress" :stroke-width="8" :status="isAugmenting ? '' : 'success'" />
                <div class="progress-log" ref="augLogPanelRef">
                  <div v-for="(log, idx) in augmentLog" :key="idx" class="aug-log-line">{{ log }}</div>
                </div>
              </div>

              <div class="asset-grid" v-show="!isAugmenting">
                <div
                  v-for="asset in trainingReadyAssets"
                  :key="asset.id"
                  class="asset-card"
                  :class="{ selected: selectedAssets.includes(asset.id) }"
                  @click="toggleAssetSelection(asset.id)"
                >
                  <div class="asset-thumb-wrapper">
                    <canvas class="asset-thumb-canvas" :data-asset-id="asset.id" width="180" height="120"></canvas>
                  </div>
                  <div class="asset-meta">
                    <span>{{ asset.batch_number }}</span>
                    <el-checkbox :model-value="selectedAssets.includes(asset.id)" @change="toggleAssetSelection(asset.id)" @click.stop>&nbsp;</el-checkbox>
                  </div>
                </div>
                <el-empty v-if="trainingReadyAssets.length === 0" description="暂无可用于训练的已封存资产" />
              </div>
            </div>

            <!-- 模型训练状态与结果 -->
            <div v-if="sandboxView === 'train'" class="train-view">
              <div class="view-header">
                <h3>🚀 模型演化状态</h3>
                <el-button type="success" size="small" :loading="isTraining" :disabled="isTraining" @click="handleTrain">启动训练</el-button>
                <el-button v-if="isTraining" type="danger" size="small" plain @click="handleStopTrain">终止训练</el-button>
              </div>

              <!-- 效能大盘（上） -->
              <div class="metrics-panel">
                <!-- 硬件状态卡片 -->
                <div class="hw-cards">
                  <div class="hw-card">
                    <div class="hw-label">CPU</div>
                    <el-progress :percentage="hwMetrics.cpu_percent" :stroke-width="10" :color="hwMetrics.cpu_percent > 80 ? '#f56c6c' : '#409eff'" />
                    <div class="hw-val">{{ hwMetrics.cpu_percent }}%</div>
                  </div>
                  <div class="hw-card">
                    <div class="hw-label">内存</div>
                    <el-progress :percentage="hwMetrics.mem_percent" :stroke-width="10" :color="hwMetrics.mem_percent > 80 ? '#f56c6c' : '#67c23a'" />
                    <div class="hw-val">{{ hwMetrics.mem_used_gb }}G / {{ hwMetrics.mem_total_gb }}G</div>
                  </div>
                  <div v-for="gpu in hwMetrics.gpu" :key="gpu.id" class="hw-card">
                    <div class="hw-label">GPU {{ gpu.id }}: {{ gpu.name }}</div>
                    <el-progress :percentage="gpu.mem_percent" :stroke-width="10" :color="gpu.mem_percent > 80 ? '#f56c6c' : '#e6a23c'" />
                    <div class="hw-val">{{ gpu.mem_used }}G / {{ gpu.mem_total }}G</div>
                  </div>
                </div>

                <!-- 训练进度 -->
                <div class="train-progress-section">
                  <div class="progress-row">
                    <span class="progress-label">训练进度</span>
                    <span class="progress-info">{{ hwMetrics.training.current_epoch }} / {{ hwMetrics.training.total_epochs }} epochs</span>
                  </div>
                  <el-progress
                    :percentage="hwMetrics.training.total_epochs > 0 ? Math.round(hwMetrics.training.current_epoch / hwMetrics.training.total_epochs * 50) : 0"
                    :stroke-width="14"
                    :status="isTraining ? '' : (hasResult ? 'success' : '')"
                  />
                </div>

                <!-- 结果图表 -->
                <div class="chart-area" v-loading="isTraining && !hasResult">
                  <el-image
                    v-if="hasResult" :src="resultImageUrl"
                    :preview-src-list="[resultImageUrl]" fit="contain" class="result-img"
                  />
                  <div v-else class="chart-placeholder">
                    <span v-if="isTraining">训练进行中，结果图表将在训练完成后生成...</span>
                    <span v-else>点击「启动训练」开始模型微调</span>
                  </div>
                </div>

                <!-- 训练结果摘要 -->
                <div v-if="finalMetrics" class="final-metrics">
                  <div class="metric-card">
                    <div class="metric-val">{{ finalMetrics.total_epochs }}</div>
                    <div class="metric-label">总 Epoch</div>
                  </div>
                  <div class="metric-card highlight">
                    <div class="metric-val">{{ (finalMetrics.best_mAP50 * 100).toFixed(1) }}%</div>
                    <div class="metric-label">最佳 mAP50</div>
                  </div>
                  <div class="metric-card">
                    <div class="metric-val">Epoch {{ finalMetrics.best_epoch }}</div>
                    <div class="metric-label">最佳轮次</div>
                  </div>
                  <template v-for="(val, key) in finalMetrics" :key="key">
                    <div v-if="key.endsWith('loss')" class="metric-card">
                      <div class="metric-val">{{ Number(val).toFixed(4) }}</div>
                      <div class="metric-label">{{ key }}</div>
                    </div>
                  </template>
                </div>
              </div>

              <!-- 模型验收面板 -->
              <div v-if="hasCandidate && !isTraining" class="model-verify-panel">
                <div class="verify-header">
                  <h4>🔬 模型验收测试</h4>
                  <span class="verify-hint">选择一张图片测试新模型效果，满意后再部署上线</span>
                </div>
                <div class="verify-controls">
                  <el-select v-model="testImageId" placeholder="选择测试图片" size="small" style="width: 240px" filterable>
                    <el-option
                      v-for="asset in trainingReadyAssets"
                      :key="asset.id"
                      :label="`${asset.batch_number} (${asset.part_model})`"
                      :value="asset.id"
                    />
                  </el-select>
                  <el-button type="primary" size="small" :loading="isTestingInfer" :disabled="!testImageId" @click="handleTestInfer">
                    🧪 测试推理
                  </el-button>
                  <el-button type="success" size="small" :disabled="testDetections.length === 0" :loading="isDeploying" @click="handleDeploy">
                    ✅ 部署上线
                  </el-button>
                  <el-button type="danger" size="small" plain @click="handleDiscard">
                    ❌ 丢弃模型
                  </el-button>
                </div>

                <!-- 测试结果 -->
                <div v-if="testDetections.length > 0" class="test-results">
                  <div class="test-summary">
                    <el-tag v-for="(det, idx) in testDetections" :key="idx"
                      :type="det.label === 'pore' ? 'warning' : 'primary'"
                      size="small" style="margin: 2px;">
                      {{ det.label === 'pore' ? '气孔' : '裂缝' }} ({{ (det.confidence * 100).toFixed(0) }}%)
                    </el-tag>
                    <span class="test-count">共 {{ testDetections.length }} 个缺陷</span>
                  </div>
                </div>
                <div v-else-if="testImageId && !isTestingInfer" class="test-results">
                  <span style="color: #67c23a;">✅ 未检测到缺陷（或图片无缺陷）</span>
                </div>
              </div>

              <!-- 日志面板（下） -->
              <div class="log-panel">
                <div class="log-title">实时计算日志</div>
                <div class="log-content" ref="logContentRef">
                  <div v-for="(log, idx) in trainLogs" :key="idx" class="log-line">
                    <span class="log-time">[{{ log.time }}]</span>
                    <span class="log-text">{{ log.text }}</span>
                  </div>
                  <div v-if="isTraining" class="log-line typing">
                    <span class="cursor">_</span> 正在执行...
                  </div>
                </div>
              </div>
            </div>

            <!-- 增强结果预览 -->
            <div v-if="sandboxView === 'preview'" class="preview-view">
              <div class="view-header">
                <h3>🔍 最近一次增强资产</h3>
                <el-button type="primary" size="small" :loading="isLoadingPreview" @click="loadAugPreview">
                  刷新列表
                </el-button>
              </div>
              <el-table :data="augPreviews" stripe size="small" v-loading="isLoadingPreview" class="aug-table">
                <el-table-column prop="batch_number" label="资产批次" min-width="180" show-overflow-tooltip />
                <el-table-column prop="part_model" label="缺陷概要" min-width="160" show-overflow-tooltip />
                <el-table-column label="气孔" width="70" align="center">
                  <template #default="{ row }">
                    <el-tag v-if="row.pore_count > 0" size="small" type="warning">{{ row.pore_count }}</el-tag>
                    <span v-else style="color:#5a7a90">0</span>
                  </template>
                </el-table-column>
                <el-table-column label="裂缝" width="70" align="center">
                  <template #default="{ row }">
                    <el-tag v-if="row.crack_count > 0" size="small" type="primary">{{ row.crack_count }}</el-tag>
                    <span v-else style="color:#5a7a90">0</span>
                  </template>
                </el-table-column>
                <el-table-column prop="operator" label="业务员" width="100" align="center" />
                <el-table-column prop="auditor" label="审计员" width="100" align="center" />
                <el-table-column prop="created_at" label="创建时间" width="140" align="center" />
                <el-table-column label="操作" width="140" align="center" fixed="right">
                  <template #default="{ row }">
                    <div class="action-btns">
                      <el-button text size="small" type="primary" @click="viewAugAsset(row)">查看</el-button>
                      <el-button text size="small" type="danger" @click="handleDeleteAugAsset(row)">删除</el-button>
                    </div>
                  </template>
                </el-table-column>
              </el-table>
              <el-empty v-if="!isLoadingPreview && augPreviews.length === 0" description="暂无增强数据，请先执行数据增强" />
            </div>

            <!-- 增强资产查看弹窗 -->
            <el-dialog v-model="showAugViewDialog" title="增强资产预览" width="1000px" destroy-on-close>
              <div v-if="viewingAugAsset" style="height: 600px;">
                <AnnotationCanvas
                  :image-id="viewingAugAsset.id"
                  :image-url="`/api/v1/dataset/view/${viewingAugAsset.id}`"
                  :readonly="true"
                  readonly-tip="增强资产只读预览"
                />
              </div>
            </el-dialog>

            <!-- 默认初始页 -->
            <div v-if="sandboxView === 'intro'" class="intro-view">
              <el-result icon="info" title="模型演化控制台" sub-title="在此执行工业视觉模型的闭环迭代。第一步先通过数据增强扩充样本，第二步进行模型微调。">
                <template #extra>
                  <el-button type="primary" @click="sandboxView = 'augment'">进入数据增强</el-button>
                </template>
              </el-result>
            </div>
          </div>
        </div>
      </el-tab-pane>

      <el-tab-pane label="📦 资产管理大盘" name="manage">
        <div class="manage-container">
          <div class="toolbar-header">
            <h3>📦 资产全局视图</h3>
            <div style="display: flex; gap: 12px; align-items: center;">
              <el-input
                v-model="searchQuery"
                placeholder="搜索资产批次..."
                prefix-icon="Search"
                style="width: 200px"
                size="small"
                clearable
              />
              <el-select v-model="statusFilter" placeholder="全部状态" clearable style="width: 140px" size="small">
                <el-option label="待审核" value="pending_audit" />
                <el-option label="已驳回" value="rejected" />
                <el-option label="已封存" value="training_ready" />
                <el-option label="良品" value="good_sample" />
                <el-option label="增强资产" value="augmented" />
              </el-select>
              <el-button size="small" @click="fetchAllAssets" plain>
                <el-icon><RefreshRight /></el-icon>
              </el-button>
            </div>
          </div>

          <!-- 资产概览小卡片 -->
          <div class="asset-stats-grid">
            <div class="stat-mini-card">
              <span class="mini-label">总资产</span>
              <span class="mini-val" style="color: #409eff;">{{ allAssets.length }}</span>
            </div>
            <div class="stat-mini-card">
              <span class="mini-label">待审核</span>
              <span class="mini-val" style="color: #e6a23c;">{{ allAssets.filter(a => a.status === 'pending_audit').length }}</span>
            </div>
            <div class="stat-mini-card">
              <span class="mini-label">已封存</span>
              <span class="mini-val" style="color: #67c23a;">{{ allAssets.filter(a => a.status === 'training_ready' && !(a.batch_number && a.batch_number.startsWith('AUG-'))).length }}</span>
            </div>
            <div class="stat-mini-card">
              <span class="mini-label">良品</span>
              <span class="mini-val" style="color: #00d4aa;">{{ allAssets.filter(a => a.status === 'good_sample').length }}</span>
            </div>
            <div class="stat-mini-card">
              <span class="mini-label">增强资产</span>
              <span class="mini-val" style="color: #9b59b6;">{{ allAssets.filter(a => a.batch_number && a.batch_number.startsWith('AUG-')).length }}</span>
            </div>
          </div>

          <el-table :data="filteredAssets" stripe size="small" v-loading="isLoadingAssets" height="100%">
            <el-table-column prop="id" label="ID" width="70" align="center" />
            <el-table-column prop="batch_number" label="资产批次" min-width="150" show-overflow-tooltip />
            <el-table-column prop="part_model" label="工件型号" min-width="120" show-overflow-tooltip />
            <el-table-column prop="operator" label="业务员" width="100" align="center" />
            <el-table-column prop="auditor" label="审计员" width="100" align="center" />
            <el-table-column prop="status" label="状态" width="110" align="center">
              <template #default="{ row }">
                <el-tag v-if="row.batch_number && row.batch_number.startsWith('AUG-')" size="small" type="success">增强资产</el-tag>
                <el-tag v-else size="small" :type="getStatusType(row.status)">{{ statusLabel(row.status) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="创建时间" width="160" align="center" />
            <el-table-column label="操作" width="140" align="center">
              <template #default="{ row }">
                <el-button type="primary" size="small" plain @click="viewAsset(row)">查看</el-button>
                <el-button type="danger" size="small" plain @click="handleDeleteAsset(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-tab-pane>

      </el-tabs>
    </div>

    <!-- 资产查看弹窗 -->
    <el-dialog v-model="showViewDialog" title="资产详情预览" width="1000px" destroy-on-close>
      <div v-if="viewingImage" style="height: 600px;">
        <AnnotationCanvas 
          :image-id="viewingImage.id" 
          :image-url="`/api/v1/dataset/view/${viewingImage.id}`"
          :readonly="true" 
        />
      </div>
    </el-dialog>

    <!-- 增强结果预览已移至沙盒面板 preview 标签页 -->
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, nextTick, watch } from 'vue'
import { fabric } from 'fabric'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getPendingAuditList, getMaskData, reviewAnnotation, getAllAssets, deleteAsset } from '../api/audit.js'
import { triggerAugment, startTraining, stopTraining, getTrainStatus, getTrainMetrics, getTrainLogs, getAugPreview, getAugmentStatus, cancelAugment, testInfer, deployModel, discardModel, rollbackModel } from '../api/train.js'
import AnnotationCanvas from '../components/AnnotationCanvas.vue'
import AuditTab from '../components/AuditTab.vue'
import TrainPanel from '../components/TrainPanel.vue'
import AugmentPanel from '../components/AugmentPanel.vue'
import AssetManagePanel from '../components/AssetManagePanel.vue'
import ModelVerifyPanel from '../components/ModelVerifyPanel.vue'
import { useAuth } from '../composables/useAuth.js'
import { statusLabel, getStatusType } from '../utils/statusLabel.js'
import { handleError } from '../utils/handleError.js'

const { currentUsername, roleLabel, handleLogout } = useAuth()

const imageList = ref([])
const isLoadingList = ref(false)
const currentImage = ref(null)

const wrapperRef = ref(null)
const canvasRef = ref(null)
let fCanvas = null
let globalImageScale = 1.0
const isRendering = ref(false)

const fetchList = async () => {
  isLoadingList.value = true
  try {
    const res = await getPendingAuditList()
    imageList.value = res.data
  } catch (e) {
    console.error(e)
  } finally {
    isLoadingList.value = false
  }
}

// 加载灰度底图 -> 提取JSON -> 降维渲染掩码
const renderAuditView = async (imageId) => {
  isRendering.value = true
  if (fCanvas) {
    fCanvas.clear()
  } else {
    fCanvas = new fabric.Canvas(canvasRef.value, {
      width: wrapperRef.value.clientWidth,
      height: 750,
      selection: false
    })

    // 配置滚轮缩放与Alt拖拽平移 (与Operator保持一致，方便看清裂缝细节)
    fCanvas.on('mouse:wheel', function(opt) {
      let zoom = fCanvas.getZoom() * (0.999 ** opt.e.deltaY)
      if (zoom > 20) zoom = 20; if (zoom < 0.1) zoom = 0.1
      fCanvas.zoomToPoint({ x: opt.e.offsetX, y: opt.e.offsetY }, zoom)
      opt.e.preventDefault()
    })
    fCanvas.on('mouse:down', function(opt) {
      if (opt.e.altKey) {
        this.isDragging = true
        this.lastPosX = opt.e.clientX; this.lastPosY = opt.e.clientY
      }
    })
    fCanvas.on('mouse:move', function(opt) {
      if (this.isDragging) {
        let vpt = this.viewportTransform
        vpt[4] += opt.e.clientX - this.lastPosX; vpt[5] += opt.e.clientY - this.lastPosY
        this.requestRenderAll()
        this.lastPosX = opt.e.clientX; this.lastPosY = opt.e.clientY
      }
    })
    fCanvas.on('mouse:up', function() { this.isDragging = false })
  }

  // 1. 加载底层原图
  const imgUrl = `/api/v1/dataset/view/${imageId}`
  fabric.Image.fromURL(imgUrl, async (img) => {
    globalImageScale = fCanvas.width / img.width
    img.set({
      left: 0, top: 0, scaleX: globalImageScale, scaleY: globalImageScale,
      selectable: false, evented: false
    })
    fCanvas.add(img)
    fCanvas.sendToBack(img)

    // 2. 加载后端JSON掩码并实施降维映射
    try {
      const res = await getMaskData(imageId)
      const polygons = res.data

      polygons.forEach(poly => {
        // poly.points 是 4096 尺度的 [[x,y], [x,y]]
        const mappedPoints = poly.points.map(p => ({
          x: p[0] * globalImageScale,
          y: p[1] * globalImageScale
        }))

        const maskPolygon = new fabric.Polygon(mappedPoints, {
          fill: 'rgba(50, 205, 50, 0.4)', // 审计态使用安全的半透明绿色
          stroke: '#32CD32',
          strokeWidth: 2,
          selectable: false, // 审计员只能看，不能改
          evented: false,
          objectCaching: false // 关闭对象缓存，防止复杂多边形被引擎静默裁剪
        })
        fCanvas.add(maskPolygon)

        // 缺陷类型标签
        if (mappedPoints.length > 0) {
          const isCrack = poly.label === 'crack'
          const labelText = isCrack ? '裂缝' : '气孔'
          const labelColor = isCrack ? '#00BFFF' : '#FFA500'
          const pt = mappedPoints[0]
          const text = new fabric.Text(labelText, {
            left: pt.x + 4, top: pt.y - 16,
            fontSize: 13, fontWeight: 'bold',
            fill: labelColor, backgroundColor: 'rgba(0,0,0,0.5)',
            padding: 2, selectable: false, evented: false
          })
          fCanvas.add(text)
        }
      })
      fCanvas.renderAll()
    } catch (e) {
      ElMessage.error('掩码读取失败')
    } finally {
      isRendering.value = false
    }
  }, { crossOrigin: 'anonymous' })
}

// MLOps沙盒控制变量
const activeTab = ref('audit')
const isTraining = ref(false)
const hasResult = ref(false) // 默认不显示图片
const resultImageUrl = ref('') // 初始为空
let pollingTimer = null
let metricsTimer = null
let logTimer = null
let augmentTimer = null

// 硬件与训练指标
const hwMetrics = ref({
  cpu_percent: 0,
  mem_used_gb: 0,
  mem_total_gb: 0,
  mem_percent: 0,
  gpu: [],
  training: { epochs: [], current_epoch: 0, total_epochs: 50 }
})

const fetchMetrics = async () => {
  try {
    const res = await getTrainMetrics()
    hwMetrics.value = {
      cpu_percent: res.cpu_percent || 0,
      mem_used_gb: res.mem_used_gb || 0,
      mem_total_gb: res.mem_total_gb || 0,
      mem_percent: res.mem_percent || 0,
      gpu: res.gpu || [],
      training: res.training || { epochs: [], current_epoch: 0, total_epochs: 100 }
    }
  } catch (e) {
    // 静默失败
  }
}
const isAugmenting = ref(false)
const augmentProgress = ref(0)
const augmentLog = ref([])
const augmentMsg = ref('')
const selectedAssets = ref([])
const sandboxView = ref('intro')
const trainLogs = ref([])
const logContentRef = ref(null)
const finalMetrics = ref(null)
let lastLogIndex = 0

// 模型验收
const hasCandidate = ref(false)
const testImageId = ref(null)
const testDetections = ref([])
const isTestingInfer = ref(false)
const isDeploying = ref(false)
const augLogPanelRef = ref(null)

const trainingReadyAssets = computed(() => {
  return allAssets.value.filter(a => a.status === 'training_ready')
})

const selectAllTrainingReady = () => {
  selectedAssets.value = trainingReadyAssets.value.map(a => a.id)
}

const toggleAssetSelection = (id) => {
  const index = selectedAssets.value.indexOf(id)
  if (index > -1) {
    selectedAssets.value.splice(index, 1)
  } else {
    selectedAssets.value.push(id)
  }
}

const addLog = (text) => {
  const time = new Date().toLocaleTimeString()
  trainLogs.value.push({ time, text })
  nextTick(() => {
    if (logContentRef.value) {
      logContentRef.value.scrollTop = logContentRef.value.scrollHeight
    }
  })
}

const fetchLogs = async () => {
  try {
    const res = await getTrainLogs()
    const logs = res.logs || []
    if (logs.length > lastLogIndex) {
      const newLines = logs.slice(lastLogIndex)
      newLines.forEach(line => {
        const time = new Date().toLocaleTimeString()
        trainLogs.value.push({ time, text: line })
      })
      lastLogIndex = logs.length
      nextTick(() => {
        if (logContentRef.value) {
          logContentRef.value.scrollTop = logContentRef.value.scrollHeight
        }
      })
    }
  } catch (e) {
    // 静默失败
  }
}

// ── 资产管理大盘 ──────────────────────────────────────────────────
const allAssets = ref([])
const isLoadingAssets = ref(false)
const showViewDialog = ref(false)
const viewingImage = ref(null)
const statusFilter = ref('')
const searchQuery = ref('')

const filteredAssets = computed(() => {
  let list = allAssets.value
  if (statusFilter.value) {
    if (statusFilter.value === 'augmented') {
      list = list.filter(a => a.batch_number.startsWith('AUG-'))
    } else {
      list = list.filter(a => a.status === statusFilter.value)
    }
  }
  if (searchQuery.value) {
    const q = searchQuery.value.toLowerCase()
    list = list.filter(a => a.batch_number.toLowerCase().includes(q))
  }
  return list
})

const fetchAllAssets = async () => {
  isLoadingAssets.value = true
  try {
    const res = await getAllAssets()
    allAssets.value = res.data
  } catch (e) {
    console.error(e)
  } finally {
    isLoadingAssets.value = false
  }
}

const handleDeleteAsset = async (row) => {
  try {
    await ElMessageBox.confirm(`确定要物理删除资产 ${row.batch_number} 吗？此操作不可逆！`, '危险操作确认', {
      confirmButtonText: '强制删除',
      cancelButtonText: '取消',
      type: 'error',
      confirmButtonClass: 'el-button--danger'
    })
    await deleteAsset(row.id)
    ElMessage.success('资产已彻底删除')
    // 刷新大盘列表和待审核列表（防误删正在审核中的）
    fetchAllAssets()
    fetchList()
  } catch (e) { handleError(e) }
}

const viewAsset = (row) => {
  viewingImage.value = row
  showViewDialog.value = true
}

watch(activeTab, (val) => {
  if (val === 'manage' || val === 'sandbox') {
    fetchAllAssets()
  } else if (val === 'audit') {
    fetchList()
  }
})

watch(sandboxView, (val) => {
  if (val === 'augment') {
    nextTick(() => renderAssetThumbnails())
  } else if (val === 'preview') {
    loadAugPreview()
  } else if (val === 'train') {
    checkInitialStatus()
    fetchLogs()
  }
})

watch(allAssets, () => {
  if (sandboxView.value === 'augment') {
    nextTick(() => renderAssetThumbnails())
  }
})

// 轮询训练状态
const pollStatus = async () => {
  try {
    const res = await getTrainStatus()
    isTraining.value = res.status
    hasCandidate.value = res.has_candidate || false
    if (!res.status && res.progress === 'completed') {
      ElMessage.success('🎉 模型微调完成！请进行模型验收测试')
      resultImageUrl.value = '/api/v1/train/result-image?t=' + new Date().getTime()
      hasResult.value = true
      finalMetrics.value = res.final_metrics || null
      if (metricsTimer) { clearInterval(metricsTimer); metricsTimer = null }
      if (logTimer) { clearInterval(logTimer); logTimer = null }
      fetchLogs()
    } else if (!res.status && res.progress === 'cancelled') {
      ElMessage.warning('⚠️ 训练已终止，已收割当前最佳权重')
      resultImageUrl.value = '/api/v1/train/result-image?t=' + new Date().getTime()
      hasResult.value = true
      finalMetrics.value = res.final_metrics || null
      if (metricsTimer) { clearInterval(metricsTimer); metricsTimer = null }
      if (logTimer) { clearInterval(logTimer); logTimer = null }
      fetchLogs()
    }
  } catch (e) {
    console.error(e)
  }
}

const pollAugmentStatus = async () => {
  try {
    const res = await getAugmentStatus()
    augmentProgress.value = res.progress
    augmentLog.value = res.log || []
    augmentMsg.value = res.msg || ''

    if (!res.is_running && res.progress > 0) {
      // 增强完成
      isAugmenting.value = false
      if (augmentTimer) clearInterval(augmentTimer)
      augmentTimer = null

      if (res.msg) {
        ElMessage.success('🎉 ' + res.msg)
      }
      // 拉取预览并切换到预览标签
      sandboxView.value = 'preview'
    } else if (res.msg && res.msg.includes('错误') || res.msg.includes('崩溃')) {
      // 增强出错
      isAugmenting.value = false
      if (augmentTimer) clearInterval(augmentTimer)
      augmentTimer = null
      ElMessage.error(res.msg)
    }
  } catch (e) {
    console.error(e)
  }
}

// ── 增强资产预览 ─────────────────────────────────────────────
const isLoadingPreview = ref(false)
const augPreviews = ref([])
const showAugViewDialog = ref(false)
const viewingAugAsset = ref(null)

const loadAugPreview = async () => {
  isLoadingPreview.value = true
  try {
    const res = await getAugPreview()
    augPreviews.value = res.data || []
  } catch (e) {
    console.error('加载增强预览失败', e)
    augPreviews.value = []
  } finally {
    isLoadingPreview.value = false
  }
}

const viewAugAsset = (row) => {
  viewingAugAsset.value = row
  showAugViewDialog.value = true
}

const handleDeleteAugAsset = async (row) => {
  try {
    await ElMessageBox.confirm(`确定要删除增强资产 ${row.batch_number} 吗？`, '删除确认', {
      confirmButtonText: '确认删除',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await deleteAsset(row.id)
    ElMessage.success('增强资产已删除')
    loadAugPreview()
    fetchAllAssets()
  } catch (e) { handleError(e) }
}

const renderAssetThumbnails = async () => {
  await nextTick()
  const canvasEls = document.querySelectorAll('.asset-thumb-canvas')
  if (!canvasEls.length) return

  canvasEls.forEach(async (canvasEl) => {
    const assetId = parseInt(canvasEl.dataset.assetId)
    const ctx = canvasEl.getContext('2d')

    // 加载底图
    const img = new Image()
    img.crossOrigin = 'anonymous'
    img.onload = async () => {
      const scale = Math.min(canvasEl.width / img.width, canvasEl.height / img.height)
      const dx = (canvasEl.width - img.width * scale) / 2
      const dy = (canvasEl.height - img.height * scale) / 2
      ctx.clearRect(0, 0, canvasEl.width, canvasEl.height)
      ctx.drawImage(img, dx, dy, img.width * scale, img.height * scale)

      // 加载标注掩码
      try {
        const res = await getMaskData(assetId)
        const polygons = res.data || []
        polygons.forEach(poly => {
          const isCrack = poly.label === 'crack'
          ctx.beginPath()
          let firstPx = 0, firstPy = 0
          poly.points.forEach((pt, i) => {
            const px = dx + (typeof pt[0] === 'number' ? pt[0] : pt.x) * scale
            const py = dy + (typeof pt[1] === 'number' ? pt[1] : pt.y) * scale
            if (i === 0) { firstPx = px; firstPy = py; ctx.moveTo(px, py) }
            else ctx.lineTo(px, py)
          })
          ctx.closePath()
          ctx.fillStyle = isCrack ? 'rgba(0, 191, 255, 0.35)' : 'rgba(230, 162, 60, 0.35)'
          ctx.fill()
          ctx.strokeStyle = isCrack ? '#00BFFF' : '#E6A23C'
          ctx.lineWidth = 1.5
          ctx.stroke()
          // 缺陷类型标签
          ctx.font = 'bold 11px sans-serif'
          ctx.fillStyle = isCrack ? '#00BFFF' : '#E6A23C'
          ctx.fillText(isCrack ? '裂缝' : '气孔', firstPx + 3, firstPy - 4)
        })
      } catch (e) { /* 无标注数据则只显示底图 */ }
    }
    img.src = `/api/v1/dataset/view/${assetId}`
  })
}

const handleAugment = async () => {
  try {
    isAugmenting.value = true
    augmentProgress.value = 0
    augmentLog.value = []
    augmentMsg.value = ''
    const payload = { selected_ids: selectedAssets.value }
    const res = await triggerAugment(payload)
    ElMessage.info(res.msg)

    // 开启轮询，每2秒查一次状态
    augmentTimer = setInterval(pollAugmentStatus, 2000)
  } catch (e) {
    console.error(e)
    isAugmenting.value = false
  }
}

const handleCancelAugment = async () => {
  try {
    await cancelAugment()
    augmentLog.value.push('已发送取消指令，正在安全终止...')
    ElMessage.info('取消指令已发送')
  } catch (e) {
    console.error(e)
  }
}

const handleTrain = async () => {
  try {
    const res = await startTraining()
    ElMessage.success(res.msg)
    isTraining.value = true
    hasResult.value = false
    finalMetrics.value = null
    hasCandidate.value = false
    testDetections.value = []
    trainLogs.value = []
    lastLogIndex = 0

    // 开启轮询：状态5s、硬件2s、日志2s
    pollingTimer = setInterval(pollStatus, 5000)
    metricsTimer = setInterval(fetchMetrics, 2000)
    logTimer = setInterval(fetchLogs, 2000)
    fetchMetrics()
    fetchLogs()
  } catch (e) { handleError(e, { silent: true }) }
}

const handleStopTrain = async () => {
  try {
    await ElMessageBox.confirm('确定要终止训练吗？当前 epoch 会正常结束后停止。', '终止确认', {
      type: 'warning',
      confirmButtonText: '确定终止',
      cancelButtonText: '继续训练'
    })
    const res = await stopTraining()
    ElMessage.warning(res.msg)
    addLog('⚠️ 已发送终止信号，训练将在当前 epoch 结束后停止...')
  } catch (e) { handleError(e) }
}

const handleTestInfer = async () => {
  if (!testImageId.value) {
    ElMessage.warning('请先选择一张测试图片')
    return
  }
  isTestingInfer.value = true
  testDetections.value = []
  try {
    const res = await testInfer(testImageId.value)
    testDetections.value = res.detections || []
    ElMessage.success(`推理完成，检测到 ${res.count} 个缺陷`)
  } catch (e) {
    ElMessage.error('推理失败: ' + (e.response?.data?.detail || e.message))
  } finally {
    isTestingInfer.value = false
  }
}

const handleDeploy = async () => {
  try {
    await ElMessageBox.confirm('确定将新模型部署为生产模型吗？这将替换当前使用的模型。', '部署确认', {
      type: 'warning',
      confirmButtonText: '确认部署',
      cancelButtonText: '再想想'
    })
    const res = await deployModel()
    ElMessage.success(res.msg)
    hasCandidate.value = false
    testDetections.value = []
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage.error('部署失败: ' + (e.response?.data?.detail || e.message))
    }
  }
}

const handleDiscard = async () => {
  try {
    await ElMessageBox.confirm('确定丢弃新模型吗？当前生产模型将保持不变。', '丢弃确认', {
      type: 'warning',
      confirmButtonText: '确认丢弃',
      cancelButtonText: '再想想'
    })
    const res = await discardModel()
    ElMessage.info(res.msg)
    hasCandidate.value = false
    testDetections.value = []
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage.error('操作失败: ' + (e.response?.data?.detail || e.message))
    }
  }
}

const handleRollback = async () => {
  try {
    await ElMessageBox.confirm('确定要清除物理挂载的微调权重，并回退至基础模型吗？', '回退确认', {
      type: 'warning'
    })
    const res = await rollbackModel()
    ElMessage.success(res.msg)
  } catch (e) { handleError(e) }
}

const selectAuditTask = async (item) => {
  currentImage.value = item
  await nextTick()
  renderAuditView(item.id)
}

const handleReview = (action) => {
  const isApprove = action === 'approve'
  ElMessageBox.prompt(
    isApprove ? '确认无误？请输入通过意见 (选填)' : '请输入打回原因 (必填)',
    isApprove ? '封存入库' : '打回重标',
    {
      confirmButtonText: '执行',
      cancelButtonText: '取消',
      inputPattern: isApprove ? null : /\S+/,
      inputErrorMessage: '打回操作必须填写意见！'
    }
  ).then(async ({ value }) => {
    try {
      await reviewAnnotation(currentImage.value.id, action, value || '')
      ElMessage.success(isApprove ? '已封存入高质量数据集' : '已打回业务员重标')
      currentImage.value = null
      fCanvas.clear()
      fetchList() // 刷新列表
    } catch (error) {
      console.error('审计割接失败', error)
    }
  }).catch(() => {})
}

// 初始化探针函数
const checkInitialStatus = async () => {
  try {
    const res = await getTrainStatus()
    isTraining.value = res.status
    hasCandidate.value = res.has_candidate || false
    if (res.has_result && !res.status) {
      hasResult.value = true
      resultImageUrl.value = '/api/v1/train/result-image?t=' + new Date().getTime()
    }
    if (res.final_metrics && !res.status) {
      finalMetrics.value = res.final_metrics
    }
  } catch (e) {
    console.error(e)
  }
}

onMounted(() => {
  fetchList()
  checkInitialStatus() // 挂载时静默检查
})

onUnmounted(() => {
  if (pollingTimer) clearInterval(pollingTimer)
  if (metricsTimer) clearInterval(metricsTimer)
  if (logTimer) clearInterval(logTimer)
  if (augmentTimer) clearInterval(augmentTimer)
})
</script>

<style scoped>
/* 样式与Workspace保持一致 */
.workspace-layout { height: 95vh; background-color: #121212; border: 1px solid #333; border-radius: 8px;}
.sidebar { background-color: #1E1E1E; border-right: 1px solid #333; display: flex; flex-direction: column;}
.sidebar-header { padding: 20px; border-bottom: 1px solid #333; color: #E5EAF3;}
.subtitle { font-size: 12px; color: #E6A23C; margin: 0;}
.image-list { flex: 1; overflow-y: auto; padding: 10px;}
.image-card { background-color: #2A2A2B; border: 1px solid transparent; border-radius: 6px; padding: 12px; margin-bottom: 10px; cursor: pointer;}
.image-card.active { border-color: #67C23A; background-color: rgba(103, 194, 58, 0.1);}
.card-info, .card-meta { display: flex; justify-content: space-between; margin-bottom: 8px; color: #E5EAF3; font-size: 13px;}
.all-clear { display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100px; color: #909399;}
.main-canvas { padding: 20px; display: flex; flex-direction: column; background-color: #000;}
.audit-workspace { display: flex; flex-direction: column; height: 100%; gap: 15px;}
.audit-toolbar { display: flex; justify-content: space-between; align-items: center; padding: 10px 20px; background-color: #1A1A1A; border-radius: 6px;}
.img-title { color: #E5EAF3; font-weight: bold;}
.canvas-wrapper { flex: 1; border: 2px solid #4C4D4F; border-radius: 8px; overflow: hidden; background-color: #1A1A1A;}

.page-wrapper {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background-color: #0f1623;
}

/* 导航栏 */
.navbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  height: 52px;
  flex-shrink: 0;
  background-color: #152030;
  border-bottom: 1px solid rgba(230, 162, 60, 0.15);
}

.navbar-brand { display: flex; align-items: center; gap: 10px; }

.brand-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #e6a23c;
  box-shadow: 0 0 8px rgba(230, 162, 60, 0.8);
  animation: breathe 2s ease-in-out infinite;
}

@keyframes breathe {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}

.brand-name { font-size: 14px; font-weight: 600; color: #c8e6f7; letter-spacing: 1px; }
.brand-tag {
  font-size: 10px; font-weight: 700; color: rgba(230, 162, 60, 0.6);
  letter-spacing: 2px; border: 1px solid rgba(230, 162, 60, 0.25);
  padding: 1px 6px; border-radius: 3px;
}
.navbar-user { display: flex; align-items: center; gap: 12px; }
.username { font-size: 13px; color: #8ba8be; }
.role-badge {
  background-color: rgba(180, 100, 0, 0.2) !important;
  border-color: rgba(230, 162, 60, 0.3) !important;
  color: #e6a23c !important;
}
.logout-btn { color: #6b8a9a !important; font-size: 13px; transition: color 0.2s; }
.logout-btn:hover { color: #ff6b6b !important; }

/* 主内容区 */
.dashboard-wrapper { flex: 1; padding: 10px; background-color: #0f1623; overflow: hidden; box-sizing: border-box; }
.mlops-tabs { background-color: #16212e; border: 1px solid #2e4055; height: 100%; }
:deep(.el-tabs__item) { color: #6a8eaa; }
:deep(.el-tabs__item.is-active) { color: #4090cc; }
/* 审计区 */
.workspace-layout { height: 100%; background-color: #16212e; border: 1px solid #2e4055; border-radius: 8px;}
.sidebar { background-color: #1c2b3a; border-right: 1px solid #2e4055; display: flex; flex-direction: column;}
.sidebar-header { padding: 20px; border-bottom: 1px solid #2e4055; color: #c0d8f0;}
.subtitle { font-size: 12px; color: #c07828; margin: 0;}
.image-list { flex: 1; overflow-y: auto; padding: 10px;}
.image-card { background-color: #233040; border: 1px solid transparent; border-radius: 6px; padding: 12px; margin-bottom: 10px; cursor: pointer;}
.image-card.active { border-color: #67C23A; background-color: rgba(103, 194, 58, 0.1);}
.card-info, .card-meta { display: flex; justify-content: space-between; margin-bottom: 8px; color: #c0d8f0; font-size: 13px;}
.all-clear { display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100px; color: #5a7a90;}
.main-canvas { padding: 20px; display: flex; flex-direction: column; background-color: #0f1623;}
.audit-workspace { display: flex; flex-direction: column; height: 100%; gap: 15px;}
.audit-toolbar { display: flex; justify-content: space-between; align-items: center; padding: 10px 20px; background-color: #1c2b3a; border-radius: 6px;}
.img-title { color: #c0d8f0; font-weight: bold;}
.canvas-wrapper { flex: 1; border: 2px solid #2e4055; border-radius: 8px; overflow: hidden; background-color: #1c2b3a;}
/* 沙盒布局 */
h3 { color: #E5EAF3; margin-top: 0; }
.desc { color: #909399; font-size: 13px; margin-bottom: 20px; line-height: 1.6; }
.status-pulse { margin-top: 20px; color: #E6A23C; font-size: 14px; display: flex; align-items: center; }
.pulse-dot { display: inline-block; width: 10px; height: 10px; background-color: #E6A23C; border-radius: 50%; margin-right: 10px; animation: pulse 1.5s infinite; }
@keyframes pulse { 0% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(230, 162, 60, 0.7); } 70% { transform: scale(1); box-shadow: 0 0 0 10px rgba(230, 162, 60, 0); } 100% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(230, 162, 60, 0); } }

/* 资产大盘 */
.manage-container { height: 85vh; background-color: #16212e; padding: 24px; border-radius: 12px; border: 1px solid rgba(255,255,255,0.08); display: flex; flex-direction: column; overflow: hidden; box-shadow: 0 8px 32px rgba(0,0,0,0.3); }
.toolbar-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
.toolbar-header h3 { color: #c0d8f0; margin: 0; font-size: 18px; font-weight: 600; }

.asset-stats-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 20px; }
.stat-mini-card { background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); padding: 12px 20px; border-radius: 8px; display: flex; justify-content: space-between; align-items: center; }
.mini-label { color: #8ba8be; font-size: 13px; }
.mini-val { font-size: 20px; font-weight: 700; }

/* MLOps Sandbox Layout */
.sandbox-layout { display: flex; height: calc(100vh - 180px); background: #111b27; margin: -20px; }
.sandbox-sidebar { width: 280px; border-right: 1px solid rgba(255,255,255,0.05); padding: 20px; background: #0d1620; display: flex; flex-direction: column; }
.sandbox-content { flex: 1; padding: 30px; overflow-y: auto; }

.stage-section { display: flex; align-items: center; padding: 16px; border-radius: 12px; cursor: pointer; margin-bottom: 12px; transition: all 0.3s; border: 1px solid transparent; }
.stage-section:hover { background: rgba(64, 158, 255, 0.05); }
.stage-section.active { background: rgba(64, 158, 255, 0.1); border-color: rgba(64, 158, 255, 0.3); }
.stage-num { font-size: 24px; font-weight: 800; color: rgba(255,255,255,0.1); margin-right: 16px; }
.active .stage-num { color: #409eff; }
.stage-info h4 { margin: 0; color: #fff; font-size: 15px; }
.stage-info p { margin: 4px 0 0; font-size: 11px; color: #6a8eaa; }

.rollback-box { margin-top: auto; padding-top: 20px; border-top: 1px solid rgba(255,255,255,0.05); }

.view-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 25px; }
.view-header h3 { margin: 0; color: #fff; font-size: 20px; font-weight: 600; }

.asset-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 15px; }
.asset-card { background: #1a2634; border-radius: 8px; overflow: hidden; border: 2px solid transparent; cursor: pointer; transition: 0.3s; }
.asset-card:hover { transform: translateY(-3px); }
.asset-card.selected { border-color: #409eff; box-shadow: 0 0 15px rgba(64, 158, 255, 0.3); }
.asset-card .el-image { width: 100%; height: 120px; }
.asset-thumb-wrapper { width: 100%; height: 120px; background: #0a1118; display: flex; align-items: center; justify-content: center; }
.asset-thumb-canvas { width: 100%; height: 120px; }
.asset-meta { padding: 8px 12px; display: flex; justify-content: space-between; align-items: center; font-size: 12px; color: #b8d0e4; }

/* 训练视图 */
.train-view { display: flex; flex-direction: column; height: 100%; gap: 16px; }

.metrics-panel { background: #0d1620; border-radius: 8px; border: 1px solid rgba(255,255,255,0.06); padding: 20px; display: flex; flex-direction: column; gap: 20px; }
.hw-cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 14px; }
.hw-card { background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); border-radius: 8px; padding: 14px 16px; }
.hw-label { color: #8ba8be; font-size: 12px; margin-bottom: 8px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.hw-val { color: #c0d8f0; font-size: 13px; margin-top: 6px; text-align: right; }

.train-progress-section { padding: 0 4px; }
.progress-row { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
.progress-label { color: #c0d8f0; font-size: 14px; font-weight: 500; }
.progress-info { color: #6a8eaa; font-size: 13px; }

.chart-area { flex: 1; min-height: 200px; background: #0a1118; border-radius: 6px; display: flex; align-items: center; justify-content: center; overflow: hidden; }
.chart-area .result-img { max-width: 100%; max-height: 320px; }
.chart-placeholder { color: #5a7a90; font-size: 14px; }

.final-metrics { display: flex; gap: 12px; flex-wrap: wrap; margin-top: 12px; }
.metric-card { background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); border-radius: 8px; padding: 12px 18px; min-width: 100px; text-align: center; }
.metric-card.highlight { border-color: #67c23a; background: rgba(103,194,58,0.08); }
.metric-val { font-size: 20px; font-weight: 700; color: #e5eaf3; }
.metric-label { font-size: 11px; color: #6a8eaa; margin-top: 4px; }

.model-verify-panel { background: rgba(64,158,255,0.06); border: 1px solid rgba(64,158,255,0.2); border-radius: 8px; padding: 16px 20px; }
.verify-header { display: flex; align-items: baseline; gap: 12px; margin-bottom: 12px; }
.verify-header h4 { margin: 0; color: #e5eaf3; font-size: 15px; }
.verify-hint { color: #6a8eaa; font-size: 12px; }
.verify-controls { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; margin-bottom: 12px; }
.test-results { padding: 8px 0; }
.test-summary { display: flex; align-items: center; flex-wrap: wrap; gap: 4px; }
.test-count { color: #6a8eaa; font-size: 12px; margin-left: 8px; }

.log-panel { background: #0a1118; border-radius: 8px; border: 1px solid rgba(255,255,255,0.05); display: flex; flex-direction: column; overflow: hidden; min-height: 180px; max-height: 300px; }
.log-title { padding: 10px 16px; background: #141e29; color: #6a8eaa; font-size: 12px; border-bottom: 1px solid rgba(255,255,255,0.05); }
.log-content { flex: 1; padding: 16px; font-family: 'Courier New', Courier, monospace; font-size: 12px; overflow-y: auto; color: #4db3ff; }
.log-line { margin-bottom: 6px; }
.log-time { color: #3a5b77; margin-right: 8px; }
.typing .cursor { animation: blink 1s infinite; }
@keyframes blink { 50% { opacity: 0; } }

/* Augment Progress Panel */
.augment-progress-panel { background: #0a1118; border-radius: 8px; border: 1px solid rgba(255,255,255,0.05); padding: 20px; margin-bottom: 20px; }
.progress-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; color: #fff; font-size: 14px; }
.progress-text { font-size: 12px; color: #6a8eaa; }
.progress-log { margin-top: 12px; max-height: 120px; overflow-y: auto; font-family: 'Courier New', Courier, monospace; font-size: 11px; color: #4db3ff; }
.aug-log-line { padding: 2px 0; border-bottom: 1px solid rgba(255,255,255,0.03); }

/* Augmentation Preview */
.preview-view { padding: 0; display: flex; flex-direction: column; height: 100%; }
.preview-view .view-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
.preview-view .view-header h3 { margin: 0; font-size: 16px; color: #dde8f4; }
.aug-table { flex: 1; }
.aug-table :deep(.el-table) { --el-table-bg-color: #fff; --el-table-tr-bg-color: #fff; --el-table-header-bg-color: #f5f7fa; --el-table-row-hover-bg-color: #f0f5ff; --el-table-border-color: #e4e7ed; --el-table-text-color: #303133; --el-table-header-text-color: #606266; }
.aug-table :deep(.el-table__header th) { background-color: #f5f7fa; color: #606266; }
.aug-table :deep(.el-table__body td) { color: #303133; }
.action-btns { display: flex; gap: 4px; justify-content: center; }

</style>