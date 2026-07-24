<template>
  <aside class="defect-result-panel" aria-label="缺陷结果">
    <div class="defect-result-head">
      <div>
        <span class="panel-kicker">缺陷实例</span>
        <strong>缺陷结果</strong>
      </div>
      <el-tag size="small" type="info">{{ items.length }}</el-tag>
    </div>

    <div v-if="items.length === 0" class="defect-result-empty">
      <strong>尚未识别缺陷</strong>
      <span>运行自动标注，或在画布中手工标注。</span>
      <small>示例：气孔 0、气孔 1、裂纹 0</small>
    </div>

    <div v-else class="defect-result-list">
      <article
        v-for="item in items"
        :key="item.id"
        class="defect-result-item"
        :class="{ selected: selectedId === item.id }"
        @click="emit('select', item.id)"
      >
        <div class="defect-result-main">
          <span class="defect-swatch" :style="{ '--defect-color': defectColor(item.label) }"></span>
          <div class="defect-result-copy">
            <strong>{{ defectLabel(item.label) }} {{ item.index - 1 }}</strong>
            <span>{{ displayName(item) }} · {{ sourceLabel(item.source) }}</span>
          </div>
        </div>

        <div v-if="!readonly" class="defect-result-actions" @click.stop>
          <label class="defect-action-field">
            <span>类别</span>
            <select :value="item.label" @change="emit('label-change', item.id, $event.target.value)">
              <option v-for="option in editableDefectLabels(item.source, customDefectLabels)" :key="option.value" :value="option.value">
                {{ option.label }}
              </option>
            </select>
          </label>
          <el-button
            v-if="canEditShape(item)"
            size="small"
            text
            @click="emit('shape-edit', item.id)"
          >{{ editingId === item.id ? '完成形状' : '改形状' }}</el-button>
          <el-button size="small" type="danger" text @click="emit('delete', item.id)">删除</el-button>
        </div>
      </article>
    </div>
  </aside>
</template>

<script setup>
import { defectColor, defectLabel, editableDefectLabels } from '../utils/defectLabel.js'

defineProps({
  items: { type: Array, default: () => [] },
  selectedId: { type: Number, default: null },
  editingId: { type: Number, default: null },
  readonly: { type: Boolean, default: false },
  customDefectLabels: { type: Array, default: () => [] },
  displayName: { type: Function, required: true },
  sourceLabel: { type: Function, required: true },
  canEditShape: { type: Function, required: true },
})

const emit = defineEmits(['select', 'label-change', 'shape-edit', 'delete'])
</script>

<style scoped>
.defect-result-panel { width: 304px; flex: 0 0 304px; display: flex; flex-direction: column; min-height: 0; border: 1px solid color-mix(in srgb, var(--app-primary) 25%, var(--app-border)); border-radius: 10px; background: var(--app-panel-surface); overflow: hidden; box-shadow: inset 0 3px 0 var(--app-primary); }
.defect-result-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 13px 14px 11px; border-bottom: 1px solid var(--app-border); background: color-mix(in srgb, var(--app-primary) 5%, var(--app-panel-surface)); }
.defect-result-head > div { display: flex; flex-direction: column; gap: 2px; }
.defect-result-head strong { color: var(--app-text); font-size: 14px; }
.panel-kicker { color: var(--app-primary); font-size: 10px; letter-spacing: .12em; font-weight: 700; }
.defect-result-list { flex: 1; min-height: 0; overflow-y: auto; padding: 8px; }
.defect-result-empty { display: flex; flex-direction: column; gap: 7px; padding: 24px 16px; color: var(--app-text-muted); font-size: 12px; line-height: 1.5; }
.defect-result-empty strong { color: var(--app-text-soft); font-size: 13px; }
.defect-result-empty small { color: var(--app-text-faint); }
.defect-result-item { display: flex; flex-direction: column; gap: 9px; padding: 10px; border: 1px solid var(--app-border); border-radius: 8px; margin-bottom: 8px; background: color-mix(in srgb, var(--app-surface-muted) 72%, transparent); cursor: pointer; transition: .2s ease; }
.defect-result-item:hover { border-color: color-mix(in srgb, var(--app-primary) 35%, var(--app-border)); }
.defect-result-item.selected { border-color: color-mix(in srgb, var(--app-primary) 58%, transparent); background: color-mix(in srgb, var(--app-primary) 10%, var(--app-surface-muted)); box-shadow: 0 0 0 1px color-mix(in srgb, var(--app-primary) 14%, transparent); }
.defect-result-main { display: flex; align-items: flex-start; gap: 9px; min-width: 0; }
.defect-swatch { width: 9px; height: 9px; flex: 0 0 auto; margin-top: 5px; border-radius: 50%; background: var(--defect-color); box-shadow: 0 0 0 3px color-mix(in srgb, var(--defect-color) 16%, transparent); }
.defect-result-copy { min-width: 0; display: flex; flex-direction: column; gap: 2px; }
.defect-result-copy strong { color: var(--app-text); font-size: 13px; line-height: 1.35; }
.defect-result-copy span { color: var(--app-text-faint); font-size: 11px; line-height: 1.3; overflow-wrap: anywhere; }
.defect-result-actions { display: flex; align-items: center; gap: 5px; flex-wrap: wrap; }
.defect-action-field { display: inline-flex; align-items: center; gap: 4px; color: var(--app-text-faint); font-size: 11px; }
.defect-action-field select { height: 25px; min-width: 74px; border: 1px solid var(--app-border); border-radius: 4px; background: var(--app-panel-surface); color: var(--app-text); font-size: 12px; }
@media (max-width: 1050px) { .defect-result-panel { width: 248px; flex-basis: 248px; } }
</style>
