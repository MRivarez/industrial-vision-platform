<template>
  <AppShell page-title="标注工作台" :hide-nav="true" sidebar-width="320px">
    <template #sidebar>
      <div class="workspace-sidepanel">
        <div class="workspace-sidepanel-head">
          <div class="sidepanel-kicker">Annotation workspace</div>
          <h3>标注工作台</h3>
          <p>左侧统一管理待标注、待审核、驳回与训练资产。</p>
          <el-button type="primary" class="upload-btn" size="small" @click="triggerUpload">
            + 注入新 CT 资产
          </el-button>
          <input type="file" ref="fileInput" accept="image/*" style="display: none;" @change="handleFileUpload" />
        </div>

        <div class="asset-list" v-loading="isLoadingList">
          <div class="asset-section">
            <div class="section-header pending" @click="toggleSection('pending')">
              <span>
                <el-icon class="collapse-icon" :class="{ collapsed: !activeSections.includes('pending') }"><ArrowDown /></el-icon>
                ⬜ 待标注
              </span>
              <el-badge :value="pendingList.length" type="info" />
            </div>
            <div v-show="activeSections.includes('pending')" class="section-body">
              <div v-if="pendingList.length === 0" class="empty-section">暂无待处理资产</div>
              <div
                v-for="item in pendingList" :key="item.id"
                class="asset-card"
                :class="{ active: currentImage && currentImage.id === item.id }"
                @click="selectImage(item)"
              >
                <div class="card-main">
                  <span class="card-batch">{{ item.batch_number }}</span>
                  <el-tag size="small" type="info">{{ statusLabel(item.status) }}</el-tag>
                </div>
                <div class="card-sub">{{ item.part_model }} · {{ item.created_at }}</div>
              </div>
            </div>
          </div>

          <div class="asset-section">
            <div class="section-header auditing" @click="toggleSection('auditing')">
              <span>
                <el-icon class="collapse-icon" :class="{ collapsed: !activeSections.includes('auditing') }"><ArrowDown /></el-icon>
                🕐 待审核
              </span>
              <el-badge :value="auditingList.length" type="warning" />
            </div>
            <div v-show="activeSections.includes('auditing')" class="section-body">
              <div v-if="auditingList.length === 0" class="empty-section">无待审核资产</div>
              <div
                v-for="item in auditingList" :key="item.id"
                class="asset-card readonly-card"
                :class="{ active: currentImage && currentImage.id === item.id }"
                @click="selectImage(item)"
              >
                <div class="card-main">
                  <span class="card-batch">{{ item.batch_number }}</span>
                  <el-tag size="small" type="warning">待审核</el-tag>
                </div>
                <div class="card-sub">{{ item.part_model }} · {{ item.created_at }}</div>
              </div>
            </div>
          </div>

          <div class="asset-section">
            <div class="section-header rejected" @click="toggleSection('rejected')">
              <span>
                <el-icon class="collapse-icon" :class="{ collapsed: !activeSections.includes('rejected') }"><ArrowDown /></el-icon>
                ❌ 被驳回
              </span>
              <el-badge :value="rejectedList.length" type="danger" />
            </div>
            <div v-show="activeSections.includes('rejected')" class="section-body">
              <div v-if="rejectedList.length === 0" class="empty-section">无驳回资产</div>
              <div
                v-for="item in rejectedList" :key="item.id"
                class="asset-card rejected-card"
                :class="{ active: currentImage && currentImage.id === item.id }"
                @click="selectImage(item)"
              >
                <div class="card-main">
                  <span class="card-batch">{{ item.batch_number }}</span>
                  <el-tag size="small" type="danger">已驳回</el-tag>
                </div>
                <div class="card-sub">{{ item.part_model }} · {{ item.created_at }}</div>
              </div>
            </div>
          </div>

          <div class="asset-section">
            <div class="section-header ready" @click="toggleSection('ready')">
              <span>
                <el-icon class="collapse-icon" :class="{ collapsed: !activeSections.includes('ready') }"><ArrowDown /></el-icon>
                ✅ 训练就绪
              </span>
              <el-badge :value="readyList.length" type="success" />
            </div>
            <div v-show="activeSections.includes('ready')" class="section-body">
              <div v-if="readyList.length === 0" class="empty-section">无封存资产</div>
              <div
                v-for="item in readyList" :key="item.id"
                class="asset-card locked-card"
                :class="{ active: currentImage && currentImage.id === item.id }"
                @click="selectImage(item)"
              >
                <div class="card-main">
                  <span class="card-batch">{{ item.batch_number }}</span>
                  <el-tag size="small" type="success">🔒 已封存</el-tag>
                </div>
                <div class="card-sub">{{ item.part_model }} · {{ item.created_at }}</div>
              </div>
            </div>
          </div>

          <div class="asset-section" v-if="goodList.length > 0">
            <div class="section-header good" @click="toggleSection('good')">
              <span>
                <el-icon class="collapse-icon" :class="{ collapsed: !activeSections.includes('good') }"><ArrowDown /></el-icon>
                💎 良品
              </span>
              <el-badge :value="goodList.length" type="success" />
            </div>
            <div v-show="activeSections.includes('good')" class="section-body">
              <div
                v-for="item in goodList" :key="item.id"
                class="asset-card locked-card"
                :class="{ active: currentImage && currentImage.id === item.id }"
                @click="selectImage(item)"
              >
                <div class="card-main">
                  <span class="card-batch">{{ item.batch_number }}</span>
                  <el-tag size="small" type="success">💎 良品</el-tag>
                </div>
                <div class="card-sub">{{ item.part_model }} · {{ item.created_at }}</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </template>

    <div class="workspace-page">
      <div class="workspace-overview">
        <div class="overview-card primary">
          <span class="overview-label">待处理</span>
          <strong>{{ pendingList.length }}</strong>
          <small>待标注 / AI预标注 / 需人工</small>
        </div>
        <div class="overview-card warning">
          <span class="overview-label">待审核</span>
          <strong>{{ auditingList.length }}</strong>
          <small>提交后等待质检审计</small>
        </div>
        <div class="overview-card danger">
          <span class="overview-label">已驳回</span>
          <strong>{{ rejectedList.length }}</strong>
          <small>需要重新修订标注</small>
        </div>
        <div class="overview-card success">
          <span class="overview-label">训练资产</span>
          <strong>{{ readyList.length }}</strong>
          <small>已封存高质量样本</small>
        </div>
      </div>

      <el-main class="main-canvas">
        <div v-if="!currentImage" class="empty-state">
          <el-empty description="请从左侧选择一张工业 CT 图像" />
        </div>

        <template v-else>
          <div v-if="currentImage.status === 'rejected' && rejectionInfo" class="rejection-banner">
            <div class="rejection-header">
              <el-icon><Warning /></el-icon>
              <span>审计员驳回意见</span>
              <span class="rejection-meta">— {{ rejectionInfo.auditor }} · {{ rejectionInfo.timestamp }}</span>
            </div>
            <div class="rejection-reason">{{ rejectionInfo.reason }}</div>
          </div>

          <div v-if="currentImage.status === 'training_ready'" class="locked-banner">
            <el-icon><Lock /></el-icon>
            <span>此资产已通过质检并封存，标注数据已锁定，不可修改</span>
          </div>

          <div v-if="currentImage.status === 'pending_audit'" class="pending-banner">
            <el-icon><Clock /></el-icon>
            <span>此资产已提交标注，正在等待质检审核，期间标注不可修改</span>
          </div>

          <AnnotationCanvas
            :image-id="currentImage.id"
            :image-url="`/api/v1/dataset/view/${currentImage.id}`"
            :readonly="isCurrentReadonly"
            :readonly-tip="currentReadonlyTip"
          />
        </template>
      </el-main>
    </div>
  </AppShell>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getImageList, uploadImage, getRejectionReason } from '../api/dataset.js'
