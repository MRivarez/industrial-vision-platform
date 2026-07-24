<template>
  <section class="annotation-parameter-panel" aria-label="参数控制">
    <div class="parameter-panel-head">
      <span>参数控制</span>
      <small>{{ activeModeLabel }}</small>
    </div>

    <div class="parameter-panel-body">
      <label class="parameter-field">
        <span>缺陷类别</span>
        <el-radio-group :model-value="currentDefectType" size="small" :disabled="readonly" @update:model-value="emit('update:currentDefectType', $event)">
          <el-radio-button value="pore">气孔</el-radio-button>
          <el-radio-button value="crack">裂缝</el-radio-button>
          <el-radio-button v-for="label in customDefectLabels" :key="label" :value="label">{{ label }}</el-radio-button>
        </el-radio-group>
        <div v-if="!readonly" class="custom-defect-field">
          <el-input v-model="newDefectLabel" maxlength="30" placeholder="新建缺陷类别，如夹杂" @keyup.enter="createDefectLabel" />
          <el-button size="small" plain @click="createDefectLabel">新建</el-button>
        </div>
        <small>新建类别可用于标注与审核；纳入模型训练前需在模型类别配置中完成验收。</small>
      </label>

      <label v-if="currentDefectType === 'crack'" class="parameter-field crack-width-field">
        <span>裂纹宽度</span>
        <el-input-number
          :model-value="crackWidthPx"
          :min="1"
          :max="200"
          :step="1"
          size="small"
          controls-position="right"
          :disabled="readonly"
          @update:model-value="emit('update:crackWidthPx', $event)"
        />
        <small>真实图像像素</small>
      </label>

      <section v-if="isAiModelSelected" class="selected-model-section" aria-label="当前检测模型">
        <span>当前检测模型</span>
        <strong>{{ activeModeLabel }}</strong>
        <small>{{ modelHint }}</small>
      </section>

      <template v-if="showSubspaceControls">
      <el-divider />
      <section class="subspace-parameter-section" aria-label="流形残差参数">
        <div class="subspace-section-head">
          <span>流形残差参数</span>
          <el-button text size="small" :loading="isLoadingReferences" :disabled="readonly" @click="emit('refresh-subspace-references')">刷新</el-button>
        </div>
        <label class="parameter-field">
          <span>参考样本</span>
          <el-select
            :model-value="selectedRefIds"
            multiple
            filterable
            collapse-tags
            collapse-tags-tooltip
            :disabled="readonly || isLoadingReferences"
            placeholder="选择正常样本"
            @update:model-value="emit('update:selectedRefIds', $event)"
          >
            <el-option v-for="ref in refCandidates" :key="ref.id" :label="referenceLabel(ref)" :value="ref.id">
              <div class="reference-option">
                <img :src="`/api/v1/dataset/view/${ref.id}`" :alt="referenceLabel(ref)" />
                <span>{{ referenceLabel(ref) }}</span>
              </div>
            </el-option>
          </el-select>
          <small>仅显示审核通过的参考样本</small>
        </label>
        <div v-if="selectedReferences.length" class="reference-thumbnail-strip" aria-label="已选参考样本预览">
          <figure v-for="ref in selectedReferences" :key="ref.id" class="reference-thumbnail">
            <img :src="`/api/v1/dataset/view/${ref.id}`" :alt="referenceLabel(ref)" />
            <figcaption>{{ referenceLabel(ref) }}</figcaption>
          </figure>
        </div>
        <label class="parameter-field">
          <span>异常阈值</span>
          <el-slider :model-value="subspaceThreshold" :min="0.1" :max="0.95" :step="0.05" :disabled="readonly" @update:model-value="emit('update:subspaceThreshold', $event)" />
          <small>{{ subspaceThreshold.toFixed(2) }}</small>
        </label>
        <el-checkbox :model-value="subspaceSaveResult" :disabled="readonly" @update:model-value="emit('update:subspaceSaveResult', $event)">分析后保存结果</el-checkbox>
      </section>

      <template v-if="subspaceResult">
        <el-divider />
        <label class="parameter-field result-display-field">
          <span>结果显示</span>
          <el-slider :model-value="heatmapOpacity" :min="0.1" :max="0.8" :step="0.05" :disabled="readonly" @update:model-value="emit('update:heatmapOpacity', $event)" />
          <small>热力图透明度 {{ heatmapOpacity.toFixed(2) }}</small>
        </label>
        <div v-if="!readonly" class="parameter-actions">
          <el-button size="small" type="success" plain :loading="isSavingSubspace" @click="emit('save-subspace')">保存结果图</el-button>
          <el-button size="small" type="danger" plain @click="emit('clear-subspace')">清除结果</el-button>
        </div>
      </template>

      </template>

    </div>
  </section>
</template>

