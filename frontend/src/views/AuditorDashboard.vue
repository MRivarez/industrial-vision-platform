<template>
  <AppShell page-title="审计与训练中心" :hide-nav="true" :hide-sidebar="true">
    <div class="auditor-page">
      <div class="dashboard-panel">
        <div class="dashboard-panel-head">
          <div>
            <div class="panel-kicker">Quality control & MLOps</div>
            <h2>资产审计、训练演化与全局管理</h2>
          </div>
          <div class="panel-head-meta">
            <div class="meta-chip">
              <span class="meta-dot"></span>
              <span>审计链路在线</span>
            </div>
            <div class="meta-chip subtle">YOLO 与 U-Net 双路线并行</div>
          </div>
        </div>

        <el-tabs v-model="activeTab" class="mlops-tabs">
          <el-tab-pane label="🛡️ 资产审计与封存" name="audit">
            <div class="tab-section">
              <div class="tab-summary-grid">
                <div class="summary-card">
                  <span>当前积压</span>
                  <strong>{{ imageList.length }}</strong>
                  <small>Pending Audit 任务池</small>
                </div>
                <div class="summary-card">
                  <span>当前选中</span>
                  <strong>{{ currentImage ? currentImage.batch_number : '--' }}</strong>
                  <small>{{ currentImage ? currentImage.part_model : '请选择左侧资产' }}</small>
                </div>
                <div class="summary-card accent">
                  <span>审计操作</span>
                  <strong>{{ currentImage ? '可执行' : '待选择' }}</strong>
                  <small>通过封存 / 驳回复标</small>
                </div>
              </div>

              <el-container class="workspace-layout">
                <el-aside width="320px" class="sidebar">
                  <div class="sidebar-header">
                    <div>
                      <div class="section-kicker">Audit queue</div>
                      <h3>质检审计中心</h3>
                    </div>
                    <p class="subtitle">仅展示待审核资产，优先清理当前积压</p>
                  </div>

                  <div class="audit-overview-sidebar">
                    <div class="overview-card warning compact">
                      <span class="overview-label">待审核任务</span>
                      <strong>{{ imageList.length }}</strong>
                      <small>等待质检员完成封存决策</small>
                    </div>
                    <div class="overview-card success compact">
                      <span class="overview-label">训练资产</span>
                      <strong>{{ trainingReadyAssets.length }}</strong>
                      <small>已通过审计，可进入增强与训练</small>
                    </div>
                    <div class="overview-card info compact">
                      <span class="overview-label">增强资产</span>
                      <strong>{{ augmentedAssetCount }}</strong>
                      <small>来自最近一次数据增强流水线</small>
                    </div>
                    <div class="overview-card primary compact">
                      <span class="overview-label">候选模型</span>
                      <strong>{{ activeCandidateCount }}</strong>
                      <small>YOLO / U-Net 待验收与待部署</small>
                    </div>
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
                      <div>
                        <div class="section-kicker">Review workspace</div>
                        <span class="img-title">正在审核：{{ currentImage.batch_number }}</span>
                      </div>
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
            </div>
          </el-tab-pane>

          <el-tab-pane label="🧪 模型演化沙盒" name="sandbox">
            <div class="tab-section sandbox-section">
              <div class="tab-summary-grid">
                <div class="summary-card">
                  <span>已选训练资产</span>
                  <strong>{{ selectedAssets.length }}</strong>
                  <small>/ {{ trainingReadyAssets.length }} 可用封存样本</small>
                </div>
                <div class="summary-card">
                  <span>YOLO 状态</span>
                  <strong>{{ isTraining ? '训练中' : (hasCandidate ? '待验收' : '空闲') }}</strong>
                  <small>增强驱动的实例分割路线</small>
                </div>
                <div class="summary-card accent">
                  <span>U-Net 状态</span>
                  <strong>{{ isUnetTraining ? '训练中' : (hasUnetCandidate ? '待部署' : '空闲') }}</strong>
                  <small>精细语义分割与边界学习</small>
                </div>
              </div>

              <div class="sandbox-layout">
                <div class="sandbox-sidebar">
                  <div class="sidebar-header compact">
                    <div>
                      <div class="section-kicker">Pipeline stages</div>
                      <h3>模型演化流程</h3>
                    </div>
                    <p class="subtitle">保持 YOLO 与 U-Net 分线训练、统一展示</p>
                  </div>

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
                      <h4>YOLO 模型训练</h4>
                      <p>实例分割头微调与领域自适应</p>
                    </div>
                  </div>

                  <div class="stage-section" :class="{ active: sandboxView === 'unet' }" @click="sandboxView = 'unet'">
                    <div class="stage-num">04</div>
                    <div class="stage-info">
                      <h4>U-Net 语义分割</h4>
                      <p>精细缺陷边界分割训练</p>
                    </div>
                  </div>

                  <div class="rollback-box">
                    <el-button type="danger" plain icon="RefreshLeft" size="small" @click="handleRollback">
                      一键回退至基础模型
                    </el-button>
                  </div>
                </div>

                <div class="sandbox-content">
                  <div v-if="sandboxView === 'augment'" class="train-view">
                    <div class="view-header">
                      <div>
                        <div class="section-kicker">Dataset selection</div>
                        <h3>训练资产选取</h3>
                      </div>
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

                    <div v-if="isAugmenting || augmentProgress > 0" class="augment-progress-panel">
                      <div class="progress-header">
                        <span>增强进度</span>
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

                  <div v-if="sandboxView === 'train'" class="train-view">
                    <div class="view-header">
                      <div>
                        <div class="section-kicker">YOLO pipeline</div>
                        <h3>模型演化状态</h3>
                      </div>
                      <div class="actions">
                        <el-button type="success" size="small" :loading="isTraining" :disabled="isTraining" @click="handleTrain">启动训练</el-button>
                        <el-button v-if="isTraining" type="danger" size="small" plain @click="handleStopTrain">终止训练</el-button>
                      </div>
                    </div>

                    <div class="metrics-panel">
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

                      <div class="chart-area" v-loading="isTraining && !hasResult">
                        <el-image
                          v-if="hasResult" :src="resultImageUrl" :preview-src-list="[resultImageUrl]" fit="contain" class="result-img"
                        />
                        <div v-else class="chart-placeholder">
                          <span v-if="isTraining">训练进行中，结果图表将在训练完成后生成...</span>
                          <span v-else>点击「启动训练」开始模型微调</span>
                        </div>
                      </div>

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

                    <div v-if="hasCandidate && !isTraining" class="model-verify-panel">
                      <div class="verify-header">
                        <div>
                          <div class="section-kicker">Candidate validation</div>
                          <h4>模型验收测试</h4>
                        </div>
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
                      <div v-else-if="testImageId && !isTestingInfer" class="test-results success-state">
                        <span>✅ 未检测到缺陷（或图片无缺陷）</span>
                      </div>
                    </div>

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

                  <div v-if="sandboxView === 'unet'" class="train-view">
                    <div class="view-header">
                      <div>
                        <div class="section-kicker">UNet pipeline</div>
                        <h3>U-Net 语义分割训练</h3>
                      </div>
                      <div class="actions">
                        <el-tag type="info" size="small">已选 {{ selectedAssets.length }} / {{ trainingReadyAssets.length }} 张封存资产</el-tag>
                        <el-button type="primary" size="small" :loading="isUnetExporting" :disabled="isUnetTraining" @click="handleExportUnetDataset">
                          导出掩码数据集
                        </el-button>
                        <el-button type="success" size="small" :loading="isUnetTraining" :disabled="isUnetTraining" @click="handleUnetTrain">
                          启动 U-Net 训练
                        </el-button>
                        <el-button v-if="isUnetTraining" type="danger" size="small" plain @click="handleStopUnetTrain">
                          终止训练
                        </el-button>
                      </div>
                    </div>

                    <div class="metrics-panel">
                      <div class="train-progress-section">
                        <div class="progress-row">
                          <span class="progress-label">训练状态</span>
                          <span class="progress-info">{{ unetProgressText }}</span>
                        </div>
                        <el-progress
                          :percentage="unetTotalEpochs > 0 ? Math.round(unetCurrentEpoch / unetTotalEpochs * 100) : 0"
                          :stroke-width="14"
                          :status="isUnetTraining ? '' : (hasUnetCandidate ? 'success' : '')"
                        />
                      </div>

                      <div class="final-metrics" v-if="unetMetrics">
                        <div class="metric-card highlight">
                          <div class="metric-val">{{ (Number(unetMetrics.mIoU || 0) * 100).toFixed(1) }}%</div>
                          <div class="metric-label">mIoU</div>
                        </div>
                        <div class="metric-card">
                          <div class="metric-val">{{ (Number(unetMetrics.pore_IoU || 0) * 100).toFixed(1) }}%</div>
                          <div class="metric-label">气孔 IoU</div>
                        </div>
                        <div class="metric-card">
                          <div class="metric-val">{{ (Number(unetMetrics.crack_IoU || 0) * 100).toFixed(1) }}%</div>
                          <div class="metric-label">裂缝 IoU</div>
                        </div>
                        <div class="metric-card">
                          <div class="metric-val">{{ Number(unetMetrics.loss || 0).toFixed(4) }}</div>
                          <div class="metric-label">Loss</div>
                        </div>
                        <div class="metric-card">
                          <div class="metric-val">Epoch {{ unetCurrentEpoch }}</div>
                          <div class="metric-label">当前轮次</div>
                        </div>
                      </div>

                      <div class="chart-area">
                        <div class="chart-placeholder" v-if="!unetRunDir">
                          <span>点击「启动 U-Net 训练」开始语义分割闭环训练</span>
                        </div>
                        <div v-else class="unet-run-meta">
                          <div class="metric-label">运行目录</div>
                          <div class="unet-run-path">{{ unetRunDir }}</div>
                        </div>
                      </div>
                    </div>

                    <div v-if="hasUnetCandidate && !isUnetTraining" class="model-verify-panel">
                      <div class="verify-header">
                        <div>
                          <div class="section-kicker">Candidate deploy</div>
                          <h4>U-Net 候选模型</h4>
                        </div>
                        <span class="verify-hint">候选权重已生成，可直接部署到标注画布的 U-Net 精细分割入口</span>
                      </div>
                      <div class="verify-controls">
                        <el-button type="success" size="small" :loading="isDeployingUnet" @click="handleDeployUnet">
                          ✅ 部署 U-Net
                        </el-button>
                      </div>
                    </div>

                    <div class="log-panel">
                      <div class="log-title">U-Net 训练日志</div>
                      <div class="log-content" ref="unetLogContentRef">
                        <div v-for="(log, idx) in unetTrainLogs" :key="idx" class="log-line">
                          <span class="log-text">{{ log }}</span>
                        </div>
                        <div v-if="isUnetTraining" class="log-line typing">
                          <span class="cursor">_</span> 正在执行...
                        </div>
                      </div>
                    </div>
                  </div>

                  <div v-if="sandboxView === 'preview'" class="preview-view">
                    <div class="view-header">
                      <div>
                        <div class="section-kicker">Augment preview</div>
                        <h3>最近一次增强资产</h3>
                      </div>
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
                          <span class="zero-cell" v-else>0</span>
                        </template>
                      </el-table-column>
                      <el-table-column label="裂缝" width="70" align="center">
                        <template #default="{ row }">
                          <el-tag v-if="row.crack_count > 0" size="small" type="primary">{{ row.crack_count }}</el-tag>
                          <span class="zero-cell" v-else>0</span>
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

                  <div v-if="sandboxView === 'intro'" class="intro-view">
                    <el-result icon="info" title="模型演化控制台" sub-title="在此执行工业视觉模型的闭环迭代。第一步先通过数据增强扩充样本，第二步进行模型微调。">
                      <template #extra>
                        <el-button type="primary" @click="sandboxView = 'augment'">进入数据增强</el-button>
                      </template>
                    </el-result>
                  </div>
                </div>
              </div>
            </div>
          </el-tab-pane>

          <el-tab-pane label="📦 资产管理大盘" name="manage">
            <div class="tab-section">
              <div class="tab-summary-grid manage-summary-grid">
                <div class="summary-card">
                  <span>总资产</span>
                  <strong>{{ allAssets.length }}</strong>
                  <small>平台当前全量数据池</small>
                </div>
                <div class="summary-card">
                  <span>待审核</span>
                  <strong>{{ pendingAuditCount }}</strong>
                  <small>等待质检员决策</small>
                </div>
                <div class="summary-card">
                  <span>良品资产</span>
                  <strong>{{ goodSampleCount }}</strong>
                  <small>无缺陷样本已归档</small>
                </div>
                <div class="summary-card accent">
                  <span>增强批次</span>
                  <strong>{{ augmentedAssetCount }}</strong>
                  <small>已进入训练资产视图</small>
                </div>
              </div>

              <div class="manage-container">
                <div class="toolbar-header">
                  <div>
                    <div class="section-kicker">Asset cockpit</div>
                    <h3>资产全局视图</h3>
                  </div>
                  <div class="toolbar-actions">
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

                <div class="asset-stats-grid">
                  <div class="stat-mini-card">
                    <span class="mini-label">总资产</span>
                    <span class="mini-val primary-text">{{ allAssets.length }}</span>
                  </div>
                  <div class="stat-mini-card">
                    <span class="mini-label">待审核</span>
                    <span class="mini-val warning-text">{{ pendingAuditCount }}</span>
                  </div>
                  <div class="stat-mini-card">
                    <span class="mini-label">已封存</span>
                    <span class="mini-val success-text">{{ trainingReadyAssets.length }}</span>
                  </div>
                  <div class="stat-mini-card">
                    <span class="mini-label">良品</span>
                    <span class="mini-val mint-text">{{ goodSampleCount }}</span>
                  </div>
                  <div class="stat-mini-card">
                    <span class="mini-label">增强资产</span>
                    <span class="mini-val violet-text">{{ augmentedAssetCount }}</span>
                  </div>
                </div>

                <el-table :data="filteredAssets" stripe size="small" v-loading="isLoadingAssets" height="100%" class="asset-table">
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
            </div>
          </el-tab-pane>
        </el-tabs>
      </div>

      <el-dialog v-model="showViewDialog" title="资产详情预览" width="1000px" destroy-on-close>
        <div v-if="viewingImage" style="height: 600px;">
          <AnnotationCanvas
            :image-id="viewingImage.id"
            :image-url="`/api/v1/dataset/view/${viewingImage.id}`"
            :readonly="true"
          />
        </div>
      </el-dialog>
    </div>
  </AppShell>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, nextTick, watch } from 'vue'
