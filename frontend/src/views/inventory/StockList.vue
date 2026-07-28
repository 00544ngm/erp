<template>
  <el-card>
    <template #header>
      <div style="display: flex; justify-content: space-between; align-items: center">
        <span>库存查询</span>
        <el-button @click="exportExcel">导出 Excel</el-button>
      </div>
    </template>
    <div style="margin-bottom: 12px; display: flex; gap: 8px; flex-wrap: wrap">
      <el-input
        v-model="searchKeyword"
        placeholder="搜索编码/品名/规格"
        clearable
        style="width: 220px"
        @clear="fetchStock"
        @keyup.enter="fetchStock"
      />
      <el-select v-model="searchWarehouse" placeholder="仓库" clearable style="width: 150px" @change="fetchStock">
        <el-option v-for="w in warehouses" :key="w.id" :label="w.name" :value="w.id" />
      </el-select>
      <el-button
        @click="searchKeyword = ''; searchWarehouse = null; fetchStock()"
        >重置</el-button
      >
    </div>
    <el-table v-loading="loading" :data="list" border stripe @row-click="showDetail">
      <el-table-column prop="item_code" label="物料编码" width="120" />
      <el-table-column prop="item_name" label="物料名称" min-width="130" />
      <el-table-column prop="item_spec" label="规格" min-width="150" />
      <el-table-column prop="item_category" label="类别" width="80" />
      <el-table-column prop="item_material" label="材质" width="100" />
      <el-table-column prop="warehouse_name" label="仓库" width="120" />
      <el-table-column prop="quantity" label="库存重量(kg)" width="120">
        <template #default="{ row }">
          <span :style="row.stock_warning ? 'color: #e6a23c; font-weight: bold' : ''">{{ row.quantity }} kg</span>
          <el-tag v-if="row.stock_warning" type="warning" size="small" style="margin-left: 4px">预警</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="最低库存" width="90">
        <template #default="{ row }">{{ row.min_stock ?? '-' }}</template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="detailVisible" title="库存变动明细" width="800px">
      <template v-if="detailItem">
        <el-descriptions :column="3" border size="small" style="margin-bottom: 16px">
          <el-descriptions-item label="物料"
            >{{ detailItem.item_code }} - {{ detailItem.item_name }}</el-descriptions-item
          >
          <el-descriptions-item label="规格">{{ detailItem.item_spec || '-' }}</el-descriptions-item>
          <el-descriptions-item label="当前库存(kg)">{{ detailItem.quantity }} kg</el-descriptions-item>
        </el-descriptions>
      </template>
      <el-table v-loading="loadingTx" :data="transactions" border stripe max-height="400">
        <el-table-column prop="entry_no" label="单据号" width="150" />
        <el-table-column prop="entry_type" label="类型" width="80">
          <template #default="{ row }">
            <el-tag :type="row.entry_type === 'inbound' ? 'success' : 'danger'">
              {{ row.entry_type === 'inbound' ? '入库' : '出库' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="warehouse_name" label="仓库" width="100" />
        <el-table-column prop="quantity" label="重量(kg)" width="100">
          <template #default="{ row }">{{ row.quantity }} kg</template>
        </el-table-column>
        <el-table-column prop="ref_order_type" label="来源" width="90">
          <template #default="{ row }">{{ refTypeMap[row.ref_order_type] || row.ref_order_type }}</template>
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
import api, { getErrMsg } from '@/api'
import { exportToExcel } from '@/utils/exportToExcel'
import type { Warehouse, StockEntry, StockItem } from '@/types'

const list = ref<StockItem[]>([])
const loading = ref(false)
const searchKeyword = ref('')
const searchWarehouse = ref<number | null>(null)
const warehouses = ref<Warehouse[]>([])

const detailVisible = ref(false)
const detailItem = ref<StockItem | null>(null)
const transactions = ref<StockEntry[]>([])
const loadingTx = ref(false)
const refTypeMap: Record<string, string> = {
  purchase: '采购',
  sale: '销售',
  purchase_reverse: '采购冲销',
  sale_reverse: '销售冲销',
}

async function fetchStock() {
  loading.value = true
  try {
    const params: Record<string, string | number | undefined> = {}
    if (searchKeyword.value) params.keyword = searchKeyword.value
    if (searchWarehouse.value) params.warehouse_id = searchWarehouse.value
    const res = await api.get('/inventory/stock', { params }) as { data: StockItem[] }
    list.value = res.data || []
  } catch (e: unknown) {
    ElMessage.error(getErrMsg(e, '获取库存列表失败'))
  } finally {
    loading.value = false
  }
}

function exportExcel() {
  exportToExcel(
    list.value,
    [
      { label: '物料编码', field: 'item_code' },
      { label: '物料名称', field: 'item_name' },
      { label: '规格', field: 'item_spec' },
      { label: '类别', field: 'item_category' },
      { label: '材质', field: 'item_material' },
      { label: '仓库', field: 'warehouse_name' },
      { label: '库存重量(kg)', field: 'quantity' },
    ],
    `库存_${new Date().toISOString().slice(0, 10)}`,
  )
}

function exportDetail() {
  if (!detailItem.value) return
  exportToExcel(
    transactions.value,
    [
      { label: '单据号', field: 'entry_no' },
      { label: '类型', field: 'entry_type', formatter: (v: string) => (v === 'inbound' ? '入库' : '出库') },
      { label: '仓库', field: 'warehouse_name' },
      { label: '重量(kg)', field: 'quantity' },
      { label: '来源', field: 'ref_order_type', formatter: (v: string) => refTypeMap[v] || v },
      { label: '备注', field: 'remark' },
      { label: '时间', field: 'created_at' },
    ],
    `库存变动_${detailItem.value.item_code}_${new Date().toISOString().slice(0, 10)}`,
  )
}

async function showDetail(row: StockItem) {
  detailItem.value = row
  detailVisible.value = true
  loadingTx.value = true
  try {
    const res = await api.get('/inventory/stock/transactions', {
      params: { item_id: row.item_id, warehouse_id: row.warehouse_id, page_size: 100 },
    })
    transactions.value = res.data || []
  } catch (e: unknown) {
    ElMessage.error(getErrMsg(e, '获取变动明细失败'))
  } finally {
    loadingTx.value = false
  }
}

onMounted(async () => {
  fetchStock()
  try {
    const wRes = await api.get('/inventory/warehouses') as { data: Warehouse[] }
    warehouses.value = wRes.data || []
  } catch (e: unknown) {
    ElMessage.error(getErrMsg(e, '获取仓库列表失败'))
  }
})
</script>
