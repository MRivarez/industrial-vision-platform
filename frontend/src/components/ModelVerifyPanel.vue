<template>
  <div class="model-verify-panel">
    <div class="verify-header">
      <h4>🔬 模型验收测试</h4>
      <span class="verify-hint">选择一张图片测试新模型效果，满意后再部署上线</span>
    </div>
    <div class="verify-controls">
      <el-select v-model="selectedImageId" placeholder="选择测试图片" size="small" style="width: 240px" filterable>
        <el-option
          v-for="asset in assets" :key="asset.id"
          :label="`${asset.batch_number} (${asset.part_model})`"
          :value="asset.id"
        />
      </el-select>
      <el-button type="warning" size="small" :loading="isTesting" :disabled="!selectedImageId" @click="$emit('test', selectedImageId)">
        🧪 测试推理
      </el-button>
      <el-button type="success" size="small" :loading="isDeploying" :disabled="!hasTested" @click="$emit('deploy')">
        ✅ 部署上线
      </el-button>
      <el-button type="danger" size="small" plain :disabled="!hasTested" @click="$emit('discard')">
        ❌ 丢弃模型
      </el-button>
    </div>

    <!-- 测试结果 -->
    <div v-if="detections.length > 0" class="test-results">
      <el-tag type="warning" size="small">检出 {{ detections.length }} 个缺陷</el-tag>
      <div v-for="(d, i) in detections" :key="i" class="detection-item">
        <span class="det-label" :style="{ color: defectColor(d.label) }">
          {{ defectLabel(d.label) }}
        </span>
        <span class="det-conf">置信度 {{ (d.confidence * 100).toFixed(1) }}%</span>
      </div>
    </div>
    <div v-else-if="hasTested" class="test-results">
      <el-tag type="success" size="small">未检出缺陷（良品）</el-tag>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { defectColor, defectLabel } from '../utils/defectLabel.js'

const props = defineProps({
  assets: { type: Array, default: () => [] },
  detections: { type: Array, default: () => [] },
  isTesting: { type: Boolean, default: false },
  isDeploying: { type: Boolean, default: false },
  hasTested: { type: Boolean, default: false },
})

defineEmits(['test', 'deploy', 'discard'])

const selectedImageId = ref(null)
</script>

<style scoped>
.model-verify-panel {
  background: #1a2a3a; border-radius: 8px; padding: 16px;
  border: 1px solid #2e4055;
}
.verify-header { margin-bottom: 12px; }
.verify-header h4 { margin: 0; color: #e0e0e0; font-size: 14px; }
.verify-hint { font-size: 12px; color: #888; }
.verify-controls { display: flex; gap: 8px; flex-wrap: wrap; }

.test-results { margin-top: 12px; display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.detection-item {
  display: flex; gap: 6px; align-items: center;
  background: #0d1520; padding: 4px 8px; border-radius: 4px; font-size: 12px;
}
.det-label { font-weight: 600; }
.det-conf { color: #888; }
</style>