import { fabric } from 'fabric'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getPendingAuditList, getMaskData, reviewAnnotation, getAllAssets, deleteAsset } from '../api/audit.js'
import { triggerAugment, startTraining, stopTraining, getTrainStatus, getTrainMetrics, getTrainLogs, getAugPreview, getAugmentStatus, cancelAugment, testInfer, deployModel, discardModel, rollbackModel, exportUnetTrainingDataset, startUnetTraining, stopUnetTraining, getUnetTrainStatus, getUnetTrainLogs, deployUnetModel } from '../api/train.js'
import AnnotationCanvas from '../components/AnnotationCanvas.vue'
import AppShell from '../components/AppShell.vue'
import { statusLabel, getStatusType } from '../utils/statusLabel.js'
import { handleError } from '../utils/handleError.js'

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

    fCanvas.on('mouse:wheel', function(opt) {
      let zoom = fCanvas.getZoom() * (0.999 ** opt.e.deltaY)
      if (zoom > 20) zoom = 20
      if (zoom < 0.1) zoom = 0.1
      fCanvas.zoomToPoint({ x: opt.e.offsetX, y: opt.e.offsetY }, zoom)
      opt.e.preventDefault()
    })
    fCanvas.on('mouse:down', function(opt) {
      if (opt.e.altKey) {
        this.isDragging = true
        this.lastPosX = opt.e.clientX
        this.lastPosY = opt.e.clientY
      }
    })
    fCanvas.on('mouse:move', function(opt) {
      if (this.isDragging) {
        let vpt = this.viewportTransform
        vpt[4] += opt.e.clientX - this.lastPosX
        vpt[5] += opt.e.clientY - this.lastPosY
        this.requestRenderAll()
        this.lastPosX = opt.e.clientX
        this.lastPosY = opt.e.clientY
      }
    })
    fCanvas.on('mouse:up', function() { this.isDragging = false })
  }

  const imgUrl = `/api/v1/dataset/view/${imageId}`
  fabric.Image.fromURL(imgUrl, async (img) => {
    globalImageScale = fCanvas.width / img.width
    img.set({
      left: 0, top: 0, scaleX: globalImageScale, scaleY: globalImageScale,
      selectable: false, evented: false
    })
    fCanvas.add(img)
    fCanvas.sendToBack(img)

    try {
      const res = await getMaskData(imageId)
      const polygons = res.data || []

      polygons.forEach(poly => {
        const mappedPoints = poly.points.map(p => ({
          x: p[0] * globalImageScale,
          y: p[1] * globalImageScale
        }))
        if (mappedPoints.length === 0) return

        const isCrack = poly.label === 'crack'
        const labelText = (poly.geometry || 'polygon') === 'polyline' ? '裂缝中心线' : (isCrack ? '裂缝' : '气孔')
        const labelColor = isCrack ? '#00BFFF' : '#FFA500'

        if ((poly.geometry || 'polygon') === 'polyline') {
          const centerline = new fabric.Polyline(mappedPoints, {
            fill: '',
            stroke: '#00BFFF',
            strokeWidth: Math.max(1, Number(poly.width_px || 5) * globalImageScale),
            strokeLineCap: 'round',
            strokeLineJoin: 'round',
            selectable: false,
            evented: false,
            objectCaching: false
          })
          fCanvas.add(centerline)
        } else {
          const maskPolygon = new fabric.Polygon(mappedPoints, {
            fill: 'rgba(50, 205, 50, 0.4)',
            stroke: '#32CD32',
            strokeWidth: 2,
            selectable: false,
            evented: false,
            objectCaching: false
          })
          fCanvas.add(maskPolygon)
        }

        const pt = mappedPoints[0]
        const text = new fabric.Text(labelText, {
          left: pt.x + 4, top: pt.y - 16,
          fontSize: 13, fontWeight: 'bold',
          fill: labelColor, backgroundColor: 'rgba(0,0,0,0.5)',
          padding: 2, selectable: false, evented: false,
          textBaseline: 'alphabetic'
        })
        fCanvas.add(text)
      })
      fCanvas.renderAll()
    } catch (e) {
      ElMessage.error('掩码读取失败')
    } finally {
      isRendering.value = false
    }
  }, { crossOrigin: 'anonymous' })
}

