<template>
  <el-container class="workspace-layout">
    <el-aside width="320px" class="sidebar">
      <div class="sidebar-header">
        <h3>🛡️ 质检审计中心</h3>
        <p class="subtitle">仅显示 Pending Audit 状态</p>
      </div>
      <div class="image-list" v-loading="isLoading">
        <div v-if="imageList.length === 0" class="all-clear">
          <el-icon :size="40" color="#67C23A"><Select /></el-icon>
          <p>当前无积压任务</p>
        </div>
        <div
          v-for="item in imageList" :key="item.id"
          class="image-card" :class="{ active: selectedId === item.id }"
          @click="$emit('select', item)"
        >
          <div class="card-info">
            <span class="batch">{{ item.batch_number }}</span>
            <el-tag v-if="item.has_mask === false" type="success" size="small">良品</el-tag>
            <el-tag v-else type="warning" size="small">待审</el-tag>
          </div>
          <div class="card-meta">
            <span class="model">{{ item.part_model }}</span>
            <span class="time">{{ item.created_at }}</span>
          </div>
        </div>
      </div>
    </el-aside>

    <el-main class="main-canvas">
      <slot />
    </el-main>
  </el-container>
</template>

<script setup>
import { Select } from '@element-plus/icons-vue'

defineProps({
  imageList: { type: Array, default: () => [] },
  isLoading: { type: Boolean, default: false },
  selectedId: { type: Number, default: null },
})

defineEmits(['select'])
</script>

<style scoped>
.workspace-layout { height: 100%; }
.sidebar {
  background: #16212e; border-right: 1px solid #2e4055;
  display: flex; flex-direction: column; overflow: hidden;
}
.sidebar-header { padding: 16px; border-bottom: 1px solid #2e4055; }
.sidebar-header h3 { margin: 0; color: #e0e0e0; font-size: 16px; }
.subtitle { color: #666; font-size: 12px; margin: 4px 0 0; }
.image-list { flex: 1; overflow-y: auto; padding: 8px; }
.all-clear { text-align: center; padding: 40px 0; color: #67C23A; }
.image-card {
  padding: 10px 12px; margin-bottom: 6px; border-radius: 6px;
  background: #1a2a3a; cursor: pointer; border: 1px solid transparent;
  transition: all 0.2s;
}
.image-card:hover { border-color: #409eff; }
.image-card.active { border-color: #e6a23c; background: #1e2d3d; }
.card-info { display: flex; justify-content: space-between; align-items: center; }
.batch { color: #e0e0e0; font-size: 13px; font-weight: 600; }
.card-meta { display: flex; justify-content: space-between; margin-top: 4px; font-size: 11px; color: #888; }
.main-canvas { padding: 0; display: flex; flex-direction: column; }
</style>