import AnnotationCanvas from '../components/AnnotationCanvas.vue'
import AppShell from '../components/AppShell.vue'

const router      = useRouter()
const fileInput   = ref(null)
const imageList   = ref([])
const isLoadingList = ref(false)
const currentImage  = ref(null)
const rejectionInfo = ref(null)   // 当前选中资产的驳回意见

// ── 用户信息 ──────────────────────────────────────────────────
const currentUsername = computed(() => localStorage.getItem('username') || '未知用户')
const currentRole     = computed(() => localStorage.getItem('role') || 'operator')
const roleLabel       = computed(() => ({ operator: '业务员', auditor: '审计员', admin: '管理员' }[currentRole.value] || currentRole.value))

// ── 状态分区计算属性 ──────────────────────────────────────────
const PENDING_STATUSES  = ['uploaded', 'auto_annotated', 'require_manual']
const pendingList   = computed(() => imageList.value.filter(i => PENDING_STATUSES.includes(i.status)))
const auditingList  = computed(() => imageList.value.filter(i => i.status === 'pending_audit'))
const rejectedList  = computed(() => imageList.value.filter(i => i.status === 'rejected'))
const readyList     = computed(() => imageList.value.filter(i => i.status === 'training_ready'))
const goodList      = computed(() => imageList.value.filter(i => i.status === 'good_sample'))

// ── 侧边栏折叠状态 ──────────────────────────────────────────────
// 默认展开待标注和被驳回
const activeSections = ref(['pending', 'rejected'])

const toggleSection = (sec) => {
  if (activeSections.value.includes(sec)) {
    activeSections.value = activeSections.value.filter(s => s !== sec)
  } else {
    activeSections.value.push(sec)
  }
}

