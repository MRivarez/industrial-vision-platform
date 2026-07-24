<template>
  <AppShell page-title="标注工作台" :hide-nav="true" sidebar-width="320px">
    <template #sidebar>
      <SampleStatusSidebar
        :pending="[...pendingList, ...rejectedList]"
        :auditing="auditingList"
        :approved="approvedList"
        :good="goodList"
        :current-image-id="currentImage?.id"
        :loading="isLoadingList"
        @select="selectImage"
        @upload="triggerUpload"
        @rename="openRenameDialog"
      />
      <input ref="fileInput" type="file" accept="image/*" hidden @change="handleFileUpload" />
    </template>

    <div class="workspace-page">
      <el-main class="main-canvas">
        <div v-if="!currentImage" class="empty-state">
          <el-empty description="请从左侧样本队列选择一张工业 CT 图像" />
        </div>

        <template v-else>
          <div v-if="currentImage.status === 'rejected' && rejectionInfo" class="workflow-banner rejection-banner">
            <el-icon><Warning /></el-icon>
            <div><strong>需返修</strong><span>{{ rejectionInfo.reason }}</span></div>
            <small>{{ rejectionInfo.auditor }} · {{ rejectionInfo.timestamp }}</small>
          </div>
          <div v-if="currentImage.status === 'training_ready'" class="workflow-banner locked-banner">
            <el-icon><Lock /></el-icon><span>审核已通过：标注数据已封存，不可修改。</span>
          </div>
          <div v-if="currentImage.status === 'pending_audit'" class="workflow-banner pending-banner">
            <el-icon><Clock /></el-icon><span>已标注待审核：审核期间标注暂时锁定。</span>
          </div>
          <div v-if="currentImage.status === 'good_sample'" class="workflow-banner locked-banner">
            <el-icon><CircleCheck /></el-icon><span>零缺陷样本：已归档为正常样本，不可修改。</span>
          </div>

          <AnnotationCanvas
            :image-id="currentImage.id"
            :image-url="`/api/v1/dataset/view/${currentImage.id}`"
            :readonly="isCurrentReadonly"
            :readonly-tip="currentReadonlyTip"
          />
        </template>
      </el-main>

      <el-dialog v-model="showUploadDialog" title="导入 CT 图像" width="520px" :close-on-click-modal="false" @closed="resetUploadDraft">
        <el-alert type="info" :closable="false" show-icon title="命名规则：工件名称-产线/工位-采集日期-序号" />
        <el-form class="sample-name-form" label-position="top">
          <el-form-item label="已选图像"><el-input :model-value="selectedUploadFile?.name || ''" disabled /></el-form-item>
          <div class="name-form-grid">
            <el-form-item label="工件名称"><el-input v-model="uploadDraft.partName" @change="applyNamingRule" /></el-form-item>
            <el-form-item label="产线/工位"><el-input v-model="uploadDraft.lineCode" @change="applyNamingRule" /></el-form-item>
            <el-form-item label="采集日期"><el-date-picker v-model="uploadDraft.capturedDate" type="date" value-format="YYYY-MM-DD" @change="applyNamingRule" /></el-form-item>
            <el-form-item label="序号"><el-input-number v-model="uploadDraft.sequence" :min="1" :max="999999" controls-position="right" @change="applyNamingRule" /></el-form-item>
          </div>
          <el-form-item label="样本名称"><el-input v-model="uploadDraft.sampleName" maxlength="180" show-word-limit /></el-form-item>
          <small class="field-hint">该名称将显示在标注、审核与追溯界面；内部批次号由系统维护。</small>
        </el-form>
        <template #footer><el-button @click="showUploadDialog = false">取消</el-button><el-button type="primary" :loading="isUploading" @click="submitUpload">导入并进入流程</el-button></template>
      </el-dialog>

      <el-dialog v-model="showRenameDialog" title="修改样本名称" width="440px" :close-on-click-modal="false">
        <el-form label-position="top"><el-form-item label="样本名称"><el-input v-model="renameDraft" maxlength="180" show-word-limit /></el-form-item></el-form>
        <template #footer><el-button @click="showRenameDialog = false">取消</el-button><el-button type="primary" :loading="isRenaming" @click="submitRename">保存名称</el-button></template>
      </el-dialog>
    </div>
  </AppShell>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { getImageList, getRejectionReason, renameImage, uploadImage } from '../api/dataset.js'
import { buildSampleName, normalizeSampleName } from '../utils/sampleNaming.js'
import AnnotationCanvas from '../components/AnnotationCanvas.vue'
import AppShell from '../components/AppShell.vue'
import SampleStatusSidebar from '../components/SampleStatusSidebar.vue'

const fileInput = ref(null)
const imageList = ref([])
const isLoadingList = ref(false)
const currentImage = ref(null)
const rejectionInfo = ref(null)
const selectedUploadFile = ref(null)
const showUploadDialog = ref(false)
const isUploading = ref(false)
const showRenameDialog = ref(false)
const renameTarget = ref(null)
const renameDraft = ref('')
const isRenaming = ref(false)
const today = new Date().toISOString().slice(0, 10)
const createUploadDraft = () => ({ partName: '齿轮壳体', lineCode: 'L01', capturedDate: today, sequence: 1, sampleName: '' })
const uploadDraft = ref(createUploadDraft())