const activeTab = ref('audit')
const isTraining = ref(false)
const hasResult = ref(false)
const resultImageUrl = ref('')
let pollingTimer = null
let metricsTimer = null
let logTimer = null
let augmentTimer = null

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
const isUnetTraining = ref(false)
const isUnetExporting = ref(false)
const isDeployingUnet = ref(false)
const hasUnetCandidate = ref(false)
const unetCurrentEpoch = ref(0)
const unetTotalEpochs = ref(0)
const unetMetrics = ref(null)
const unetRunDir = ref('')
const unetTrainLogs = ref([])
const unetLogContentRef = ref(null)
let unetPollingTimer = null
let lastLogIndex = 0

const hasCandidate = ref(false)
const testImageId = ref(null)
const testDetections = ref([])
const isTestingInfer = ref(false)
const isDeploying = ref(false)
const augLogPanelRef = ref(null)

const allAssets = ref([])
const isLoadingAssets = ref(false)
const showViewDialog = ref(false)
const viewingImage = ref(null)
const statusFilter = ref('')
const searchQuery = ref('')
const isLoadingPreview = ref(false)
const augPreviews = ref([])
const showAugViewDialog = ref(false)
const viewingAugAsset = ref(null)

const trainingReadyAssets = computed(() => {
  return allAssets.value.filter(a => a.status === 'training_ready')
})