<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  currentDefectType: { type: String, required: true },
  customDefectLabels: { type: Array, default: () => [] },
  crackWidthPx: { type: Number, required: true },
  activeModeLabel: { type: String, required: true },
  selectedAiMode: { type: String, default: null },
  showSubspaceControls: { type: Boolean, default: false },
  refCandidates: { type: Array, default: () => [] },
  selectedRefIds: { type: Array, default: () => [] },
  subspaceThreshold: { type: Number, required: true },
  subspaceSaveResult: { type: Boolean, default: false },
  isLoadingReferences: { type: Boolean, default: false },
  subspaceResult: { type: Object, default: null },
  heatmapOpacity: { type: Number, required: true },
  isSavingSubspace: { type: Boolean, default: false },
  readonly: { type: Boolean, default: false },
})

const selectedReferences = computed(() => props.refCandidates.filter(ref => props.selectedRefIds.includes(ref.id)))
const newDefectLabel = ref('')
const referenceLabel = (ref) => ref.display_name || `${ref.part_model || '参考样本'} · #${ref.id}`
const isAiModelSelected = computed(() => ['ai-yolo', 'ai-unet', 'ai-subspace'].includes(props.selectedAiMode))
const modelHint = computed(() => ({
  'ai-yolo': 'YOLO+SAHI 使用项目当前部署模型执行缺陷检测。',
  'ai-unet': 'U-Net 使用项目当前部署权重执行像素级分割。',
  'ai-subspace': '请先选择参考样本并设定异常阈值。',
}[props.selectedAiMode] || ''))

const emit = defineEmits([
  'create-defect-label',
  'update:currentDefectType',
  'update:crackWidthPx',
  'update:heatmapOpacity',
  'update:selectedRefIds',
  'update:subspaceThreshold',
  'update:subspaceSaveResult',
  'refresh-subspace-references',
  'save-subspace',
  'clear-subspace',
])

const createDefectLabel = () => {
  const label = newDefectLabel.value.trim()
  if (!label) return
  emit('create-defect-label', label)
  newDefectLabel.value = ''
}
</script>

<style scoped>
.annotation-parameter-panel { flex: 0 0 auto; border: 1px solid color-mix(in srgb, var(--app-primary) 25%, var(--app-border)); border-radius: 10px; background: var(--app-panel-surface); overflow: hidden; box-shadow: inset 0 3px 0 var(--app-primary); }
.parameter-panel-head { display: flex; flex-direction: column; gap: 3px; padding: 12px 14px 10px; border-bottom: 1px solid var(--app-border); background: color-mix(in srgb, var(--app-primary) 5%, var(--app-panel-surface)); }
.parameter-panel-head span { color: var(--app-text); font-size: 14px; font-weight: 700; }.parameter-panel-head small { color: var(--app-text-faint); font-size: 11px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.parameter-panel-body { display: flex; flex-direction: column; gap: 10px; padding: 12px 14px; }.parameter-panel-body :deep(.el-divider) { margin: 1px 0; }
.parameter-field { display: flex; flex-direction: column; align-items: stretch; gap: 6px; color: var(--app-text-soft); font-size: 12px; font-weight: 600; }.parameter-field small { color: var(--app-text-faint); font-weight: 400; }
.custom-defect-field { display: flex; gap: 6px; }.custom-defect-field :deep(.el-input) { min-width: 0; }.custom-defect-field :deep(.el-button) { flex: 0 0 auto; margin: 0; }
.crack-width-field :deep(.el-input-number), .subspace-parameter-section :deep(.el-select) { width: 100%; }.result-display-field :deep(.el-slider), .subspace-parameter-section :deep(.el-slider) { margin: 3px 5px 0; }
.subspace-parameter-section { display: flex; flex-direction: column; gap: 10px; }.subspace-section-head { display: flex; align-items: center; justify-content: space-between; color: var(--app-text); font-size: 12px; font-weight: 700; }.subspace-parameter-section :deep(.el-checkbox) { color: var(--app-text-soft); font-size: 12px; }
.selected-model-section { display: flex; flex-direction: column; gap: 3px; padding: 9px 10px; border: 1px solid color-mix(in srgb, var(--app-primary) 26%, var(--app-border)); border-radius: 7px; background: color-mix(in srgb, var(--app-primary) 5%, var(--app-panel-surface)); color: var(--app-text-soft); font-size: 11px; }.selected-model-section strong { color: var(--app-text); font-size: 12px; }.selected-model-section small { color: var(--app-text-faint); line-height: 1.4; }
.reference-option { display: flex; align-items: center; gap: 8px; min-width: 0; }.reference-option img { width: 34px; height: 28px; flex: 0 0 auto; border: 1px solid var(--app-border); border-radius: 4px; object-fit: cover; background: var(--app-surface-muted); }.reference-option span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.reference-thumbnail-strip { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; }.reference-thumbnail { min-width: 0; margin: 0; padding: 4px; border: 1px solid var(--app-border); border-radius: 6px; background: var(--app-surface-muted); }.reference-thumbnail img { display: block; width: 100%; height: 44px; border-radius: 3px; object-fit: cover; background: var(--app-panel-surface); }.reference-thumbnail figcaption { overflow: hidden; margin-top: 3px; color: var(--app-text-faint); font-size: 10px; text-overflow: ellipsis; white-space: nowrap; }
.parameter-actions { display: flex; gap: 6px; }.parameter-actions :deep(.el-button) { flex: 1; margin: 0; }
</style>
