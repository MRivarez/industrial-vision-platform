<template>
  <div class="manage-panel">
    <!-- 搜索与筛选 -->
    <div class="manage-toolbar">
      <el-input v-model="searchText" placeholder="搜索批次号 / 型号" clearable size="small" style="width: 240px;" />
      <el-select v-model="statusFilter" placeholder="状态筛选" clearable size="small" style="width: 160px;">
        <el-option label="全部" value="" />
        <el-option v-for="(info, key) in statusOptions" :key="key" :label="info.label" :value="key" />
      </el-select>
      <div class="stats">
        <span>共 {{ assets.length }} 项资产</span>
      </div>
    </div>

    <!-- 资产表格 -->
    <el-table :data="filteredAssets" stripe size="small" style="width: 100%;" max-height="500">
      <el-table-column prop="id" label="ID" width="60" />
      <el-table-column prop="batch_number" label="批次号" width="160" />
      <el-table-column prop="part_model" label="型号" width="120" />
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="getStatusType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="operator" label="操作员" width="100" />
      <el-table-column prop="created_at" label="上传时间" width="140" />
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{ row }">
          <el-button size="small" type="primary" link @click="$emit('view', row)">查看</el-button>
          <el-popconfirm title="确定删除该资产？" @confirm="$emit('delete', row.id)">
            <template #reference>
              <el-button size="small" type="danger" link>删除</el-button>
            </template>
          </el-popconfirm>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { statusLabel, getStatusType } from '../utils/statusLabel.js'

const props = defineProps({
  assets: { type: Array, default: () => [] },
})

defineEmits(['view', 'delete'])

const searchText = ref('')
const statusFilter = ref('')

const statusOptions = {
  uploaded: { label: '已上传' },
  auto_annotated: { label: 'AI已标注' },
  require_manual: { label: '需人工' },
  pending_audit: { label: '待审核' },
  training_ready: { label: '已封存' },
  good_sample: { label: '良品' },
  rejected: { label: '已驳回' },
}

const filteredAssets = computed(() => {
  let list = props.assets
  if (searchText.value) {
    const q = searchText.value.toLowerCase()
    list = list.filter(a => a.batch_number?.toLowerCase().includes(q) || a.part_model?.toLowerCase().includes(q))
  }
  if (statusFilter.value) {
    list = list.filter(a => a.status === statusFilter.value)
  }
  return list
})
</script>

<style scoped>
.manage-panel { display: flex; flex-direction: column; gap: 12px; }
.manage-toolbar { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.stats { margin-left: auto; color: #888; font-size: 12px; }
</style>