const pendingAuditCount = computed(() => allAssets.value.filter(a => a.status === 'pending_audit').length)
const goodSampleCount = computed(() => allAssets.value.filter(a => a.status === 'good_sample').length)
const augmentedAssetCount = computed(() => allAssets.value.filter(a => a.batch_number && a.batch_number.startsWith('AUG-')).length)
const activeCandidateCount = computed(() => Number(hasCandidate.value) + Number(hasUnetCandidate.value))

const unetProgressText = computed(() => {
  if (!unetTotalEpochs.value) {
    return isUnetTraining.value ? '初始化中...' : 'idle'
  }
  return `${unetCurrentEpoch.value} / ${unetTotalEpochs.value} epochs · ${isUnetTraining.value ? 'training' : 'idle'}`
})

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
  }
}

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
  } else if (val === 'unet') {
    checkInitialUnetStatus()
    fetchUnetLogs()
  }
})

watch(allAssets, () => {
  if (sandboxView.value === 'augment') {
    nextTick(() => renderAssetThumbnails())
  }
})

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
      isAugmenting.value = false
      if (augmentTimer) clearInterval(augmentTimer)
      augmentTimer = null

      if (res.msg) {
        ElMessage.success('🎉 ' + res.msg)
      }
      sandboxView.value = 'preview'
    } else if (res.msg && res.msg.includes('错误') || res.msg.includes('崩溃')) {
      isAugmenting.value = false
      if (augmentTimer) clearInterval(augmentTimer)
      augmentTimer = null
      ElMessage.error(res.msg)
    }
  } catch (e) {
    console.error(e)
  }
}

const fetchUnetLogs = async () => {
  try {
    const res = await getUnetTrainLogs()
    unetTrainLogs.value = res.logs || []
    nextTick(() => {
      if (unetLogContentRef.value) {
        unetLogContentRef.value.scrollTop = unetLogContentRef.value.scrollHeight
      }
    })
  } catch (e) {
  }
}