// ── 当前资产是否只读 ──────────────────────────────────────────
const READONLY_STATUSES = ['pending_audit', 'training_ready', 'good_sample']
const isCurrentReadonly = computed(() => currentImage.value ? READONLY_STATUSES.includes(currentImage.value.status) : false)
const currentReadonlyTip = computed(() => {
  if (!currentImage.value) return ''
  if (currentImage.value.status === 'training_ready') return '训练就绪 · 标注已封存'
  if (currentImage.value.status === 'good_sample') return '良品 · 无缺陷样本已归档'
  if (currentImage.value.status === 'pending_audit') return '待审核 · 标注暂时锁定'
  return '只读模式'
})

// ── 状态标签文字 ──────────────────────────────────────────────
const statusLabel = (status) => ({
  uploaded: '待标注',
  auto_annotated: 'AI预标注',
  require_manual: '需人工',
  pending_audit: '待审核',
  rejected: '已驳回',
  training_ready: '已封存',
  good_sample: '良品'
}[status] || status)

// ── 退出登录 ──────────────────────────────────────────────────
const handleLogout = () => {
  ElMessageBox.confirm('确认退出并断开当前连接？', '退出确认', {
    confirmButtonText: '确认退出', cancelButtonText: '取消', type: 'warning'
  }).then(() => {
    localStorage.clear()
    router.push('/login')
    ElMessage.success('已安全断开连接')
  }).catch(() => {})
}

// ── 加载资产列表 ──────────────────────────────────────────────
const fetchList = async () => {
  isLoadingList.value = true
  try {
    const res = await getImageList()
    imageList.value = res.data
  } catch (e) {
    console.error('列表加载失败')
  } finally {
    isLoadingList.value = false
  }
}

// ── 上传新资产 ────────────────────────────────────────────────
const triggerUpload = () => fileInput.value.click()

const handleFileUpload = async (event) => {
  const file = event.target.files[0]
  if (!file) return
  const formData = new FormData()
  formData.append('batch_number', `B-${new Date().getTime().toString().slice(-6)}`)
  formData.append('part_model', 'Gear-Standard')
  formData.append('file', file)
  try {
    await uploadImage(formData)
    ElMessage.success('资产注入成功')
    await fetchList()
  } catch (e) {
    console.error('上传失败')
  } finally {
    event.target.value = ''
  }
}

// ── 选择资产（自动加载驳回意见） ─────────────────────────────
const selectImage = async (item) => {
  currentImage.value  = item
  rejectionInfo.value = null

  if (item.status === 'rejected') {
    try {
      const res = await getRejectionReason(item.id)
      rejectionInfo.value = res
    } catch (e) {
      console.error('驳回意见加载失败')
    }
  }
}

onMounted(() => fetchList())
</script>

<style scoped>
.workspace-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
  height: calc(100vh - 138px);
  min-height: 0;
}

.workspace-overview {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
}

.overview-card {
  padding: 16px 18px;
  border-radius: var(--app-radius-md);
  background: var(--app-panel-surface);
  border: 1px solid var(--app-border);
  box-shadow: var(--app-shadow-sm);
}

.overview-card strong {
  display: block;
  margin-top: 10px;
  font-size: 28px;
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
.overview-card.danger { background: linear-gradient(135deg, color-mix(in srgb, var(--app-danger-soft) 88%, transparent), var(--app-panel-surface)); }
.overview-card.success { background: linear-gradient(135deg, color-mix(in srgb, var(--app-success-soft) 88%, transparent), var(--app-panel-surface)); }

.workspace-sidepanel {
  display: flex;
  flex-direction: column;
  min-height: 0;
  height: 100%;
}

.workspace-sidepanel-head {
  padding: 10px 10px 16px;
}

.sidepanel-kicker {
  font-size: 12px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--app-text-faint);
}

.workspace-sidepanel-head h3 {
  margin: 6px 0 8px;
  font-size: 24px;
  color: var(--app-text);
}

.workspace-sidepanel-head p {
  margin: 0 0 14px;
  font-size: 13px;
  line-height: 1.6;
  color: var(--app-text-soft);
}

/* ── 资产列表滚动区 ── */
.asset-list {
  flex: 1; overflow-y: auto; padding: 12px 10px 18px;
}