const pendingList = computed(() => imageList.value.filter(item => ['uploaded', 'auto_annotated', 'require_manual'].includes(item.status)))
const auditingList = computed(() => imageList.value.filter(item => item.status === 'pending_audit'))
const rejectedList = computed(() => imageList.value.filter(item => item.status === 'rejected'))
const approvedList = computed(() => imageList.value.filter(item => item.status === 'training_ready'))
const goodList = computed(() => imageList.value.filter(item => item.status === 'good_sample'))

const READONLY_STATUSES = ['pending_audit', 'training_ready', 'good_sample']
const isCurrentReadonly = computed(() => currentImage.value ? READONLY_STATUSES.includes(currentImage.value.status) : false)
const currentReadonlyTip = computed(() => {
  const status = currentImage.value?.status
  if (status === 'training_ready') return '审核通过 · 标注已封存'
  if (status === 'good_sample') return '零缺陷样本 · 已归档'
  if (status === 'pending_audit') return '已标注待审核 · 标注暂时锁定'
  return ''
})

const fetchList = async () => {
  isLoadingList.value = true
  try {
    const response = await getImageList()
    imageList.value = response.data
  } catch (error) {
    console.error('样本列表加载失败', error)
  } finally {
    isLoadingList.value = false
  }
}

const triggerUpload = () => fileInput.value?.click()

const handleFileUpload = async (event) => {
  const file = event.target.files?.[0]
  if (!file) return
  selectedUploadFile.value = file
  uploadDraft.value = createUploadDraft()
  applyNamingRule()
  showUploadDialog.value = true
  event.target.value = ''
}

const applyNamingRule = () => {
  try {
    uploadDraft.value.sampleName = buildSampleName(uploadDraft.value)
  } catch (error) {
    console.error('生成样本名称失败', error)
  }
}

const resetUploadDraft = () => {
  selectedUploadFile.value = null
  uploadDraft.value = createUploadDraft()
}

const submitUpload = async () => {
  if (!selectedUploadFile.value) return
  let displayName
  try {
    displayName = normalizeSampleName(uploadDraft.value.sampleName)
  } catch (error) {
    ElMessage.warning(error.message)
    return
  }
  isUploading.value = true
  const formData = new FormData()
  formData.append('batch_number', `SYS-${Date.now()}`)
  formData.append('part_model', uploadDraft.value.partName.trim())
  formData.append('display_name', displayName)
  formData.append('file', selectedUploadFile.value)
  try {
    await uploadImage(formData)
    ElMessage.success('图像已按命名规则导入')
    showUploadDialog.value = false
    await fetchList()
  } catch (error) {
    console.error('图像导入失败', error)
  } finally {
    isUploading.value = false
  }
}

const openRenameDialog = (item) => {
  renameTarget.value = item
  renameDraft.value = item.display_name || item.batch_number
  showRenameDialog.value = true
}

const submitRename = async () => {
  if (!renameTarget.value) return
  let displayName
  try {
    displayName = normalizeSampleName(renameDraft.value)
  } catch (error) {
    ElMessage.warning(error.message)
    return
  }
  isRenaming.value = true
  try {
    await renameImage(renameTarget.value.id, displayName)
    await fetchList()
    if (currentImage.value?.id === renameTarget.value.id) currentImage.value = imageList.value.find(item => item.id === renameTarget.value.id) || currentImage.value
    showRenameDialog.value = false
    ElMessage.success('样本名称已更新')
  } catch (error) {
    console.error('更新样本名称失败', error)
  } finally {
    isRenaming.value = false
  }
}

const selectImage = async (item) => {
  currentImage.value = item
  rejectionInfo.value = null
  if (item.status !== 'rejected') return
  try {
    rejectionInfo.value = await getRejectionReason(item.id)
  } catch (error) {
    console.error('返修意见加载失败', error)
  }
}

onMounted(fetchList)
</script>

<style scoped>
.workspace-page { height: calc(100vh - 138px); min-height: 0; }
.main-canvas { height: 100%; box-sizing: border-box; display: flex; flex-direction: column; gap: 12px; padding: 14px; overflow: hidden; border: 1px solid var(--app-border); border-radius: var(--app-radius-lg); background: var(--app-canvas-surface); box-shadow: var(--app-shadow-sm); }
.empty-state { flex: 1; display: grid; place-items: center; border: 1px solid var(--app-border); border-radius: var(--app-radius-lg); background: color-mix(in srgb, var(--app-surface) 78%, transparent); }
.workflow-banner { display: flex; align-items: center; gap: 9px; padding: 10px 13px; border-radius: 8px; font-size: 13px; flex-shrink: 0; }
.workflow-banner div { display: flex; align-items: baseline; gap: 8px; min-width: 0; }.workflow-banner div span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }.workflow-banner small { margin-left: auto; color: var(--app-text-soft); white-space: nowrap; }
.rejection-banner { color: var(--app-danger); border: 1px solid color-mix(in srgb, var(--app-danger) 26%, transparent); background: var(--app-danger-soft); }.locked-banner { color: var(--app-success); border: 1px solid color-mix(in srgb, var(--app-success) 26%, transparent); background: var(--app-success-soft); }.pending-banner { color: var(--app-warning); border: 1px solid color-mix(in srgb, var(--app-warning) 28%, transparent); background: var(--app-warning-soft); }
.sample-name-form { margin-top: 16px; }.name-form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0 12px; }.name-form-grid :deep(.el-date-editor), .name-form-grid :deep(.el-input-number) { width: 100%; }.field-hint { display: block; margin-top: -10px; color: var(--app-text-faint); line-height: 1.5; }
</style>