const pollUnetStatus = async () => {
  try {
    const res = await getUnetTrainStatus()
    isUnetTraining.value = res.status
    hasUnetCandidate.value = res.has_candidate || false
    unetCurrentEpoch.value = res.current_epoch || 0
    unetTotalEpochs.value = res.total_epochs || 0
    unetMetrics.value = res.metrics || null
    unetRunDir.value = res.run_dir || ''
    await fetchUnetLogs()

    if (!res.status && ['completed', 'cancelled'].includes(res.progress)) {
      if (unetPollingTimer) {
        clearInterval(unetPollingTimer)
        unetPollingTimer = null
      }
      ElMessage.success(res.progress === 'completed' ? 'U-Net 训练完成' : 'U-Net 训练已终止，并保留当前最佳权重')
    } else if (!res.status && String(res.progress || '').startsWith('error:')) {
      if (unetPollingTimer) {
        clearInterval(unetPollingTimer)
        unetPollingTimer = null
      }
      ElMessage.error(res.progress)
    }
  } catch (e) {
    console.error(e)
  }
}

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

    const img = new Image()
    img.crossOrigin = 'anonymous'
    img.onload = async () => {
      const scale = Math.min(canvasEl.width / img.width, canvasEl.height / img.height)
      const dx = (canvasEl.width - img.width * scale) / 2
      const dy = (canvasEl.height - img.height * scale) / 2
      ctx.clearRect(0, 0, canvasEl.width, canvasEl.height)
      ctx.drawImage(img, dx, dy, img.width * scale, img.height * scale)

      try {
        const res = await getMaskData(assetId)
        const polygons = res.data || []
        polygons.forEach(poly => {
          const isCrack = poly.label === 'crack'
          const isPolyline = (poly.geometry || 'polygon') === 'polyline'
          ctx.beginPath()
          let firstPx = 0, firstPy = 0
          poly.points.forEach((pt, i) => {
            const px = dx + (typeof pt[0] === 'number' ? pt[0] : pt.x) * scale
            const py = dy + (typeof pt[1] === 'number' ? pt[1] : pt.y) * scale
            if (i === 0) { firstPx = px; firstPy = py; ctx.moveTo(px, py) }
            else ctx.lineTo(px, py)
          })
          ctx.strokeStyle = isCrack ? '#00BFFF' : '#E6A23C'
          ctx.lineWidth = isPolyline ? Math.max(1, Number(poly.width_px || 5) * scale) : 1.5
          ctx.lineCap = 'round'
          ctx.lineJoin = 'round'
          if (!isPolyline) {
            ctx.closePath()
            ctx.fillStyle = isCrack ? 'rgba(0, 191, 255, 0.35)' : 'rgba(230, 162, 60, 0.35)'
            ctx.fill()
          }
          ctx.stroke()
          ctx.font = 'bold 11px sans-serif'
          ctx.fillStyle = isCrack ? '#00BFFF' : '#E6A23C'
          ctx.fillText(isPolyline ? '裂纹中心线' : (isCrack ? '裂缝' : '气孔'), firstPx + 3, firstPy - 4)
        })
      } catch (e) {}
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
    augmentTimer = setInterval(pollAugmentStatus, 2000)
  } catch (e) {
    console.error(e)
    isAugmenting.value = false
  }
}

const handleExportUnetDataset = async () => {
  isUnetExporting.value = true
  try {
    const res = await exportUnetTrainingDataset({ selected_ids: selectedAssets.value })
    ElMessage.success(res.msg || 'U-Net 数据集导出完成')
  } catch (e) {
    handleError(e)
  } finally {
    isUnetExporting.value = false
  }
}

const handleUnetTrain = async () => {
  try {
    const res = await startUnetTraining({ selected_ids: selectedAssets.value })
    ElMessage.success(res.msg)
    isUnetTraining.value = true
    hasUnetCandidate.value = false
    unetCurrentEpoch.value = 0
    unetMetrics.value = null
    unetTrainLogs.value = []
    if (unetPollingTimer) clearInterval(unetPollingTimer)
    unetPollingTimer = setInterval(pollUnetStatus, 2000)
    pollUnetStatus()
  } catch (e) {
    handleError(e)
  }
}

const handleStopUnetTrain = async () => {
  try {
    await ElMessageBox.confirm('确定要终止 U-Net 训练吗？当前 epoch 会正常结束后停止。', '终止确认', {
      type: 'warning',
      confirmButtonText: '确定终止',
      cancelButtonText: '继续训练'
    })
    const res = await stopUnetTraining()
    ElMessage.warning(res.msg)
  } catch (e) {
    handleError(e)
  }
}

const handleDeployUnet = async () => {
  try {
    await ElMessageBox.confirm('确定将 U-Net 候选模型部署为当前生产分割模型吗？', '部署确认', {
      type: 'warning',
      confirmButtonText: '确认部署',
      cancelButtonText: '再想想'
    })
    isDeployingUnet.value = true
    const res = await deployUnetModel()
    ElMessage.success(res.msg)
    hasUnetCandidate.value = false
  } catch (e) {
    handleError(e)
  } finally {
    isDeployingUnet.value = false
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
      fetchList()
      fetchAllAssets()
    } catch (error) {
      console.error('审计割接失败', error)
    }
  }).catch(() => {})
}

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