.asset-list::-webkit-scrollbar { width: 4px; }
.asset-list::-webkit-scrollbar-thumb { background: #2e4055; border-radius: 2px; }

/* ── 分区 ── */
.asset-section {
  margin-bottom: 10px;
}

.section-header {
  display: flex; align-items: center; justify-content: space-between;
  padding: 6px 10px; border-radius: 5px;
  font-size: 12px; font-weight: 700; letter-spacing: .5px;
  margin-bottom: 6px; cursor: pointer; user-select: none;
  transition: opacity 0.2s;
}
.section-header:hover { opacity: 0.85; }

.section-header span { display: flex; align-items: center; gap: 4px; }
.collapse-icon { transition: transform 0.3s ease; }
.collapse-icon.collapsed { transform: rotate(-90deg); }

.section-header.pending   { background: rgba(64,130,200,.12);  color: #6baad8; }
.section-header.auditing  { background: rgba(230,162,60,.1);   color: #c8902a; }
.section-header.rejected  { background: rgba(210,60,60,.1);    color: #d06060; }
.section-header.ready     { background: rgba(80,190,120,.1);   color: #60b880; }
.section-header.good      { background: rgba(0,212,170,.1);   color: #00d4aa; }

.empty-section {
  font-size: 12px; color: #3a5468; text-align: center; padding: 8px 0;
}

/* ── 资产卡片 ── */
.asset-card {
  background: var(--app-surface);
  border: 1px solid var(--app-border);
  border-radius: 14px; padding: 12px 14px;
  margin-bottom: 8px; cursor: pointer;
  transition: all .18s;
  box-shadow: var(--app-shadow-sm);
}

.asset-card:hover { border-color: color-mix(in srgb, var(--app-primary) 45%, transparent); background-color: var(--app-surface-strong); }
.asset-card.active { border-color: var(--app-primary); background-color: color-mix(in srgb, var(--app-primary-soft) 92%, transparent); }

/* 只读分区的卡片不显示 hover 效果（但仍可点击查看） */
.readonly-card:hover { border-color: color-mix(in srgb, var(--app-warning) 40%, transparent); }
.readonly-card.active { border-color: color-mix(in srgb, var(--app-warning) 85%, #0000); background-color: color-mix(in srgb, var(--app-warning-soft) 92%, transparent); }

.rejected-card:hover  { border-color: color-mix(in srgb, var(--app-danger) 42%, transparent); }
.rejected-card.active { border-color: color-mix(in srgb, var(--app-danger) 85%, #0000); background-color: color-mix(in srgb, var(--app-danger-soft) 90%, transparent); }

.locked-card { opacity: .8; }
.locked-card:hover { border-color: color-mix(in srgb, var(--app-success) 42%, transparent); }
.locked-card.active { border-color: color-mix(in srgb, var(--app-success) 85%, #0000); background-color: color-mix(in srgb, var(--app-success-soft) 90%, transparent); }

.card-main {
  display: flex; align-items: center;
  justify-content: space-between; margin-bottom: 4px;
}

.card-batch { font-size: 13px; font-weight: 600; color: var(--app-text); }
.card-sub   { font-size: 11px; color: var(--app-text-soft); }

/* ── 主内容区 ── */
.main-canvas {
  flex: 1;
  min-height: 0;
  padding: 16px 20px;
  background-color: var(--app-canvas-surface);
  display: flex; flex-direction: column; overflow: hidden; gap: 12px;
  border: 1px solid var(--app-border);
  border-radius: var(--app-radius-lg);
  box-shadow: var(--app-shadow-sm);
}

.empty-state {
  height: 100%; display: flex; align-items: center; justify-content: center;
  background: color-mix(in srgb, var(--app-surface) 78%, transparent);
  border: 1px solid var(--app-border);
  border-radius: var(--app-radius-lg);
}

/* ── 横幅 ── */
.rejection-banner {
  border-radius: 8px;
  padding: 12px 16px;
  background: var(--app-danger-soft);
  border: 1px solid color-mix(in srgb, var(--app-danger) 24%, transparent);
  flex-shrink: 0;
  box-shadow: var(--app-shadow-sm);
}

.rejection-header {
  display: flex; align-items: center; gap: 8px;
  font-size: 13px; font-weight: 600; color: var(--app-danger); margin-bottom: 6px;
}

.rejection-meta {
  font-size: 11px; font-weight: 400; color: var(--app-text-soft); margin-left: auto;
}

.rejection-reason {
  font-size: 13px; color: var(--app-text); line-height: 1.6; padding-left: 22px;
}

.locked-banner {
  display: flex; align-items: center; gap: 8px;
  padding: 10px 16px; border-radius: 6px;
  background: var(--app-success-soft);
  border: 1px solid color-mix(in srgb, var(--app-success) 24%, transparent);
  color: var(--app-success); font-size: 13px; flex-shrink: 0;
  box-shadow: var(--app-shadow-sm);
}

.pending-banner {
  display: flex; align-items: center; gap: 8px;
  padding: 10px 16px; border-radius: 6px;
  background: var(--app-warning-soft);
  border: 1px solid color-mix(in srgb, var(--app-warning) 26%, transparent);
  color: var(--app-warning); font-size: 13px; flex-shrink: 0;
  box-shadow: var(--app-shadow-sm);
}
</style>