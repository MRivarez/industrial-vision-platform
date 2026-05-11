<template>
  <div class="page-wrapper">
    <!-- 顶部导航栏 -->
    <div class="navbar">
      <div class="navbar-brand">
        <span class="brand-dot"></span>
        <span class="brand-name">Industrial Vision OS</span>
        <span class="brand-tag">OPERATOR</span>
      </div>
      <div class="navbar-user">
        <el-tag size="small" class="role-badge">{{ roleLabel }}</el-tag>
        <span class="username">{{ currentUsername }}</span>
        <el-button text size="small" class="logout-btn" id="btn-logout" @click="handleLogout">
          <el-icon><SwitchButton /></el-icon> 退出
        </el-button>
      </div>
    </div>

    <!-- 主工作区 -->
    <el-container class="workspace-layout">

      <!-- 侧边栏：4分区资产管理 -->
      <el-aside width="320px" class="sidebar">
        <div class="sidebar-header">
          <div class="sidebar-title">产线数据流转中心</div>
          <el-button type="primary" class="upload-btn" size="small" @click="triggerUpload">
            + 注入新 CT 资产
          </el-button>
          <input type="file" ref="fileInput" accept="image/*" style="display: none;" @change="handleFileUpload" />
        </div>

        <div class="asset-list" v-loading="isLoadingList">
          <!-- 分区1：待标注 -->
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

          <!-- 分区2：待审核 -->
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

          <!-- 分区3：被驳回 -->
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

          <!-- 分区4：训练就绪 -->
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

          <!-- 分区5：良品 -->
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
      </el-aside>

      <!-- 主内容区 -->
      <el-main class="main-canvas">
        <div v-if="!currentImage" class="empty-state">
          <el-empty description="请从左侧选择一张工业 CT 图像" />
        </div>

        <template v-else>
          <!-- 驳回意见横幅（仅 rejected 状态显示） -->
          <div v-if="currentImage.status === 'rejected' && rejectionInfo" class="rejection-banner">
            <div class="rejection-header">
              <el-icon><Warning /></el-icon>
              <span>审计员驳回意见</span>
              <span class="rejection-meta">— {{ rejectionInfo.auditor }} · {{ rejectionInfo.timestamp }}</span>
            </div>
            <div class="rejection-reason">{{ rejectionInfo.reason }}</div>
          </div>

          <!-- 训练就绪提示横幅 -->
          <div v-if="currentImage.status === 'training_ready'" class="locked-banner">
            <el-icon><Lock /></el-icon>
            <span>此资产已通过质检并封存，标注数据已锁定，不可修改</span>
          </div>

          <!-- 待审核提示横幅 -->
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
    </el-container>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getImageList, uploadImage, getRejectionReason } from '../api/dataset.js'
import AnnotationCanvas from '../components/AnnotationCanvas.vue'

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
/* ── 整体框架 ── */
.page-wrapper {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background-color: #0f1623;
}

/* ── 导航栏 ── */
.navbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  height: 52px;
  flex-shrink: 0;
  background-color: #152030;
  border-bottom: 1px solid rgba(0, 160, 200, 0.2);
}