const checkInitialUnetStatus = async () => {
  try {
    const res = await getUnetTrainStatus()
    isUnetTraining.value = res.status
    hasUnetCandidate.value = res.has_candidate || false
    unetCurrentEpoch.value = res.current_epoch || 0
    unetTotalEpochs.value = res.total_epochs || 0
    unetMetrics.value = res.metrics || null
    unetRunDir.value = res.run_dir || ''
    await fetchUnetLogs()
    if (res.status && !unetPollingTimer) {
      unetPollingTimer = setInterval(pollUnetStatus, 2000)
    }
  } catch (e) {
    console.error(e)
  }
}

onMounted(() => {
  fetchList()
  fetchAllAssets()
  checkInitialStatus()
})

onUnmounted(() => {
  if (pollingTimer) clearInterval(pollingTimer)
  if (metricsTimer) clearInterval(metricsTimer)
  if (logTimer) clearInterval(logTimer)
  if (augmentTimer) clearInterval(augmentTimer)
  if (unetPollingTimer) clearInterval(unetPollingTimer)
})
</script>

<style scoped>
.auditor-page {
  display: flex;
  flex-direction: column;
  gap: 18px;
  height: 100%;
}

.audit-overview-sidebar {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  padding: 12px;
  border-bottom: 1px solid var(--app-border);
}

.overview-card {
  padding: 18px 20px;
  border-radius: var(--app-radius-md);
  background: var(--app-panel-surface);
  border: 1px solid var(--app-border);
  box-shadow: var(--app-shadow-sm);
}

.overview-card strong {
  display: block;
  margin-top: 10px;
  font-size: 30px;
  color: var(--app-text);
}

.overview-card small,
.overview-label {
  color: var(--app-text-soft);
}

.overview-label {
  font-size: 13px;
  font-weight: 600;
}

.overview-card.primary { background: linear-gradient(135deg, color-mix(in srgb, var(--app-primary-soft) 88%, transparent), var(--app-panel-surface)); }
.overview-card.warning { background: linear-gradient(135deg, color-mix(in srgb, var(--app-warning-soft) 88%, transparent), var(--app-panel-surface)); }
.overview-card.success { background: linear-gradient(135deg, color-mix(in srgb, var(--app-success-soft) 88%, transparent), var(--app-panel-surface)); }
.overview-card.info { background: linear-gradient(135deg, color-mix(in srgb, var(--app-info-soft) 88%, transparent), var(--app-panel-surface)); }

.dashboard-panel {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  padding: 20px;
  border-radius: var(--app-radius-lg);
  background: var(--app-panel-surface);
  border: 1px solid var(--app-border);
  box-shadow: var(--app-shadow-sm);
  overflow: hidden;
}

.dashboard-panel-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 18px;
}

.panel-kicker,
.section-kicker {
  font-size: 12px;
  letter-spacing: .08em;
  text-transform: uppercase;
  color: var(--app-text-faint);
}

.dashboard-panel-head h2,
.sidebar-header h3,
.view-header h3,
.toolbar-header h3,
.verify-header h4 {
  margin: 6px 0 0;
  color: var(--app-text);
}

.panel-head-meta {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.meta-chip {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  border-radius: 999px;
  border: 1px solid var(--app-border);
  background: var(--app-surface-muted);
  color: var(--app-text-soft);
  font-size: 12px;
}

.meta-chip.subtle {
  background: var(--app-surface);
}

.meta-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--app-success);
  box-shadow: 0 0 0 6px color-mix(in srgb, var(--app-success) 12%, transparent);
}

.mlops-tabs {
  flex: 1;
  min-height: 0;
}

.mlops-tabs :deep(.el-tabs__header) {
  margin: 0 0 18px;
}

.mlops-tabs :deep(.el-tabs__nav-wrap::after) {
  background: var(--app-border);
}

.mlops-tabs :deep(.el-tabs__item) {
  color: var(--app-text-soft);
  font-weight: 600;
}

.mlops-tabs :deep(.el-tabs__item.is-active) {
  color: var(--app-primary);
}

.mlops-tabs :deep(.el-tabs__content),
.mlops-tabs :deep(.el-tab-pane) {
  height: 100%;
}

.tab-section {
  display: flex;
  flex-direction: column;
  gap: 16px;
  height: 100%;
  min-height: 0;
}

.tab-summary-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
}

.manage-summary-grid {
  grid-template-columns: repeat(4, minmax(0, 1fr));
}

.summary-card {
  padding: 16px 18px;
  border-radius: var(--app-radius-md);
  background: var(--app-surface-muted);
  border: 1px solid var(--app-border);
}

.summary-card span,
.summary-card small {
  color: var(--app-text-soft);
}

.summary-card strong {
  display: block;
  margin: 8px 0 6px;
  font-size: 22px;
  color: var(--app-text);
}

.summary-card.accent {
  background: linear-gradient(135deg, color-mix(in srgb, var(--app-primary-soft) 90%, transparent), var(--app-surface));
}

.workspace-layout {
  flex: 1;
  min-height: 0;
  overflow: hidden;
  background: transparent;
}

.sidebar {
  background: var(--app-panel-surface);
  border: 1px solid var(--app-border);
  border-radius: var(--app-radius-lg);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  height: 100%;
  min-height: 0;
  box-shadow: var(--app-shadow-sm);
  backdrop-filter: blur(12px);
}

.sidebar-header {
  padding: 18px 18px 14px;
  border-bottom: 1px solid var(--app-border);
  background: linear-gradient(180deg, color-mix(in srgb, var(--app-surface-muted) 92%, transparent) 0%, var(--app-surface) 100%);
}

