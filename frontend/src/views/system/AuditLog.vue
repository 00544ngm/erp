<template>
  <el-card>
    <template #header>
      <div style="display: flex; justify-content: space-between; align-items: center">
        <span>操作审计日志</span>
      </div>
    </template>
    <div style="margin-bottom: 12px; display: flex; gap: 8px; flex-wrap: wrap">
      <el-select v-model="searchResource" placeholder="资源类型" clearable style="width: 140px" @change="applyFilter">
        <el-option label="采购单" value="purchase_order" />
        <el-option label="销售单" value="sales_order" />
        <el-option label="应收款" value="receivable" />
        <el-option label="应付款" value="payable" />
      </el-select>
      <el-select v-model="searchAction" placeholder="操作类型" clearable style="width: 120px" @change="applyFilter">
        <el-option label="创建" value="create" />
        <el-option label="编辑" value="update" />
        <el-option label="删除" value="delete" />
        <el-option label="确认" value="confirmed" />
        <el-option label="入库" value="received" />
        <el-option label="发货" value="delivered" />
        <el-option label="取消" value="cancelled" />
        <el-option label="收款" value="pay" />
      </el-select>
      <el-button @click="searchResource = ''; searchAction = ''; applyFilter()">重置</el-button>
    </div>
    <el-table v-loading="loading" :data="list" border stripe max-height="70vh">
      <el-table-column prop="id" label="#" width="60" />
      <el-table-column prop="created_at" label="时间" width="160" />
      <el-table-column prop="username" label="操作人" width="100" />
      <el-table-column prop="resource_type" label="资源类型" width="100">
        <template #default="{ row }">
          {{ typeMap[row.resource_type] || row.resource_type }}
        </template>
      </el-table-column>
      <el-table-column prop="action" label="操作" width="80">
        <template #default="{ row }">
          <el-tag :type="actionType(row.action)" size="small">{{ actionLabel(row.action) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="resource_id" label="资源 ID" width="80" />
      <el-table-column prop="detail" label="详情" min-width="200" show-overflow-tooltip />
      <el-table-column prop="ip_address" label="IP" width="130" />
    </el-table>
    <div class="pagination-wrap">
      <el-pagination
        v-model:current-page="page"
        :page-size="pageSize"
        :total="total"
        layout="prev, pager, next, total"
        @current-change="fetch"
      />
    </div>
  </el-card>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import api from '@/api'
import type { AuditLog } from '@/types'

const list = ref<AuditLog[]>([])
const loading = ref(false)
const page = ref(1)
const pageSize = ref(50)
const total = ref(0)
const searchResource = ref('')
const searchAction = ref('')

const typeMap: Record<string, string> = {
  purchase_order: '采购单',
  sales_order: '销售单',
  receivable: '应收款',
  payable: '应付款',
}

function actionLabel(action: string): string {
  const map: Record<string, string> = {
    create: '创建', update: '编辑', delete: '删除',
    confirmed: '确认', received: '入库', delivered: '发货',
    cancelled: '取消', pay: '收款/付款',
  }
  return map[action] || action
}

function actionType(action: string): string {
  if (['create'].includes(action)) return 'success'
  if (['update'].includes(action)) return 'warning'
  if (['delete', 'cancelled'].includes(action)) return 'danger'
  if (['confirmed', 'received', 'delivered'].includes(action)) return 'primary'
  return 'info'
}

function applyFilter() {
  page.value = 1
  fetch()
}

async function fetch() {
  loading.value = true
  try {
    const params: Record<string, string | number | undefined> = { page: page.value, page_size: pageSize.value }
    if (searchResource.value) params.resource_type = searchResource.value
    if (searchAction.value) params.action = searchAction.value
    const res = await api.get('/audit/logs', { params }) as { data: AuditLog[]; total: number }
    list.value = res.data || []
    total.value = res.total || 0
  } finally {
    loading.value = false
  }
}

onMounted(fetch)
</script>

<style scoped>
.pagination-wrap {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}
</style>
