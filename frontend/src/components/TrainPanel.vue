<template>
  <div class="train-view">
    <div class="view-header">
      <h3>🚀 模型演化状态</h3>
      <el-button type="success" size="small" :loading="isTraining" :disabled="isTraining" @click="$emit('train')">启动训练</el-button>
      <el-button v-if="isTraining" type="danger" size="small" plain @click="$emit('stop')">终止训练</el-button>
    </div>

    <!-- 硬件状态卡片 -->
    <div class="hw-cards">
      <div class="hw-card">
        <div class="hw-label">CPU</div>
        <el-progress :percentage="hw.cpu_percent" :stroke-width="10" :color="hw.cpu_percent > 80 ? '#f56c6c' : '#409eff'" />
        <div class="hw-val">{{ hw.cpu_percent }}%</div>
      </div>
      <div class="hw-card">
        <div class="hw-label">内存</div>
        <el-progress :percentage="hw.mem_percent" :stroke-width="10" :color="hw.mem_percent > 80 ? '#f56c6c' : '#67c23a'" />
        <div class="hw-val">{{ hw.mem_used_gb }}G / {{ hw.mem_total_gb }}G</div>
      </div>
      <div v-for="gpu in hw.gpu" :key="gpu.id" class="hw-card">
        <div class="hw-label">GPU {{ gpu.id }}: {{ gpu.name }}</div>
        <el-progress :percentage="gpu.mem_percent" :stroke-width="10" :color="gpu.mem_percent > 80 ? '#f56c6c' : '#e6a23c'" />
        <div class="hw-val">{{ gpu.mem_used }}G / {{ gpu.mem_total }}G</div>
      </div>
    </div>

    <!-- 训练进度 -->
    <div class="train-progress-section">
      <div class="progress-row">
        <span class="progress-label">训练进度</span>
        <span class="progress-info">{{ hw.training.current_epoch }} / {{ hw.training.total_epochs }} epochs</span>
      </div>
      <el-progress
        :percentage="hw.training.total_epochs > 0 ? Math.round(hw.training.current_epoch / hw.training.total_epochs * 50) : 0"
        :stroke-width="14"
        :status="isTraining ? '' : (hasResult ? 'success' : '')"
      />
    </div>

    <!-- 结果图表 -->
    <div class="chart-area" v-loading="isTraining && !hasResult">
      <el-image
        v-if="hasResult" :src="resultImageUrl"
        :preview-src-list="[resultImageUrl]" fit="contain" class="result-img"
      />
      <div v-else class="chart-placeholder">
        <span v-if="isTraining">训练进行中，结果图表将在训练完成后生成...</span>
        <span v-else>点击「启动训练」开始模型微调</span>
      </div>
    </div>

    <!-- 训练结果摘要 -->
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

    <!-- 模型验收面板 -->
    <slot name="verify" />

    <!-- 训练日志 -->
    <div class="log-panel">
      <div class="log-header">📋 实时训练日志</div>
      <div class="log-content" ref="logContentRef">
        <div v-for="(line, idx) in logs" :key="idx" class="log-line">{{ line }}</div>
        <div v-if="logs.length === 0" class="log-empty">暂无日志</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick, watch } from 'vue'

const props = defineProps({
  isTraining: { type: Boolean, default: false },
  hasResult: { type: Boolean, default: false },
  resultImageUrl: { type: String, default: '' },
  hw: { type: Object, default: () => ({ cpu_percent: 0, mem_used_gb: 0, mem_total_gb: 0, mem_percent: 0, gpu: [], training: { epochs: [], current_epoch: 0, total_epochs: 100 } }) },
  finalMetrics: { type: Object, default: null },
  logs: { type: Array, default: () => [] },
})

defineEmits(['train', 'stop'])

const logContentRef = ref(null)

watch(() => props.logs.length, () => {
  nextTick(() => {
    if (logContentRef.value) {
      logContentRef.value.scrollTop = logContentRef.value.scrollHeight
    }
  })
})
</script>

<style scoped>
.train-view { display: flex; flex-direction: column; gap: 16px; }
.view-header { display: flex; align-items: center; gap: 12px; }
.view-header h3 { margin: 0; color: #e0e0e0; font-size: 16px; }

.hw-cards { display: flex; gap: 12px; flex-wrap: wrap; }
.hw-card {
  flex: 1; min-width: 160px; background: #1a2a3a; border-radius: 8px;
  padding: 12px; border: 1px solid #2e4055;
}
.hw-label { font-size: 12px; color: #888; margin-bottom: 6px; }
.hw-val { font-size: 11px; color: #aaa; margin-top: 4px; }

.train-progress-section { background: #1a2a3a; border-radius: 8px; padding: 12px; border: 1px solid #2e4055; }
.progress-row { display: flex; justify-content: space-between; margin-bottom: 8px; }
.progress-label { color: #e0e0e0; font-size: 13px; }
.progress-info { color: #888; font-size: 12px; }

.chart-area {
  background: #1a2a3a; border-radius: 8px; border: 1px solid #2e4055;
  min-height: 200px; display: flex; align-items: center; justify-content: center;
}
.result-img { width: 100%; max-height: 300px; }
.chart-placeholder { color: #666; font-size: 13px; }

.final-metrics { display: flex; gap: 12px; flex-wrap: wrap; }
.metric-card {
  flex: 1; min-width: 120px; background: #1a2a3a; border-radius: 8px;
  padding: 12px; border: 1px solid #2e4055; text-align: center;
}
.metric-card.highlight { border-color: #67c23a; }
.metric-val { font-size: 20px; font-weight: 700; color: #e0e0e0; }
.metric-label { font-size: 11px; color: #888; margin-top: 4px; }

.log-panel {
  background: #1a2a3a; border-radius: 8px; border: 1px solid #2e4055;
  display: flex; flex-direction: column; max-height: 250px;
}
.log-header { padding: 8px 12px; font-size: 13px; color: #aaa; border-bottom: 1px solid #2e4055; }
.log-content { flex: 1; overflow-y: auto; padding: 8px 12px; font-family: 'Courier New', monospace; font-size: 12px; }
.log-line { color: #8be9fd; line-height: 1.6; white-space: pre-wrap; word-break: break-all; }
.log-empty { color: #666; font-style: italic; }
</style>