.sidebar-header.compact {
  margin-bottom: 12px;
  border: 1px solid var(--app-border);
  border-radius: var(--app-radius-md);
  background: linear-gradient(180deg, color-mix(in srgb, var(--app-surface-muted) 92%, transparent) 0%, var(--app-surface) 100%);
  box-shadow: var(--app-shadow-sm);
}

.subtitle {
  font-size: 12px;
  color: var(--app-text-soft);
  margin: 10px 0 0;
  line-height: 1.5;
}

.image-list {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
}

.image-list::-webkit-scrollbar,
.progress-log::-webkit-scrollbar,
.log-content::-webkit-scrollbar,
.sandbox-content::-webkit-scrollbar {
  width: 6px;
}

.image-list::-webkit-scrollbar-thumb,
.progress-log::-webkit-scrollbar-thumb,
.log-content::-webkit-scrollbar-thumb,
.sandbox-content::-webkit-scrollbar-thumb {
  background: var(--app-border-strong);
  border-radius: 999px;
}

.image-card {
  background: var(--app-surface);
  border: 1px solid var(--app-border);
  border-radius: 14px;
  padding: 12px 14px;
  margin-bottom: 8px;
  cursor: pointer;
  transition: all .18s;
  box-shadow: var(--app-shadow-sm);
}

.image-card:hover {
  border-color: color-mix(in srgb, var(--app-warning) 45%, transparent);
  transform: translateY(-1px);
}

.image-card.active {
  border-color: color-mix(in srgb, var(--app-warning) 85%, #0000);
  background: color-mix(in srgb, var(--app-warning-soft) 92%, transparent);
}

.card-info,
.card-meta {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  color: var(--app-text);
  font-size: 13px;
}

.card-info { margin-bottom: 6px; }
.batch { font-weight: 700; }
.model,
.time { color: var(--app-text-soft); }

.all-clear {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 120px;
  color: var(--app-text-soft);
}

.main-canvas {
  padding: 0 0 0 16px;
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.empty-state {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: color-mix(in srgb, var(--app-surface) 78%, transparent);
  border: 1px solid var(--app-border);
  border-radius: var(--app-radius-lg);
}

.audit-workspace {
  display: flex;
  flex-direction: column;
  height: 100%;
  gap: 12px;
}

.audit-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 16px 18px;
  background: var(--app-panel-surface);
  border: 1px solid var(--app-border);
  border-radius: var(--app-radius-md);
  box-shadow: var(--app-shadow-sm);
}

.img-title {
  display: block;
  margin-top: 6px;
  color: var(--app-text);
  font-size: 16px;
  font-weight: 700;
}

.actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.canvas-wrapper {
  flex: 1;
  min-height: 0;
  border: 1px solid var(--app-border);
  border-radius: var(--app-radius-lg);
  overflow: hidden;
  background: linear-gradient(180deg, color-mix(in srgb, var(--app-canvas-surface) 96%, white 4%) 0%, var(--app-canvas-surface) 100%);
  box-shadow: var(--app-shadow-sm);
}

.sandbox-section {
  overflow: hidden;
}

.sandbox-layout {
  display: grid;
  grid-template-columns: 300px minmax(0, 1fr);
  gap: 16px;
  flex: 1;
  min-height: 0;
}

.sandbox-sidebar {
  border: 1px solid var(--app-border);
  border-radius: var(--app-radius-lg);
  padding: 16px;
  background: var(--app-panel-surface);
  display: flex;
  flex-direction: column;
  box-shadow: var(--app-shadow-sm);
  backdrop-filter: blur(12px);
}

.sandbox-content {
  min-width: 0;
  border: 1px solid var(--app-border);
  border-radius: var(--app-radius-lg);
  padding: 20px;
  background: var(--app-panel-surface);
  overflow-y: auto;
  box-shadow: var(--app-shadow-sm);
}

.stage-section {
  display: flex;
  align-items: center;
  padding: 16px;
  border-radius: 14px;
  cursor: pointer;
  margin-bottom: 12px;
  transition: all 0.2s ease;
  border: 1px solid transparent;
  background: var(--app-surface);
}

.stage-section:hover {
  background: var(--app-primary-soft);
}

.stage-section.active {
  background: linear-gradient(135deg, color-mix(in srgb, var(--app-primary-soft) 90%, transparent), var(--app-surface));
  border-color: color-mix(in srgb, var(--app-primary) 22%, transparent);
}

.stage-num {
  font-size: 24px;
  font-weight: 800;
  color: var(--app-text-faint);
  margin-right: 16px;
}

.stage-section.active .stage-num {
  color: var(--app-primary);
}

.stage-info h4 {
  margin: 0;
  color: var(--app-text);
  font-size: 15px;
}

.stage-info p {
  margin: 4px 0 0;
  font-size: 12px;
  color: var(--app-text-soft);
}

.rollback-box {
  margin-top: auto;
  padding-top: 16px;
  border-top: 1px solid var(--app-border);
}

.train-view,
.preview-view {
  display: flex;
  flex-direction: column;
  gap: 16px;
  height: 100%;
}

.view-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}

.metrics-panel,
.model-verify-panel,
.log-panel,
.manage-container,
.augment-progress-panel {
  background: var(--app-surface);
  border-radius: var(--app-radius-md);
  border: 1px solid var(--app-border);
  box-shadow: var(--app-shadow-sm);
}

.metrics-panel {
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.hw-cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 14px;
}

.hw-card,
.metric-card,
.stat-mini-card,
.asset-card {
  background: var(--app-surface);
}

.hw-card {
  border: 1px solid var(--app-border);
  border-radius: 14px;
  padding: 14px 16px;
}

