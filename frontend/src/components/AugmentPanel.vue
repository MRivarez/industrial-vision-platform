<template>
  <div class="augment-view">
    <div class="view-header">
      <h3>🖼️ 训练资产选取</h3>
      <div class="actions">
        <el-button type="info" size="small" @click="$emit('selectAll')">全选所有已封存</el-button>
        <el-button type="primary" size="small" :loading="isAugmenting" :disabled="isAugmenting" @click="$emit('augment')">
          🚀 开始增强 ({{ selectedCount }}项)
        </el-button>
        <el-button v-if="isAugmenting" type="danger" size="small" plain @click="$emit('cancel')">
          ⏹ 终止增强
        </el-button>
      </div>
    </div>

    <!-- 增强进度面板 -->
    <div v-if="isAugmenting || progress > 0" class="augment-progress-panel">
      <div class="progress-header">
        <span>📊 增强进度</span>
        <span class="progress-text">{{ progress }}% ({{ log.length > 0 ? log[log.length - 1] : '初始化中...' }})</span>
      </div>
      <el-progress :percentage="progress" :stroke-width="8" :status="isAugmenting ? '' : 'success'" />
      <div class="progress-log" ref="logPanelRef">
        <div v-for="(line, idx) in log" :key="idx" class="aug-log-line">{{ line }}</div>
      </div>
    </div>

    <!-- 资产选择网格 -->
    <div class="asset-grid" v-show="!isAugmenting">
      <div
        v-for="asset in assets" :key="asset.id"
        class="asset-card" :class="{ selected: selectedIds.includes(asset.id) }"
        @click="$emit('toggle', asset.id)"
      >
        <div class="asset-thumb-wrapper">
          <canvas class="asset-thumb-canvas" :data-asset-id="asset.id" width="180" height="120"></canvas>
        </div>
        <div class="asset-meta">
          <span>{{ asset.batch_number }}</span>
          <el-checkbox :model-value="selectedIds.includes(asset.id)" @change="$emit('toggle', asset.id)" @click.stop>&nbsp;</el-checkbox>
        </div>
      </div>
      <el-empty v-if="assets.length === 0" description="暂无可用于训练的已封存资产" />
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'

defineProps({
  assets: { type: Array, default: () => [] },
  selectedIds: { type: Array, default: () => [] },
  selectedCount: { type: Number, default: 0 },
  isAugmenting: { type: Boolean, default: false },
  progress: { type: Number, default: 0 },
  log: { type: Array, default: () => [] },
})

defineEmits(['selectAll', 'augment', 'cancel', 'toggle'])

const logPanelRef = ref(null)
</script>

<style scoped>
.augment-view { display: flex; flex-direction: column; gap: 16px; }
.view-header { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.view-header h3 { margin: 0; color: #e0e0e0; font-size: 16px; }
.actions { display: flex; gap: 8px; margin-left: auto; }

.augment-progress-panel {
  background: #1a2a3a; border-radius: 8px; padding: 12px;
  border: 1px solid #2e4055;
}
.progress-header { display: flex; justify-content: space-between; margin-bottom: 8px; }
.progress-header span:first-child { color: #e0e0e0; font-size: 13px; }
.progress-text { color: #888; font-size: 12px; }
.progress-log {
  max-height: 120px; overflow-y: auto; margin-top: 8px;
  font-family: 'Courier New', monospace; font-size: 11px;
}
.aug-log-line { color: #8be9fd; line-height: 1.5; }

.asset-grid { display: flex; flex-wrap: wrap; gap: 12px; }
.asset-card {
  width: 200px; background: #1a2a3a; border-radius: 8px;
  border: 2px solid transparent; cursor: pointer; overflow: hidden;
  transition: border-color 0.2s;
}
.asset-card:hover { border-color: #409eff; }
.asset-card.selected { border-color: #e6a23c; }
.asset-thumb-wrapper { width: 100%; height: 120px; overflow: hidden; background: #0d1520; }
.asset-thumb-canvas { width: 100%; height: 100%; object-fit: cover; }
.asset-meta {
  display: flex; justify-content: space-between; align-items: center;
  padding: 6px 8px; font-size: 12px; color: #ccc;
}
</style>
