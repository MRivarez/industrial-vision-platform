<template>
  <div class="sample-status-sidebar">
    <div class="sample-status-head">
      <span class="sample-status-kicker">样本流转</span>
      <h2>样本队列</h2>
      <p>按当前责任环节处理图像样本。</p>
      <el-button type="primary" size="small" class="sample-upload" @click="emit('upload')">导入 CT 图像</el-button>
    </div>

    <div v-loading="loading" class="sample-status-list">
      <section v-for="group in groups" :key="group.key" class="sample-status-group">
        <button class="sample-status-group-head" type="button" @click="toggle(group.key)">
          <span><el-icon :class="{ collapsed: !expanded.includes(group.key) }"><ArrowDown /></el-icon>{{ group.label }}</span>
          <el-badge :value="group.items.length" :type="group.badge" />
        </button>
        <div v-show="expanded.includes(group.key)" class="sample-status-group-body">
          <div v-if="group.items.length === 0" class="sample-status-empty">暂无样本</div>
          <div
            v-for="item in group.items"
            :key="item.id"
            role="button"
            tabindex="0"
            class="sample-card"
            :class="{ active: currentImageId === item.id }"
            @click="emit('select', item)"
            @keydown.enter="emit('select', item)"
            @keydown.space.prevent="emit('select', item)"
          >
            <span class="sample-card-main"><strong>{{ sampleDisplayName(item) }}</strong><el-tag size="small" :type="item.status === 'rejected' ? 'danger' : group.badge">{{ item.status === 'rejected' ? '需返修' : group.itemLabel }}</el-tag></span>
            <span class="sample-card-meta">{{ item.part_model }} · {{ item.created_at }}</span>
            <span class="sample-card-actions"><el-button link size="small" @click.stop="emit('rename', item)">修改名称</el-button></span>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  pending: { type: Array, default: () => [] },
  auditing: { type: Array, default: () => [] },
  approved: { type: Array, default: () => [] },
  good: { type: Array, default: () => [] },
  currentImageId: { type: Number, default: null },
  loading: { type: Boolean, default: false },
})

const emit = defineEmits(['select', 'upload', 'rename'])
const expanded = ref(['pending', 'auditing', 'approved', 'good'])
const groups = computed(() => [
  { key: 'pending', label: '待标注', itemLabel: '待处理', badge: 'info', items: props.pending },
  { key: 'auditing', label: '已标注待审核', itemLabel: '待审核', badge: 'warning', items: props.auditing },
  { key: 'approved', label: '审核通过', itemLabel: '已通过', badge: 'success', items: props.approved },
  { key: 'good', label: '零缺陷样本', itemLabel: '零缺陷', badge: 'success', items: props.good },
])

const rejectedStatusLabel = { rejected: '需返修' }
void rejectedStatusLabel

const sampleDisplayName = (item) => {
  const displayName = item.display_name?.trim()
  if (displayName && !/^B-\d+$/.test(displayName)) return displayName
  const date = item.created_at?.slice(0, 10) || '日期未知'
  return `${item.part_model || '未命名工件'} · ${date} · 样本 ${item.id}`
}

const toggle = (key) => {
  expanded.value = expanded.value.includes(key)
    ? expanded.value.filter(item => item !== key)
    : [...expanded.value, key]
}
</script>

<style scoped>
.sample-status-sidebar { height: 100%; min-height: 0; display: flex; flex-direction: column; }
.sample-status-head { padding: 12px 10px 16px; border-bottom: 1px solid var(--app-border); }
.sample-status-kicker { color: var(--app-primary); font-size: 10px; letter-spacing: .14em; font-weight: 700; }
.sample-status-head h2 { margin: 6px 0; color: var(--app-text); font-size: 22px; letter-spacing: .02em; }
.sample-status-head p { margin: 0 0 12px; color: var(--app-text-soft); font-size: 12px; line-height: 1.5; }
.sample-upload { width: 100%; height: 32px; font-weight: 600; }
.sample-status-list { flex: 1; min-height: 0; overflow-y: auto; padding: 12px 10px 16px; }
.sample-status-group { margin-bottom: 12px; }
.sample-status-group-head { width: 100%; display: flex; align-items: center; justify-content: space-between; border: 1px solid transparent; border-left-color: var(--app-primary); border-radius: 6px; padding: 7px 8px; background: color-mix(in srgb, var(--app-primary) 5%, var(--app-surface-muted)); color: var(--app-text-soft); font-size: 12px; font-weight: 700; cursor: pointer; }
.sample-status-group-head span { display: flex; align-items: center; gap: 5px; }
.sample-status-group-head .el-icon { transition: transform .2s ease; }.sample-status-group-head .collapsed { transform: rotate(-90deg); }
.sample-status-group-body { display: flex; flex-direction: column; gap: 5px; padding: 6px 0 2px; }
.sample-status-empty { padding: 7px; text-align: center; color: var(--app-text-faint); font-size: 12px; }
.sample-card { width: 100%; border: 1px solid var(--app-border); border-radius: 7px; padding: 9px; text-align: left; background: var(--app-panel-surface); color: var(--app-text); cursor: pointer; transition: .18s ease; }
.sample-card:hover, .sample-card.active { border-color: color-mix(in srgb, var(--app-primary) 54%, var(--app-border)); background: color-mix(in srgb, var(--app-primary) 8%, var(--app-panel-surface)); box-shadow: inset 3px 0 0 var(--app-primary); }
.sample-card-main { display: flex; align-items: center; justify-content: space-between; gap: 6px; font-size: 12px; }.sample-card-main strong { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.sample-card-meta { display: block; margin-top: 5px; color: var(--app-text-faint); font-size: 11px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.sample-card-actions { display: flex; justify-content: flex-end; margin-top: 3px; }.sample-card-actions :deep(.el-button) { padding: 0; font-size: 11px; }
</style>
