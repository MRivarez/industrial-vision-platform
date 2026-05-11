<template>
  <div class="page-wrapper">
    <!-- 顶部导航栏 -->
    <div class="navbar">
      <div class="navbar-brand">
        <span class="brand-dot admin"></span>
        <span class="brand-name">Industrial Vision OS</span>
        <span class="brand-tag admin">ADMIN</span>
      </div>
      <div class="navbar-user">
        <el-tag size="small" class="role-badge admin">系统管理员</el-tag>
        <span class="username">{{ currentUsername }}</span>
        <el-button text size="small" class="logout-btn" id="btn-logout-admin" @click="handleLogout">
          <el-icon><SwitchButton /></el-icon>
          退出
        </el-button>
      </div>
    </div>

    <!-- 主内容区 -->
    <div class="admin-body">
      <!-- 左侧功能导航 -->
      <div class="admin-sidebar">
        <div class="sidebar-menu">
          <div
            v-for="item in menuItems"
            :key="item.key"
            class="menu-item"
            :class="{ active: activeSection === item.key }"
            @click="activeSection = item.key"
          >
            <el-icon class="menu-icon"><component :is="item.icon" /></el-icon>
            <span>{{ item.label }}</span>
          </div>
        </div>
        <div class="sidebar-footer">
          <div class="sys-info">
            <div class="info-row">
              <span class="info-label">平台版本</span>
              <span class="info-val">v2.0.0</span>
            </div>
            <div class="info-row">
              <span class="info-label">数据库</span>
              <span class="info-val online">● SQLite</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 右侧内容面板 -->
      <div class="admin-main">
        <!-- 用户管理面板 -->
        <div v-show="activeSection === 'users'" class="section-panel">
          <div class="panel-header">
            <div class="panel-title">
              <h2>用户账号管理</h2>
              <span class="panel-sub">共 {{ userList.length }} 个账号</span>
            </div>
            <el-button type="primary" @click="showCreateDialog = true" id="btn-create-user">
              <el-icon><Plus /></el-icon>
              新建账号
            </el-button>
          </div>

          <!-- 用户列表表格 -->
          <el-table
            :data="userList"
            v-loading="isLoadingUsers"
            class="user-table"
            stripe
            row-class-name="table-row"
          >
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
                  <el-button
                    text size="small" type="primary"
                    :disabled="row.username === currentUsername"
                    @click="openEditDialog(row)"
                  >编辑</el-button>
                  <el-button
                    text size="small"
                    :type="row.is_active ? 'warning' : 'success'"
                    :disabled="row.username === currentUsername"
                    @click="toggleUserStatus(row)"
                  >{{ row.is_active ? '停用' : '启用' }}</el-button>
                  <el-button
                    text size="small" type="danger"
                    :disabled="row.username === currentUsername"
                    @click="confirmDelete(row)"
                  >删除</el-button>
                </div>
              </template>
            </el-table-column>
          </el-table>
        </div>

        <!-- 系统概览 -->
        <div v-show="activeSection === 'overview'" class="section-panel">
          <div class="panel-header">
            <div class="panel-title">
              <h2>系统概览</h2>
              <span class="panel-sub">平台运行状态</span>
            </div>
          </div>
          <div class="overview-grid">
            <div class="stat-card" v-for="stat in stats" :key="stat.label">
              <div class="stat-val">{{ stat.value }}</div>
              <div class="stat-label">{{ stat.label }}</div>
            </div>
          </div>
          <div class="coming-soon">
            <el-empty description="更多统计数据敬请期待" />
          </div>
        </div>

        <!-- 操作日志面板 -->
        <div v-show="activeSection === 'logs'" class="section-panel">
          <div class="panel-header">
            <div class="panel-title">
              <h2>操作日志</h2>
              <span class="panel-sub">共 {{ totalLogs }} 条记录</span>
            </div>
            <el-button size="small" @click="fetchLogs">刷新</el-button>
          </div>
          <div class="user-table">
          <el-table
            :data="logList"
            style="width: 100%"
            v-loading="isLoadingLogs"
            class="user-table"
            stripe
            size="small"
          >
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
                <span style="color:#5a7a90">{{ row.previous_status }}</span>
                <span style="margin:0 4px;color:#3a5068">→</span>
                <span style="color:#60b0dc">{{ row.new_status }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="remarks" label="备注" min-width="180" show-overflow-tooltip />
          </el-table>
        </div>
      </div>

      <!-- 资产管理大盘 -->
      <div v-show="activeSection === 'assets'" class="section-panel">
        <div class="panel-header">
          <div class="panel-title">
            <h2>资产管理</h2>
            <span class="panel-sub">全局资产视图与强制管理</span>
          </div>
          <div class="header-actions" style="display: flex; gap: 12px; align-items: center;">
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

        <!-- 资产概览小卡片 -->
        <div class="overview-grid" style="margin-bottom: 20px;">
          <div class="stat-card asset-stat">
            <div class="stat-val" style="color: #409eff;">{{ allAssets.length }}</div>
            <div class="stat-label">总资产数</div>
          </div>
          <div class="stat-card asset-stat">
            <div class="stat-val" style="color: #e6a23c;">{{ allAssets.filter(a => a.status === 'pending_audit').length }}</div>
            <div class="stat-label">待审核</div>
          </div>
          <div class="stat-card asset-stat">
            <div class="stat-val" style="color: #f56c6c;">{{ allAssets.filter(a => a.status === 'rejected').length }}</div>
            <div class="stat-label">被驳回</div>
          </div>
          <div class="stat-card asset-stat">
            <div class="stat-val" style="color: #67c23a;">{{ allAssets.filter(a => a.status === 'training_ready' && !(a.batch_number && a.batch_number.startsWith('AUG-'))).length }}</div>
            <div class="stat-label">已封存</div>
          </div>
          <div class="stat-card asset-stat">
            <div class="stat-val" style="color: #9b59b6;">{{ allAssets.filter(a => a.batch_number && a.batch_number.startsWith('AUG-')).length }}</div>
            <div class="stat-label">增强资产</div>
          </div>
        </div>

        <div class="user-table">
          <el-table :data="filteredAssets" style="width: 100%" v-loading="isLoadingAssets" stripe size="small">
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

      <!-- 模型训练面板 -->
      <div v-show="activeSection === 'train'" class="section-panel">
        <div class="panel-header">
          <div class="panel-title">
            <h2>模型训练状态</h2>
            <span class="panel-sub">{{ trainIsTraining ? '训练进行中' : (trainHasResult ? '上次训练已完成' : '暂无训练记录') }}</span>
          </div>
          <el-button size="small" @click="fetchTrainData">刷新</el-button>
        </div>

        <div class="train-dashboard">
          <!-- 硬件状态 -->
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
          <div v-if="hwMetrics.training.current_epoch > 0" class="train-progress-bar">
            <div class="progress-row">
              <span class="progress-label">训练进度</span>
              <span class="progress-info">{{ hwMetrics.training.current_epoch }} / {{ hwMetrics.training.total_epochs }} epochs</span>
            </div>
            <el-progress :percentage="Math.round(hwMetrics.training.current_epoch / hwMetrics.training.total_epochs * 100)" :stroke-width="12" />
          </div>

          <!-- 结果图 + 指标 -->
          <div v-if="trainHasResult" class="train-result-section">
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

          <!-- 日志 -->
          <div class="train-log-panel">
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

    <!-- 新建用户弹窗 -->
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

    <!-- 编辑用户弹窗 -->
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

    <!-- 查看资产的弹窗 -->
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
</div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { listUsers, createUser, updateUser, deleteUser, getOperationLogs } from '../api/admin.js'
import { getAllAssets, deleteAsset } from '../api/audit.js'
import { getTrainStatus, getTrainMetrics, getTrainLogs } from '../api/train.js'
import AnnotationCanvas from '../components/AnnotationCanvas.vue'
import AssetManagePanel from '../components/AssetManagePanel.vue'
import TrainPanel from '../components/TrainPanel.vue'
import { useAuth } from '../composables/useAuth.js'
import { statusLabel, getStatusType, actionLabel, getActionType } from '../utils/statusLabel.js'
import { handleError } from '../utils/handleError.js'

const { currentUsername, handleLogout } = useAuth()

// ── 导航 ──────────────────────────────────────────────────────
const activeSection = ref('users')
const menuItems = [
  { key: 'overview', label: '系统概览', icon: 'Monitor' },
  { key: 'users',    label: '用户管理', icon: 'User' },
  { key: 'logs',     label: '操作日志', icon: 'Document' },
  { key: 'assets',   label: '资产管理', icon: 'Files' },
  { key: 'train',    label: '模型训练', icon: 'DataAnalysis' }
]

// ── 统计卡片占位 ───────────────────────────────────────────────
const stats = computed(() => [
  { label: '总用户数', value: userList.value.length },
  { label: '业务员', value: userList.value.filter(u => u.role === 'operator').length },
  { label: '审计员', value: userList.value.filter(u => u.role === 'auditor').length },
  { label: '停用账号', value: userList.value.filter(u => !u.is_active).length },
])

// ── 操作日志 ──────────────────────────────────────────────────
const logList       = ref([])
const isLoadingLogs = ref(false)
const totalLogs     = ref(0)

const fetchLogs = async () => {
  isLoadingLogs.value = true
  try {
    const res = await getOperationLogs(200)
    logList.value   = res.data
    totalLogs.value = res.total
  } catch (e) {
    handleError(e, '日志加载失败')
  } finally {
    isLoadingLogs.value = false
  }
}


// ── 用户列表 ──────────────────────────────────────────────────
const userList       = ref([])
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

// ── 辅助方法 ──────────────────────────────────────────────────
const getRoleLabel = (role) => ({ operator: '业务员', auditor: '审计员', admin: '管理员' }[role] || role)
const getRoleTagType = (role) => ({ operator: 'info', auditor: 'warning', admin: 'danger' }[role] || '')

// ── 新建用户 ──────────────────────────────────────────────────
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

// ── 编辑用户 ──────────────────────────────────────────────────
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

// ── 启用/停用 ─────────────────────────────────────────────────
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
    // 取消操作，不处理
  }
}

