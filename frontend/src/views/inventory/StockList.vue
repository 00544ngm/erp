<template>
  <el-card>
    <template #header>
      <div style="display:flex;justify-content:space-between;align-items:center">
        <span>库存查询</span>
        <el-button @click="exportExcel">导出 Excel</el-button>
      </div>
    </template>
    <div style="margin-bottom:12px;display:flex;gap:8px;flex-wrap:wrap">
      <el-input v-model="searchKeyword" placeholder="搜索编码/品名/规格" clearable style="width:220px" @clear="fetchStock" @keyup.enter="fetchStock" />
      <el-select v-model="searchWarehouse" placeholder="仓库" clearable style="width:150px" @change="fetchStock">
        <el-option v-for="w in warehouses" :key="w.id" :label="w.name" :value="w.id" />
      </el-select>
      <el-button @click="searchKeyword=''; searchWarehouse=null; fetchStock()">重置</el-button>
    </div>
    <el-table :data="list" border stripe v-loading="loading" @row-click="showDetail">
      <el-table-column prop="item_code" label="物料编码" width="120" />
      <el-table-column prop="item_name" label="物料名称" min-width="130" />
      <el-table-column prop="item_spec" label="规格" min-width="150" />
      <el-table-column prop="item_category" label="类别" width="80" />
      <el-table-column prop="item_material" label="材质" width="100" />
      <el-table-column prop="warehouse_name" label="仓库" width="120" />
      <el-table-column prop="quantity" label="数量" width="100">
        <template #default="{ row }">{{ row.quantity }} {{ row.unit }}</template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="detailVisible" title="库存变动明细" width="800px">
      <template v-if="detailItem">
        <el-descriptions :column="3" border size="small" style="margin-bottom:16px">
          <el-descriptions-item label="物料">{{ detailItem.item_code }} - {{ detailItem.item_name }}</el-descriptions-item>
          <el-descriptions-item label="规格">{{ detailItem.item_spec || '-' }}</el-descriptions-item>
          <el-descriptions-item label="当前库存">{{ detailItem.quantity }} {{ detailItem.unit }}</el-descriptions-item>
        </el-descriptions>
      </template>
      <el-table :data="transactions" border stripe v-loading="loadingTx" max-height="400">
        <el-table-column prop="entry_no" label="单据号" width="150" />
        <el-table-column prop="entry_type" label="类型" width="80">
          <template #default="{ row }">
            <el-tag :type="row.entry_type === 'inbound' ? 'success' : 'danger'">
              {{ row.entry_type === 'inbound' ? '入库' : '出库' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="warehouse_name" label="仓库" width="100" />
        <el-table-column prop="quantity" label="数量" width="80">
          <template #default="{ row }">{{ row.quantity }} {{ row.unit }}</template>
        </el-table-column>
        <el-table-column prop="ref_order_type" label="来源" width="80">
          <template #default="{ row }">{{ row.ref_order_type === 'purchase' ? '采购' : '销售' }}</template>
        </el-table-column>
        <el-table-column prop="remark" label="备注" min-width="120" />
        <el-table-column prop="created_at" label="时间" width="170" />
      </el-table>
      <template #footer>
        <el-button @click="exportDetail">导出明细</el-button>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api'
import { exportToExcel } from '@/utils/exportToExcel'
import type { Warehouse, StockEntry } from '@/types'

const list = ref<any[]>([])
const loading = ref(false)
const searchKeyword = ref('')
const searchWarehouse = ref<any>(null)
const warehouses = ref<Warehouse[]>([])

const detailVisible = ref(false)
const detailItem = ref<any>(null)
const transactions = ref<StockEntry[]>([])
const loadingTx = ref(false)

async function fetchStock() {
  loading.value = true
  try {
    const params: any = {}
    if (searchKeyword.value) params.keyword = searchKeyword.value
    if (searchWarehouse.value) params.warehouse_id = searchWarehouse.value
    const res: any = await api.get('/inventory/stock', { params })
    list.value = res.data || []
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || '获取库存列表失败')
  } finally {
    loading.value = false
  }
}

function exportExcel() {
  exportToExcel(list.value, [
    { label: '物料编码', field: 'item_code' },
    { label: '物料名称', field: 'item_name' },
    { label: '规格', field: 'item_spec' },
    { label: '类别', field: 'item_category' },
    { label: '材质', field: 'item_material' },
    { label: '仓库', field: 'warehouse_name' },
    { label: '数量', field: 'quantity' },
    { label: '单位', field: 'unit' },
  ], `库存_${new Date().toISOString().slice(0, 10)}`)
}

function exportDetail() {
  if (!detailItem.value) return
  exportToExcel(transactions.value, [
    { label: '单据号', field: 'entry_no' },
    { label: '类型', field: 'entry_type', formatter: (v: string) => v === 'inbound' ? '入库' : '出库' },
    { label: '仓库', field: 'warehouse_name' },
    { label: '数量', field: 'quantity' },
    { label: '单位', field: 'unit' },
    { label: '来源', field: 'ref_order_type', formatter: (v: string) => v === 'purchase' ? '采购' : '销售' },
    { label: '备注', field: 'remark' },
    { label: '时间', field: 'created_at' },
  ], `库存变动_${detailItem.value.item_code}_${new Date().toISOString().slice(0, 10)}`)
}

async function showDetail(row: any) {
  detailItem.value = row
  detailVisible.value = true
  loadingTx.value = true
  try {
    const res: any = await api.get('/inventory/stock/transactions', {
      params: { item_id: row.item_id, page_size: 100 }
    })
    transactions.value = res.data || []
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || '获取变动明细失败')
  } finally {
    loadingTx.value = false
  }
}

onMounted(async () => {
  fetchStock()
  try {
    const wRes: any = await api.get('/inventory/warehouses')
    warehouses.value = wRes.data || []
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || '获取仓库列表失败')
  }
})
</script>
