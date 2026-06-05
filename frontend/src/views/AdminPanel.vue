<template>
  <AppShell page-title="系统运营大盘" :hide-sidebar="true">
    <div class="admin-page">
      <div class="admin-overview">
        <div class="overview-card primary">
          <span class="overview-label">平台用户</span>
          <strong>{{ userList.length }}</strong>
          <small>包含业务员、审计员、管理员账号</small>
        </div>
        <div class="overview-card warning">
          <span class="overview-label">待审核资产</span>
          <strong>{{ pendingAuditCount }}</strong>
          <small>等待审计流程完成封存</small>
        </div>
        <div class="overview-card success">
          <span class="overview-label">训练资产</span>
          <strong>{{ trainingReadyCount }}</strong>
          <small>已进入可训练高质量样本池</small>
        </div>
        <div class="overview-card info">
          <span class="overview-label">训练状态</span>
          <strong>{{ trainIsTraining ? '运行中' : (trainHasResult ? '已完成' : '空闲') }}</strong>
          <small>统一查看数据链路与候选结果</small>
        </div>
      </div>

      <div class="admin-panel">
        <div class="admin-panel-head">
          <div>
            <div class="panel-kicker">Admin cockpit</div>
            <h2>系统配置、资产治理与训练观测</h2>
          </div>
          <div class="panel-meta">
            <div class="meta-chip">平台版本 v2.0.0</div>
            <div class="meta-chip success">数据库 SQLite 在线</div>
          </div>
        </div>

        <div class="admin-section-tabs">
          <button
            v-for="item in menuItems"
            :key="item.key"
            type="button"
            class="section-tab"
            :class="{ active: activeSection === item.key }"
            @click="activeSection = item.key"
          >
            <el-icon><component :is="item.icon" /></el-icon>
            <span>{{ item.label }}</span>
          </button>
        </div>

        <div class="admin-content">
          <div v-show="activeSection === 'overview'" class="section-panel">
            <div class="section-header">
              <div>
                <div class="panel-kicker">System overview</div>
                <h3>平台概览</h3>
              </div>
            </div>
            <div class="stats-grid">
              <div class="stat-card" v-for="stat in stats" :key="stat.label">
                <div class="stat-val">{{ stat.value }}</div>
                <div class="stat-label">{{ stat.label }}</div>
              </div>
            </div>
            <div class="section-card empty-card">
              <el-empty description="更多统计数据敬请期待" />
            </div>
          </div>

          <div v-show="activeSection === 'users'" class="section-panel">
            <div class="section-header">
              <div>
                <div class="panel-kicker">Account control</div>
                <h3>用户账号管理</h3>
                <span class="panel-sub">共 {{ userList.length }} 个账号</span>
              </div>
              <el-button type="primary" @click="showCreateDialog = true" id="btn-create-user">
                <el-icon><Plus /></el-icon>
                新建账号
              </el-button>
            </div>

            <div class="section-card">
              <el-table :data="userList" v-loading="isLoadingUsers" class="admin-table" stripe row-class-name="table-row">
                <el-table-column prop="id" label="ID" width="60" align="center" />
                <el-table-column prop="username" label="用户名" min-width="140">
                  <template #default="{ row }">
                    <span class="username-cell">{{ row.username }}</span>
                    <el-tag v-if="row.username === currentUsername" size="small" type="info" style="margin-left:6px">本账号</el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="role" label="角色" width="120" align="center">
                  <template #default="{ row }">
                    <el-tag :type="getRoleTagType(row.role)" size="small">{{ getRoleLabel(row.role) }}</el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="is_active" label="状态" width="90" align="center">
                  <template #default="{ row }">
                    <el-tag :type="row.is_active ? 'success' : 'danger'" size="small">
                      {{ row.is_active ? '启用' : '停用' }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="created_at" label="创建时间" width="160" align="center" />
                <el-table-column label="操作" width="200" align="center" fixed="right">
                  <template #default="{ row }">
                    <div class="action-btns">
                      <el-button text size="small" type="primary" :disabled="row.username === currentUsername" @click="openEditDialog(row)">编辑</el-button>
                      <el-button text size="small" :type="row.is_active ? 'warning' : 'success'" :disabled="row.username === currentUsername" @click="toggleUserStatus(row)">{{ row.is_active ? '停用' : '启用' }}</el-button>
                      <el-button text size="small" type="danger" :disabled="row.username === currentUsername" @click="confirmDelete(row)">删除</el-button>
                    </div>
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </div>

          <div v-show="activeSection === 'logs'" class="section-panel">
            <div class="section-header">
              <div>
                <div class="panel-kicker">Audit trail</div>
                <h3>操作日志</h3>
                <span class="panel-sub">共 {{ totalLogs }} 条记录</span>
              </div>
              <el-button size="small" @click="fetchLogs">刷新</el-button>
            </div>
            <div class="section-card">
              <el-table :data="logList" v-loading="isLoadingLogs" class="admin-table" stripe size="small">
                <el-table-column prop="timestamp" label="时间" width="155" />
                <el-table-column prop="operator" label="操作员" width="100">
                  <template #default="{ row }">
                    <span>{{ row.operator }}</span>
                    <el-tag size="small" :type="getRoleTagType(row.operator_role)" style="margin-left:4px">{{ getRoleLabel(row.operator_role) }}</el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="action" label="动作" width="130">
                  <template #default="{ row }">
                    <el-tag size="small" :type="getActionType(row.action)">{{ actionLabel(row.action) }}</el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="batch_number" label="资产批次" width="120" />
                <el-table-column label="状态变更" width="160">
                  <template #default="{ row }">
                    <span class="muted-text">{{ row.previous_status }}</span>
                    <span class="arrow-text">→</span>
                    <span class="highlight-text">{{ row.new_status }}</span>
                  </template>
                </el-table-column>
                <el-table-column prop="remarks" label="备注" min-width="180" show-overflow-tooltip />
              </el-table>
            </div>
          </div>

          <div v-show="activeSection === 'assets'" class="section-panel">
            <div class="section-header">
              <div>
                <div class="panel-kicker">Asset cockpit</div>
                <h3>资产管理</h3>
                <span class="panel-sub">全局资产视图与强制管理</span>
              </div>
              <div class="header-actions">
                <el-input
                  v-model="searchQuery"
                  placeholder="搜索资产批次..."
                  prefix-icon="Search"
                  style="width: 200px"
                  size="small"
                  clearable
                />
                <el-select v-model="statusFilter" placeholder="所有状态" clearable style="width: 130px" size="small">
                  <el-option label="待标注" value="uploaded" />
                  <el-option label="AI预标注" value="auto_annotated" />
                  <el-option label="需人工" value="require_manual" />
                  <el-option label="待审核" value="pending_audit" />
                  <el-option label="已驳回" value="rejected" />
                  <el-option label="已封存" value="training_ready" />
                  <el-option label="良品" value="good_sample" />
                  <el-option label="增强资产" value="augmented" />
                </el-select>
                <el-button type="primary" size="small" @click="fetchAllAssets" plain>
                  <el-icon><RefreshRight /></el-icon>
                </el-button>
              </div>
            </div>

            <div class="stats-grid asset-stats-grid">
              <div class="stat-card compact">
                <div class="stat-val primary-text">{{ allAssets.length }}</div>
                <div class="stat-label">总资产数</div>
              </div>
              <div class="stat-card compact">
                <div class="stat-val warning-text">{{ pendingAuditCount }}</div>
                <div class="stat-label">待审核</div>
              </div>
              <div class="stat-card compact">
                <div class="stat-val danger-text">{{ rejectedCount }}</div>
                <div class="stat-label">被驳回</div>
              </div>
              <div class="stat-card compact">
                <div class="stat-val success-text">{{ trainingReadyCount }}</div>
                <div class="stat-label">已封存</div>
              </div>
              <div class="stat-card compact">
                <div class="stat-val violet-text">{{ augmentedAssetCount }}</div>
                <div class="stat-label">增强资产</div>
              </div>
            </div>

            <div class="section-card">
              <el-table :data="filteredAssets" v-loading="isLoadingAssets" class="admin-table" stripe size="small">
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
                <el-table-column label="操作" width="140" align="center" fixed="right">
                  <template #default="{ row }">
                    <div class="action-btns">
                      <el-button text size="small" type="primary" @click="viewAsset(row)">查看</el-button>
                      <el-button text size="small" type="danger" @click="handleDeleteAsset(row)">删除</el-button>
                    </div>
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </div>

          <div v-show="activeSection === 'train'" class="section-panel">
            <div class="section-header">
              <div>
                <div class="panel-kicker">Training observability</div>
                <h3>模型训练状态</h3>
                <span class="panel-sub">{{ trainIsTraining ? '训练进行中' : (trainHasResult ? '上次训练已完成' : '暂无训练记录') }}</span>
              </div>
              <el-button size="small" @click="fetchTrainData">刷新</el-button>
            </div>

            <div class="train-dashboard">
              <div class="section-card dataset-toolkit-card">
                <div class="toolkit-header">
                  <div>
                    <h4>数据集工具链</h4>
                    <span>导出训练数据、检查标注质量与查看划分摘要</span>
                  </div>
                  <div class="toolkit-actions">
                    <el-button size="small" :loading="isCheckingDataset" @click="handleQualityCheck">质量检查</el-button>
                    <el-button size="small" type="primary" plain :loading="isExportingYolo" @click="handleExportYolo">导出 YOLO-seg</el-button>
                    <el-button size="small" type="success" plain :loading="isExportingUnet" @click="handleExportUnet">导出 U-Net</el-button>
                    <el-button size="small" @click="handleFetchSplit">查看划分</el-button>
                  </div>
                </div>
                <div class="toolkit-summary">
                  <div class="toolkit-metric">
                    <span class="metric-label">质量通过率</span>
                    <span class="metric-value">{{ datasetQuality ? (datasetQuality.pass_rate * 100).toFixed(1) + '%' : '-' }}</span>
                  </div>
                  <div class="toolkit-metric">
                    <span class="metric-label">错误 / 警告</span>
                    <span class="metric-value">{{ datasetQuality ? `${datasetQuality.errors.length} / ${datasetQuality.warnings.length}` : '-' }}</span>
                  </div>
                  <div class="toolkit-metric">
                    <span class="metric-label">类别分布</span>
                    <span class="metric-value small">{{ classDistributionText }}</span>
                  </div>
                  <div class="toolkit-metric">
                    <span class="metric-label">划分</span>
                    <span class="metric-value small">{{ splitSummaryText }}</span>
                  </div>
                </div>
                <div v-if="lastDatasetExport" class="toolkit-path">最近导出：{{ lastDatasetExport }}</div>
              </div>

              <div class="stats-grid train-stats-grid">
                <div class="stat-card compact" v-for="gpu in hwMetrics.gpu" :key="gpu.id">
                  <div class="stat-val">{{ gpu.mem_percent }}%</div>
                  <div class="stat-label">GPU {{ gpu.id }} · {{ gpu.name }}</div>
                </div>
                <div class="stat-card compact">
                  <div class="stat-val">{{ hwMetrics.cpu_percent }}%</div>
                  <div class="stat-label">CPU</div>
                </div>
                <div class="stat-card compact">
                  <div class="stat-val">{{ hwMetrics.mem_percent }}%</div>
                  <div class="stat-label">内存</div>
                </div>
              </div>

              <div class="section-card train-progress-card" v-if="hwMetrics.training.current_epoch > 0">
                <div class="progress-row">
                  <span class="progress-label">训练进度</span>
                  <span class="progress-info">{{ hwMetrics.training.current_epoch }} / {{ hwMetrics.training.total_epochs }} epochs</span>
                </div>
                <el-progress :percentage="Math.round(hwMetrics.training.current_epoch / hwMetrics.training.total_epochs * 100)" :stroke-width="12" />
              </div>

              <div v-if="trainHasResult" class="section-card train-result-section">
                <el-image :src="trainResultImageUrl" :preview-src-list="[trainResultImageUrl]" fit="contain" class="train-result-img" />
                <div v-if="trainFinalMetrics" class="final-metrics">
                  <div class="metric-card">
                    <div class="metric-val">{{ trainFinalMetrics.total_epochs }}</div>
                    <div class="metric-label">总 Epoch</div>
                  </div>
                  <div class="metric-card highlight">
                    <div class="metric-val">{{ (trainFinalMetrics.best_mAP50 * 100).toFixed(1) }}%</div>
                    <div class="metric-label">最佳 mAP50</div>
                  </div>
                  <div class="metric-card">
                    <div class="metric-val">Epoch {{ trainFinalMetrics.best_epoch }}</div>
                    <div class="metric-label">最佳轮次</div>
                  </div>
                  <template v-for="(val, key) in trainFinalMetrics" :key="key">
                    <div v-if="key.endsWith('loss')" class="metric-card">
                      <div class="metric-val">{{ Number(val).toFixed(4) }}</div>
                      <div class="metric-label">{{ key }}</div>
                    </div>
                  </template>
                </div>
              </div>

              <div class="section-card train-log-panel">
                <div class="log-header">实时计算日志</div>
                <div class="log-body" ref="adminLogRef">
                  <div v-for="(log, idx) in trainLogs" :key="idx" class="log-line">
                    <span class="log-time">[{{ log.time }}]</span>
                    <span class="log-text">{{ log.text }}</span>
                  </div>
                  <div v-if="trainIsTraining" class="log-line typing"><span class="cursor">_</span> 正在执行...</div>
                  <div v-if="trainLogs.length === 0 && !trainIsTraining" class="log-empty">暂无日志</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <el-dialog
        v-model="showCreateDialog"
        title="新建账号"
        width="420px"
        :close-on-click-modal="false"
        class="admin-dialog"
      >
        <el-form :model="createForm" label-width="80px" class="dialog-form">
          <el-form-item label="用户名">
            <el-input v-model="createForm.username" placeholder="3-50 个字符" id="input-new-username" />
          </el-form-item>
          <el-form-item label="密码">
            <el-input v-model="createForm.password" type="password" show-password placeholder="4-72 个字符" id="input-new-password" />
          </el-form-item>
          <el-form-item label="角色">
            <el-select v-model="createForm.role" style="width:100%" id="select-new-role">
              <el-option label="业务员 (Operator)" value="operator" />
              <el-option label="审计员 (Auditor)" value="auditor" />
              <el-option label="管理员 (Admin)" value="admin" />
            </el-select>
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="showCreateDialog = false">取消</el-button>
          <el-button type="primary" :loading="isSubmitting" @click="handleCreate" id="btn-submit-create">创建</el-button>
        </template>
      </el-dialog>

      <el-dialog
        v-model="showEditDialog"
        title="编辑账号"
        width="420px"
        :close-on-click-modal="false"
        class="admin-dialog"
      >
        <el-form :model="editForm" label-width="80px" class="dialog-form">
          <el-form-item label="用户名">
            <el-input :value="editForm.username" disabled />
          </el-form-item>
          <el-form-item label="新密码">
            <el-input v-model="editForm.password" type="password" show-password placeholder="留空则不修改" id="input-edit-password" />
          </el-form-item>
          <el-form-item label="角色">
            <el-select v-model="editForm.role" style="width:100%" id="select-edit-role">
              <el-option label="业务员 (Operator)" value="operator" />
              <el-option label="审计员 (Auditor)" value="auditor" />
              <el-option label="管理员 (Admin)" value="admin" />
            </el-select>
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="showEditDialog = false">取消</el-button>
          <el-button type="primary" :loading="isSubmitting" @click="handleEdit" id="btn-submit-edit">保存</el-button>
        </template>
      </el-dialog>

      <el-dialog
        v-model="showViewDialog"
        title="资产只读视图"
        width="1000px"
        :close-on-click-modal="false"
        class="admin-dialog"
      >
        <div v-if="viewingImage" style="height: 600px;">
          <AnnotationCanvas
            :image-id="viewingImage.id"
            :image-url="`/api/v1/dataset/view/${viewingImage.id}`"
            :readonly="true"
            readonly-tip="管理员大盘只读模式"
          />
        </div>
      </el-dialog>
    </div>
  </AppShell>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { listUsers, createUser, updateUser, deleteUser, getOperationLogs } from '../api/admin.js'
import { getAllAssets, deleteAsset } from '../api/audit.js'
import { getTrainStatus, getTrainMetrics, getTrainLogs, getDatasetQuality, exportYoloDataset, exportUnetDataset, getSplitManifest } from '../api/train.js'
import AnnotationCanvas from '../components/AnnotationCanvas.vue'
import AppShell from '../components/AppShell.vue'
import { useAuth } from '../composables/useAuth.js'
import { statusLabel, getStatusType, actionLabel, getActionType } from '../utils/statusLabel.js'
import { handleError } from '../utils/handleError.js'

const { currentUsername } = useAuth()

const activeSection = ref('users')
const menuItems = [
  { key: 'overview', label: '系统概览', icon: 'Monitor' },
  { key: 'users', label: '用户管理', icon: 'User' },
  { key: 'logs', label: '操作日志', icon: 'Document' },
  { key: 'assets', label: '资产管理', icon: 'Files' },
  { key: 'train', label: '模型训练', icon: 'DataAnalysis' }
]

const stats = computed(() => [
  { label: '总用户数', value: userList.value.length },
  { label: '业务员', value: userList.value.filter(u => u.role === 'operator').length },
  { label: '审计员', value: userList.value.filter(u => u.role === 'auditor').length },
  { label: '停用账号', value: userList.value.filter(u => !u.is_active).length },
])

const logList = ref([])
const isLoadingLogs = ref(false)
const totalLogs = ref(0)

const fetchLogs = async () => {
  isLoadingLogs.value = true
  try {
    const res = await getOperationLogs(200)
    logList.value = res.data
    totalLogs.value = res.total
  } catch (e) {
    handleError(e, '日志加载失败')
  } finally {
    isLoadingLogs.value = false
  }
}

const userList = ref([])
const isLoadingUsers = ref(false)

const fetchUsers = async () => {
  isLoadingUsers.value = true
  try {
    const res = await listUsers()
    userList.value = res.data
  } catch (e) {
    handleError(e, '获取用户列表失败')
  } finally {
    isLoadingUsers.value = false
  }
}

const getRoleLabel = (role) => ({ operator: '业务员', auditor: '审计员', admin: '管理员' }[role] || role)
const getRoleTagType = (role) => ({ operator: 'info', auditor: 'warning', admin: 'danger' }[role] || '')

const showCreateDialog = ref(false)
const isSubmitting = ref(false)
const createForm = ref({ username: '', password: '', role: 'operator' })

const handleCreate = async () => {
  if (!createForm.value.username || !createForm.value.password) {
    return ElMessage.warning('用户名和密码不能为空')
  }
  isSubmitting.value = true
  try {
    await createUser(createForm.value)
    ElMessage.success('账号创建成功')
    showCreateDialog.value = false
    createForm.value = { username: '', password: '', role: 'operator' }
    await fetchUsers()
  } finally {
    isSubmitting.value = false
  }
}

const showEditDialog = ref(false)
const editForm = ref({ id: null, username: '', password: '', role: 'operator' })

const openEditDialog = (row) => {
  editForm.value = { id: row.id, username: row.username, password: '', role: row.role }
  showEditDialog.value = true
}

const handleEdit = async () => {
  isSubmitting.value = true
  const payload = { role: editForm.value.role }
  if (editForm.value.password) payload.password = editForm.value.password

  try {
    await updateUser(editForm.value.id, payload)
    ElMessage.success('账号信息已更新')
    showEditDialog.value = false
    await fetchUsers()
  } finally {
    isSubmitting.value = false
  }
}

const toggleUserStatus = async (row) => {
  const action = row.is_active ? '停用' : '启用'
  try {
    await ElMessageBox.confirm(`确认${action}用户 "${row.username}"？`, `${action}确认`, {
      confirmButtonText: '确认',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await updateUser(row.id, { is_active: !row.is_active })
    ElMessage.success(`已${action}用户 ${row.username}`)
    await fetchUsers()
  } catch (e) {
  }
}

const confirmDelete = async (row) => {
  try {
    await ElMessageBox.confirm(
      `此操作将永久删除用户 "${row.username}"，无法恢复！\n若该用户有关联数据，系统将拒绝删除并提示改用停用。`,
      '危险操作确认',
      {
        confirmButtonText: '确认删除',
        cancelButtonText: '取消',
        type: 'error',
        confirmButtonClass: 'el-button--danger'
      }
    )
    await deleteUser(row.id)
    ElMessage.success(`用户 ${row.username} 已删除`)
    await fetchUsers()
  } catch (e) {
    if (e === 'cancel' || e?.toString() === 'cancel') return

    const detail = e?.response?.data?.detail
    if (detail) {
      ElMessage({
        type: 'warning',
        message: detail,
        duration: 6000,
        showClose: true
      })
    }
  }
}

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

const pendingAuditCount = computed(() => allAssets.value.filter(a => a.status === 'pending_audit').length)
const rejectedCount = computed(() => allAssets.value.filter(a => a.status === 'rejected').length)
const trainingReadyCount = computed(() => allAssets.value.filter(a => a.status === 'training_ready' && !(a.batch_number && a.batch_number.startsWith('AUG-'))).length)
const augmentedAssetCount = computed(() => allAssets.value.filter(a => a.batch_number && a.batch_number.startsWith('AUG-')).length)

const fetchAllAssets = async () => {
  isLoadingAssets.value = true
  try {
    const res = await getAllAssets()
    allAssets.value = res.data
  } catch (e) {
    handleError(e, '资产加载失败')
  } finally {
    isLoadingAssets.value = false
  }
}

const viewAsset = (row) => {
  viewingImage.value = row
  showViewDialog.value = true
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
  } catch (e) {
    handleError(e, '删除资产失败')
  }
}

const trainIsTraining = ref(false)
const trainHasResult = ref(false)
const trainResultImageUrl = ref('')
const trainFinalMetrics = ref(null)
const trainLogs = ref([])
const adminLogRef = ref(null)
const datasetQuality = ref(null)
const splitManifest = ref(null)
const lastDatasetExport = ref('')
const isCheckingDataset = ref(false)
const isExportingYolo = ref(false)
const isExportingUnet = ref(false)
const hwMetrics = ref({
  cpu_percent: 0, mem_used_gb: 0, mem_total_gb: 0, mem_percent: 0,
  gpu: [], training: { epochs: [], current_epoch: 0, total_epochs: 100 }
})

const classDistributionText = computed(() => {
  const dist = datasetQuality.value?.class_distribution
  if (!dist) return '-'
  return Object.entries(dist).map(([label, count]) => `${label}:${count}`).join('  ')
})

const splitSummaryText = computed(() => {
  const counts = splitManifest.value?.counts
  if (!counts) return '-'
  return `train:${counts.train || 0}  val:${counts.val || 0}  test:${counts.test || 0}`
})

const handleQualityCheck = async () => {
  isCheckingDataset.value = true
  try {
    datasetQuality.value = await getDatasetQuality()
    ElMessage.success('数据质量检查完成')
  } catch (e) {
    handleError(e, '数据质量检查失败')
  } finally {
    isCheckingDataset.value = false
  }
}

const handleExportYolo = async () => {
  isExportingYolo.value = true
  try {
    const res = await exportYoloDataset()
    splitManifest.value = res.manifest
    lastDatasetExport.value = res.output_dir
    ElMessage.success(`YOLO-seg 数据集已导出：${res.exported} 张`)
  } catch (e) {
    handleError(e, 'YOLO-seg 数据集导出失败')
  } finally {
    isExportingYolo.value = false
  }
}

const handleExportUnet = async () => {
  isExportingUnet.value = true
  try {
    const res = await exportUnetDataset()
    lastDatasetExport.value = res.output_dir
    ElMessage.success('U-Net 数据集已导出')
  } catch (e) {
    handleError(e, 'U-Net 数据集导出失败')
  } finally {
    isExportingUnet.value = false
  }
}

const handleFetchSplit = async () => {
  try {
    splitManifest.value = await getSplitManifest()
    ElMessage.success('数据划分摘要已加载')
  } catch (e) {
    handleError(e, '数据划分摘要加载失败')
  }
}

const fetchTrainData = async () => {
  try {
    const [statusRes, metricsRes, logsRes] = await Promise.all([
      getTrainStatus(),
      getTrainMetrics(),
      getTrainLogs()
    ])
    trainIsTraining.value = statusRes.status
    trainHasResult.value = statusRes.has_result && !statusRes.status
    if (trainHasResult.value) {
      trainResultImageUrl.value = '/api/v1/train/result-image?t=' + Date.now()
    }
    trainFinalMetrics.value = statusRes.final_metrics || null
    hwMetrics.value = {
      cpu_percent: metricsRes.cpu_percent || 0,
      mem_used_gb: metricsRes.mem_used_gb || 0,
      mem_total_gb: metricsRes.mem_total_gb || 0,
      mem_percent: metricsRes.mem_percent || 0,
      gpu: metricsRes.gpu || [],
      training: metricsRes.training || { epochs: [], current_epoch: 0, total_epochs: 100 }
    }
    const logs = logsRes.logs || []
    trainLogs.value = logs.map(line => ({ time: '', text: line }))
  } catch (e) {
    handleError(e, '训练数据加载失败')
  }
}

let trainPollTimer = null

watch(activeSection, (val) => {
  if (val === 'assets' && allAssets.value.length === 0) {
    fetchAllAssets()
  } else if (val === 'logs' && logList.value.length === 0) {
    fetchLogs()
  } else if (val === 'train') {
    fetchTrainData()
    trainPollTimer = setInterval(fetchTrainData, 3000)
  } else {
    if (trainPollTimer) { clearInterval(trainPollTimer); trainPollTimer = null }
  }
})

onMounted(() => {
  fetchUsers()
  fetchLogs()
  fetchAllAssets()
  activeSection.value = 'users'
})

onUnmounted(() => {
  if (trainPollTimer) clearInterval(trainPollTimer)
})
</script>

<style scoped>
.admin-page {
  display: flex;
  flex-direction: column;
  gap: 18px;
  height: 100%;
  min-height: 0;
}

.admin-overview {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
  flex-shrink: 0;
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
.overview-label,
.panel-sub,
.panel-kicker,
.stat-label,
.metric-label,
.toolkit-header span,
.toolkit-path,
.log-empty,
.muted-text,
.arrow-text {
  color: var(--app-text-soft);
}

.overview-label,
.panel-kicker {
  font-size: 13px;
  font-weight: 600;
}

.panel-kicker {
  letter-spacing: .08em;
  text-transform: uppercase;
  color: var(--app-text-faint);
}

.overview-card.primary { background: linear-gradient(135deg, color-mix(in srgb, var(--app-primary-soft) 88%, transparent), var(--app-panel-surface)); }
.overview-card.warning { background: linear-gradient(135deg, color-mix(in srgb, var(--app-warning-soft) 88%, transparent), var(--app-panel-surface)); }
.overview-card.success { background: linear-gradient(135deg, color-mix(in srgb, var(--app-success-soft) 88%, transparent), var(--app-panel-surface)); }
.overview-card.info { background: linear-gradient(135deg, color-mix(in srgb, var(--app-info-soft) 88%, transparent), var(--app-panel-surface)); }

.admin-panel {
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

.admin-panel-head,
.section-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}

.admin-panel-head {
  margin-bottom: 18px;
}

.admin-panel-head h2,
.section-header h3,
.toolkit-header h4 {
  margin: 6px 0 0;
  color: var(--app-text);
}

.panel-meta,
.header-actions,
.toolkit-actions,
.action-btns {
  display: flex;
  gap: 10px;
  align-items: center;
  flex-wrap: wrap;
}

.meta-chip,
.section-tab {
  padding: 10px 14px;
  border-radius: 14px;
  border: 1px solid var(--app-border);
  background: var(--app-surface-muted);
  color: var(--app-text-soft);
}

.meta-chip.success {
  color: var(--app-success);
}

.admin-section-tabs {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 18px;
}

.section-tab {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.section-tab.active {
  background: linear-gradient(135deg, color-mix(in srgb, var(--app-primary-soft) 90%, transparent), var(--app-surface));
  color: var(--app-primary);
}

.admin-content {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding-right: 4px;
}

.admin-content::-webkit-scrollbar {
  width: 6px;
}

.admin-content::-webkit-scrollbar-thumb {
  background: var(--app-border-strong);
  border-radius: 999px;
}

.section-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.section-card,
.stat-card,
.metric-card,
.toolkit-metric,
.train-log-panel,
.train-progress-card {
  background: var(--app-surface);
  border: 1px solid var(--app-border);
  border-radius: var(--app-radius-md);
  box-shadow: var(--app-shadow-sm);
}

.section-card {
  padding: 18px;
}

.empty-card {
  min-height: 260px;
  display: grid;
  place-items: center;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}

.asset-stats-grid,
.train-stats-grid {
  grid-template-columns: repeat(5, minmax(0, 1fr));
}

.stat-card {
  padding: 18px;
  text-align: center;
}

.stat-card.compact {
  padding: 14px 16px;
}

.stat-val {
  font-size: 28px;
  font-weight: 700;
  color: var(--app-primary);
  margin-bottom: 6px;
}

.primary-text { color: var(--app-primary); }
.warning-text { color: var(--app-warning); }
.danger-text { color: var(--app-danger); }
.success-text { color: var(--app-success); }
.violet-text { color: var(--app-info); }
.highlight-text { color: var(--app-primary); }

.admin-table :deep(.el-table) {
  --el-table-header-bg-color: var(--app-surface-muted);
  --el-table-row-hover-bg-color: var(--app-surface-strong);
}

.username-cell {
  font-weight: 500;
  color: var(--app-text);
}

.train-dashboard {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.dataset-toolkit-card {
  padding: 18px;
}

.toolkit-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 14px;
}

.toolkit-summary {
  display: grid;
  grid-template-columns: repeat(4, minmax(120px, 1fr));
  gap: 10px;
}

.toolkit-metric {
  padding: 10px 12px;
}

.toolkit-metric .metric-value,
.metric-val,
.log-text,
.log-time,
.progress-label,
.progress-info {
  color: var(--app-text);
}

.toolkit-metric .metric-value {
  font-size: 16px;
  font-weight: 700;
}

.toolkit-metric .metric-value.small {
  font-size: 12px;
  font-weight: 500;
  word-break: break-all;
}

.train-progress-card {
  padding: 16px 18px;
}

.progress-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
}

.train-result-section {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.train-result-img {
  max-height: 320px;
  background: var(--app-surface-muted);
  border-radius: 12px;
}

.final-metrics {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.metric-card {
  padding: 12px 18px;
  min-width: 100px;
  text-align: center;
}

.metric-card.highlight {
  background: var(--app-success-soft);
}

.metric-val {
  font-size: 20px;
  font-weight: 700;
}

.train-log-panel {
  display: flex;
  flex-direction: column;
  overflow: hidden;
  max-height: 300px;
}

.log-header {
  padding: 12px 16px;
  background: var(--app-surface-muted);
  border-bottom: 1px solid var(--app-border);
  color: var(--app-text-soft);
  font-size: 12px;
}

.log-body {
  flex: 1;
  padding: 12px 16px;
  font-family: 'Courier New', Courier, monospace;
  font-size: 12px;
  overflow-y: auto;
}

.log-line { margin-bottom: 4px; }
.typing .cursor { animation: blink 1s infinite; }
@keyframes blink { 50% { opacity: 0; } }

:deep(.admin-dialog .el-dialog) {
  background: var(--app-surface) !important;
  border: 1px solid var(--app-border);
}

.dialog-form :deep(.el-form-item__label) {
  color: var(--app-text-soft);
}

@media (max-width: 1440px) {
  .admin-overview,
  .stats-grid,
  .asset-stats-grid,
  .train-stats-grid,
  .toolkit-summary {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 900px) {
  .admin-overview,
  .stats-grid,
  .asset-stats-grid,
  .train-stats-grid,
  .toolkit-summary {
    grid-template-columns: 1fr;
  }

  .admin-panel-head,
  .section-header,
  .toolkit-header {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