// ── 删除用户 ──────────────────────────────────────────────────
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
    // ElMessageBox 取消会抛 'cancel'，需要区分
    if (e === 'cancel' || e?.toString() === 'cancel') return

    // 后端 409：有关联数据，拒绝删除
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


// ── 资产管理 ──────────────────────────────────────────────────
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

// ── 模型训练 ───────────────────────────────────────────────
const trainIsTraining = ref(false)
const trainHasResult = ref(false)
const trainResultImageUrl = ref('')
const trainFinalMetrics = ref(null)
const trainLogs = ref([])
const adminLogRef = ref(null)
const hwMetrics = ref({
  cpu_percent: 0, mem_used_gb: 0, mem_total_gb: 0, mem_percent: 0,
  gpu: [], training: { epochs: [], current_epoch: 0, total_epochs: 100 }
})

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
  activeSection.value = 'users'
})

onUnmounted(() => {
  if (trainPollTimer) clearInterval(trainPollTimer)
})
</script>

<style scoped>
/* ── 整体框架 ── */
.page-wrapper {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background-color: #0f1623;
  overflow: hidden;
}

/* ── 导航栏 ── */
.navbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  height: 52px;
  flex-shrink: 0;
  background-color: #152030;
  border-bottom: 1px solid rgba(180, 80, 255, 0.18);
}