.navbar-brand   { display: flex; align-items: center; gap: 10px; }
.brand-dot      {
  width: 8px; height: 8px; border-radius: 50%;
  background: #00c8ff; box-shadow: 0 0 8px rgba(0,200,255,.8);
  animation: breathe 2s ease-in-out infinite;
}
@keyframes breathe { 0%,100% { opacity:1; } 50% { opacity:.4; } }
.brand-name     { font-size: 14px; font-weight: 600; color: #d0e8f8; letter-spacing: 1px; }
.brand-tag      {
  font-size: 10px; font-weight: 700; color: rgba(0,200,255,.6);
  letter-spacing: 2px; border: 1px solid rgba(0,200,255,.2);
  padding: 1px 6px; border-radius: 3px;
}
.navbar-user    { display: flex; align-items: center; gap: 12px; }
.username       { font-size: 13px; color: #7ea8c0; }
.role-badge     {
  background-color: rgba(0,100,180,.2) !important;
  border-color: rgba(0,150,220,.3) !important;
  color: #60b0dc !important;
}
.logout-btn     { color: #5a8099 !important; font-size: 13px; transition: color .2s; }
.logout-btn:hover { color: #ff7070 !important; }

/* ── 主布局 ── */
.workspace-layout {
  flex: 1; overflow: hidden; background-color: #16212e;
}

/* ── 侧边栏 ── */
.sidebar {
  background-color: #1c2b3a;
  border-right: 1px solid #2e4055;
  display: flex; flex-direction: column; overflow: hidden;
}

.sidebar-header {
  padding: 14px 16px 12px;
  border-bottom: 1px solid #2e4055;
  flex-shrink: 0;
}

.sidebar-title {
  font-size: 13px; font-weight: 600;
  color: #90b8d0; margin-bottom: 10px; letter-spacing: .5px;
}

.upload-btn { width: 100%; }

/* ── 资产列表滚动区 ── */
.asset-list {
  flex: 1; overflow-y: auto; padding: 8px 10px 16px;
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
  background-color: #233040;
  border: 1px solid transparent;
  border-radius: 6px; padding: 10px 12px;
  margin-bottom: 6px; cursor: pointer;
  transition: all .18s;
}

.asset-card:hover { border-color: rgba(0,160,220,.4); background-color: #2a3a4e; }
.asset-card.active { border-color: #0090d0; background-color: rgba(0,140,200,.12); }

/* 只读分区的卡片不显示 hover 效果（但仍可点击查看） */
.readonly-card:hover { border-color: rgba(220,160,30,.3); }
.readonly-card.active { border-color: #d08a20; background-color: rgba(200,130,20,.1); }

.rejected-card:hover  { border-color: rgba(200,60,60,.35); }
.rejected-card.active { border-color: #c04040; background-color: rgba(190,50,50,.1); }

.locked-card { opacity: .8; }
.locked-card:hover { border-color: rgba(60,180,100,.35); }
.locked-card.active { border-color: #40a060; background-color: rgba(50,160,90,.1); }

.card-main {
  display: flex; align-items: center;
  justify-content: space-between; margin-bottom: 4px;
}

.card-batch { font-size: 13px; font-weight: 600; color: #c0daf0; }
.card-sub   { font-size: 11px; color: #5a7a90; }

/* ── 主内容区 ── */
.main-canvas {
  padding: 16px 20px; background-color: #0f1623;
  display: flex; flex-direction: column; overflow: hidden; gap: 12px;
}

.empty-state {
  height: 100%; display: flex; align-items: center; justify-content: center;
}

/* ── 横幅 ── */
.rejection-banner {
  border-radius: 8px;
  padding: 12px 16px;
  background: rgba(200, 50, 50, 0.1);
  border: 1px solid rgba(200, 50, 50, 0.3);
  flex-shrink: 0;
}

.rejection-header {
  display: flex; align-items: center; gap: 8px;
  font-size: 13px; font-weight: 600; color: #e06060; margin-bottom: 6px;
}

.rejection-meta {
  font-size: 11px; font-weight: 400; color: #a05050; margin-left: auto;
}

.rejection-reason {
  font-size: 13px; color: #d0a0a0; line-height: 1.6; padding-left: 22px;
}

.locked-banner {
  display: flex; align-items: center; gap: 8px;
  padding: 10px 16px; border-radius: 6px;
  background: rgba(50, 180, 100, 0.08);
  border: 1px solid rgba(50, 180, 100, 0.25);
  color: #50c070; font-size: 13px; flex-shrink: 0;
}

.pending-banner {
  display: flex; align-items: center; gap: 8px;
  padding: 10px 16px; border-radius: 6px;
  background: rgba(220, 160, 30, 0.08);
  border: 1px solid rgba(220, 160, 30, 0.25);
  color: #c09020; font-size: 13px; flex-shrink: 0;
}
</style>