.hw-label,
.progress-info,
.metric-label,
.verify-hint,
.log-title,
.mini-label,
.zero-cell,
.progress-text {
  color: var(--app-text-soft);
}

.hw-val,
.metric-val {
  color: var(--app-text);
}

.hw-val {
  font-size: 13px;
  margin-top: 6px;
  text-align: right;
}

.train-progress-section {
  padding: 0 4px;
}

.progress-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
}

.progress-label {
  color: var(--app-text);
  font-size: 14px;
  font-weight: 600;
}

.chart-area {
  min-height: 220px;
  background: linear-gradient(180deg, color-mix(in srgb, var(--app-surface-muted) 94%, transparent) 0%, var(--app-surface) 100%);
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  border: 1px dashed var(--app-border-strong);
}

.result-img {
  max-width: 100%;
  max-height: 320px;
}

.chart-placeholder {
  color: var(--app-text-soft);
  font-size: 14px;
}

.final-metrics {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.metric-card {
  border: 1px solid var(--app-border);
  border-radius: 14px;
  padding: 12px 18px;
  min-width: 110px;
  text-align: center;
}

.metric-card.highlight {
  border-color: rgba(34, 197, 94, 0.26);
  background: var(--app-success-soft);
}

.metric-val {
  font-size: 20px;
  font-weight: 700;
}

.model-verify-panel {
  padding: 16px 20px;
}

.verify-header {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}

.verify-controls,
.test-summary,
.toolbar-actions,
.action-btns {
  display: flex;
  gap: 10px;
  align-items: center;
  flex-wrap: wrap;
}

.test-count,
.success-state span {
  color: var(--app-text-soft);
}

.success-state span {
  color: var(--app-success);
}

.log-panel {
  display: flex;
  flex-direction: column;
  overflow: hidden;
  min-height: 180px;
  max-height: 300px;
}

.log-title {
  padding: 12px 16px;
  background: var(--app-surface-muted);
  font-size: 12px;
  border-bottom: 1px solid var(--app-border);
}

.log-content,
.progress-log {
  padding: 16px;
  font-family: 'Courier New', Courier, monospace;
  font-size: 12px;
  overflow-y: auto;
}

.log-content {
  color: var(--app-primary);
}

.progress-log {
  max-height: 120px;
  color: var(--app-primary);
}

.log-line { margin-bottom: 6px; }
.log-time { color: var(--app-text-faint); margin-right: 8px; }
.typing .cursor { animation: blink 1s infinite; }

@keyframes blink { 50% { opacity: 0; } }

.augment-progress-panel {
  padding: 20px;
}

.progress-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
  color: var(--app-text);
  font-size: 14px;
}

.aug-log-line {
  padding: 2px 0;
  border-bottom: 1px solid rgba(148, 163, 184, 0.12);
}

.asset-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
  gap: 15px;
}

.asset-card {
  border-radius: 14px;
  overflow: hidden;
  border: 2px solid transparent;
  cursor: pointer;
  transition: 0.2s ease;
  box-shadow: 0 4px 16px rgba(36, 64, 111, 0.04);
}

.asset-card:hover {
  transform: translateY(-2px);
}

.asset-card.selected {
  border-color: var(--app-primary);
  box-shadow: 0 10px 24px rgba(59, 130, 246, 0.18);
}

.asset-thumb-wrapper {
  width: 100%;
  height: 120px;
  background: var(--app-surface-strong);
  display: flex;
  align-items: center;
  justify-content: center;
}

.asset-thumb-canvas {
  width: 100%;
  height: 120px;
}

.asset-meta {
  padding: 10px 12px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: var(--app-text);
}

.unet-run-meta {
  padding: 18px;
  width: 100%;
}

.unet-run-path {
  margin-top: 6px;
  color: var(--app-text);
  word-break: break-all;
  font-family: 'Courier New', Courier, monospace;
  font-size: 12px;
}

.manage-container {
  flex: 1;
  min-height: 0;
  padding: 24px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.toolbar-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  margin-bottom: 20px;
}

.asset-stats-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 20px;
}

.stat-mini-card {
  border: 1px solid var(--app-border);
  padding: 14px 18px;
  border-radius: 14px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.mini-val {
  font-size: 20px;
  font-weight: 700;
}

.primary-text { color: var(--app-primary); }
.warning-text { color: var(--app-warning); }
.success-text { color: var(--app-success); }
.mint-text { color: #00b894; }
.violet-text { color: var(--app-info); }

.asset-table :deep(.el-table) {
  --el-table-header-bg-color: #f8fbff;
  --el-table-row-hover-bg-color: #f4f8ff;
}

.aug-table { flex: 1; }
.aug-table :deep(.el-table) {
  --el-table-header-bg-color: #f8fbff;
  --el-table-row-hover-bg-color: #f4f8ff;
}

.intro-view {
  height: 100%;
  display: grid;
  place-items: center;
}

@media (max-width: 1440px) {
  .auditor-overview,
  .manage-summary-grid,
  .asset-stats-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .tab-summary-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 1200px) {
  .sandbox-layout,
  .workspace-layout {
    display: block;
  }

  .main-canvas {
    padding: 16px 0 0;
  }

  .sidebar,
  .sandbox-sidebar {
    margin-bottom: 16px;
  }
}

@media (max-width: 900px) {
  .auditor-overview,
  .tab-summary-grid,
  .manage-summary-grid,
  .asset-stats-grid {
    grid-template-columns: 1fr;
  }

  .dashboard-panel-head,
  .toolbar-header,
  .audit-toolbar,
  .verify-header,
  .view-header {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