.navbar-brand { display: flex; align-items: center; gap: 10px; }

.brand-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  animation: breathe 2s ease-in-out infinite;
}
.brand-dot.admin {
  background: #c084fc;
  box-shadow: 0 0 8px rgba(192, 132, 252, 0.8);
}

@keyframes breathe {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.35; }
}

.brand-name { font-size: 14px; font-weight: 600; color: #c8e6f7; letter-spacing: 1px; }

.brand-tag {
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 2px;
  padding: 1px 7px;
  border-radius: 3px;
}
.brand-tag.admin {
  color: rgba(192, 132, 252, 0.7);
  border: 1px solid rgba(192, 132, 252, 0.25);
}

.navbar-user { display: flex; align-items: center; gap: 12px; }
.username { font-size: 13px; color: #8ba8be; }
.role-badge.admin {
  background-color: rgba(120, 40, 200, 0.2) !important;
  border-color: rgba(192, 132, 252, 0.35) !important;
  color: #c084fc !important;
}
.logout-btn { color: #6b8a9a !important; font-size: 13px; transition: color 0.2s; }
.logout-btn:hover { color: #ff6b6b !important; }

/* ── 主体布局 ── */
.admin-body {
  display: flex;
  flex: 1;
  overflow: hidden;
}

/* ── 左侧边栏 ── */
.admin-sidebar {
  width: 200px;
  flex-shrink: 0;
  background-color: #162030;
  border-right: 1px solid rgba(192, 132, 252, 0.12);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 16px 0;
}

.sidebar-menu {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 0 10px;
}

.menu-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  border-radius: 8px;
  cursor: pointer;
  color: #6b8a9a;
  font-size: 14px;
  transition: all 0.2s;
}

.menu-item:hover {
  background-color: rgba(192, 132, 252, 0.08);
  color: #c8d8e8;
}

.menu-item.active {
  background-color: rgba(192, 132, 252, 0.12);
  color: #c084fc;
  font-weight: 600;
}

.menu-icon { font-size: 16px; }

.sidebar-footer {
  padding: 0 16px 8px;
}

.sys-info {
  border-top: 1px solid rgba(255,255,255,0.06);
  padding-top: 12px;
}

.info-row {
  display: flex;
  justify-content: space-between;
  margin-bottom: 6px;
  font-size: 12px;
}

.info-label { color: #4a6070; }
.info-val { color: #6b8a9a; }
.info-val.online { color: #67c23a; }

/* ── 右侧主内容 ── */
.admin-main {
  flex: 1;
  overflow-y: auto;
  padding: 28px 32px;
  background-color: #0d1824;
}

.section-panel { animation: fadeIn 0.2s ease; }

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(6px); }
  to { opacity: 1; transform: translateY(0); }
}

.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 24px;
}

.panel-title h2 {
  margin: 0 0 4px;
  font-size: 20px;
  font-weight: 700;
  color: #dde8f4;
}

.panel-sub {
  font-size: 13px;
  color: #4a6a80;
}

/* ── 用户表格 ── */
.user-table {
  background-color: #ffffff;
  border-radius: 10px;
  overflow: hidden;
  border: 1px solid rgba(0, 0, 0, 0.1);
}

:deep(.el-table) {
  color: #000000;
}

:deep(.el-table th.el-table__cell) {
  color: #000000;
}

:deep(.el-table td.el-table__cell) {
  color: #000000;
}

.username-cell {
  font-weight: 500;
  color: #000000;
}

.action-btns {
  display: flex;
  gap: 4px;
  justify-content: center;
}

/* ── 概览卡片 ── */
.overview-grid {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 16px;
  margin-bottom: 28px;
}

.stat-card {
  background-color: #162030;
  border: 1px solid rgba(192, 132, 252, 0.12);
  border-radius: 10px;
  padding: 20px 24px;
  text-align: center;
}

.stat-card.asset-stat {
  padding: 12px 16px;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(255, 255, 255, 0.08);
}
.stat-card.asset-stat .stat-val {
  font-size: 24px;
  margin-bottom: 2px;
}
.stat-card.asset-stat .stat-label {
  font-size: 12px;
}

.stat-val {
  font-size: 32px;
  font-weight: 700;
  color: #c084fc;
  margin-bottom: 6px;
}

.stat-label {
  font-size: 13px;
  color: #5a7a90;
}

.coming-soon {
  margin-top: 40px;
}

/* ── 弹窗 ── */
:deep(.admin-dialog .el-dialog) {
  background-color: #111825 !important;
  border: 1px solid rgba(192, 132, 252, 0.15);
  border-radius: 12px;
}

:deep(.admin-dialog .el-dialog__title) {
  color: #dde8f4;
}

:deep(.admin-dialog .el-dialog__header) {
  border-bottom: 1px solid rgba(255,255,255,0.06);
}

:deep(.admin-dialog .el-dialog__footer) {
  border-top: 1px solid rgba(255,255,255,0.06);
}

.dialog-form :deep(.el-form-item__label) {
  color: #7a9ab5;
}

.dialog-form :deep(.el-input__wrapper) {
  background-color: #0d1420;
  box-shadow: 0 0 0 1px rgba(192, 132, 252, 0.2) inset !important;
}

.dialog-form :deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 1px rgba(192, 132, 252, 0.6) inset !important;
}

.dialog-form :deep(.el-input__inner) {
  color: #c8d8e4;
}

.dialog-form :deep(.el-select .el-input__wrapper) {
  background-color: #0d1420;
}

/* ── 模型训练面板 ── */
.train-dashboard { display: flex; flex-direction: column; gap: 16px; }
.hw-cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 12px; }
.hw-card { background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); border-radius: 8px; padding: 14px 16px; }
.hw-label { color: #8ba8be; font-size: 12px; margin-bottom: 8px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.hw-val { color: #c0d8f0; font-size: 13px; margin-top: 6px; text-align: right; }
.train-progress-bar { padding: 0 4px; }
.progress-row { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
.progress-label { color: #c0d8f0; font-size: 14px; font-weight: 500; }
.progress-info { color: #6a8eaa; font-size: 13px; }
.train-result-section { display: flex; flex-direction: column; gap: 14px; }
.train-result-img { max-height: 320px; background: #0a1118; border-radius: 6px; }
.final-metrics { display: flex; gap: 12px; flex-wrap: wrap; }
.metric-card { background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); border-radius: 8px; padding: 12px 18px; min-width: 100px; text-align: center; }
.metric-card.highlight { border-color: #67c23a; background: rgba(103,194,58,0.08); }
.metric-val { font-size: 20px; font-weight: 700; color: #e5eaf3; }
.metric-label { font-size: 11px; color: #6a8eaa; margin-top: 4px; }
.train-log-panel { background: #0a1118; border-radius: 8px; border: 1px solid rgba(255,255,255,0.05); display: flex; flex-direction: column; max-height: 300px; }
.log-header { padding: 10px 16px; background: #141e29; color: #6a8eaa; font-size: 12px; border-bottom: 1px solid rgba(255,255,255,0.05); }
.log-body { flex: 1; padding: 12px 16px; font-family: 'Courier New', Courier, monospace; font-size: 12px; overflow-y: auto; color: #4db3ff; }
.log-line { margin-bottom: 4px; }
.log-time { color: #3a5b77; margin-right: 8px; }
.log-empty { color: #5a7a90; font-size: 13px; }
.typing .cursor { animation: blink 1s infinite; }
@keyframes blink { 50% { opacity: 0; } }
</style>
