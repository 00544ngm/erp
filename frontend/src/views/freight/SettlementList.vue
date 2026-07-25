<template>
  <div>
    <el-card>
      <template #header>
        <div class="page-header">
          <span>费用结算</span>
          <div>
            <el-button type="primary" @click="openCreate">新增结算</el-button>
            <el-button @click="exportExcel">导出 Excel</el-button>
          </div>
        </div>
      </template>

      <!-- 搜索筛选 -->
      <div class="filter-bar" style="margin-bottom: 12px; display: flex; gap: 8px; flex-wrap: wrap">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索单据号"
          clearable
          style="width: 200px"
          @clear="fetchList"
          @keyup.enter="fetchList"
        />
        <el-button @click="searchKeyword = ''; fetchList()">重置</el-button>
      </div>

      <!-- 列表 -->
      <el-table v-loading="loading" :data="list" border stripe>
        <el-table-column prop="order_no" label="单据号" width="160" />
        <el-table-column prop="customer_name" label="客户" min-width="120" />
        <el-table-column label="运费" width="240">
          <template #default="{ row }">
            <span class="cost-cell">
              <span class="cost-label">税前</span> ¥{{ (row.freight_cost || 0).toFixed(2) }}
              <span class="cost-label">税额</span> ¥{{ (row.freight_tax || 0).toFixed(2) }}
              <span class="cost-label">含税</span> ¥{{ (row.freight_total || 0).toFixed(2) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="其他费用" width="240">
          <template #default="{ row }">
            <span class="cost-cell">
              <span class="cost-label">税前</span> ¥{{ (row.other_cost || 0).toFixed(2) }}
              <span class="cost-label">税额</span> ¥{{ (row.other_tax || 0).toFixed(2) }}
              <span class="cost-label">含税</span> ¥{{ (row.other_total || 0).toFixed(2) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="remark" label="备注" min-width="120" />
        <el-table-column label="操作" width="140" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link @click="openEdit(row)">编辑</el-button>
            <el-popconfirm title="确定删除该结算记录？" @confirm="deleteRow(row)">
              <template #reference><el-button type="danger" link>删除</el-button></template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
      <div class="pagination-wrap">
        <el-pagination
          v-model:current-page="page"
          :page-size="pageSize"
          :total="total"
          layout="prev, pager, next, total"
          @current-change="fetchList"
        />
      </div>
    </el-card>

    <!-- 新增/编辑对话框 -->
    <el-dialog v-model="showDialog" :title="editId ? '编辑费用结算' : '新增费用结算'" width="600px" top="15vh">
      <el-form :model="form" label-width="120px">
        <el-form-item label="销售订单" required>
          <el-select v-model="form.sales_order_id" filterable style="width: 100%" :disabled="!!editId" placeholder="请选择已发货的销售订单">
            <el-option v-for="o in availableOrders" :key="o.id" :label="`${o.order_no} - ${o.customer_name || ''}`" :value="o.id" />
          </el-select>
          <div v-if="!availableOrders.length && !editId" style="color: #e6a23c; font-size: 12px; margin-top: 4px">
            暂无可用订单，请先完成销售订单的发货操作
          </div>
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="运费（税前）">
              <el-input-number v-model="form.freight_cost" :min="0" :precision="2" controls-position="right" style="width: 100%" @change="calcTax" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="运费税额">
              <span style="font-size: 16px; font-weight: 600">¥{{ display.freight_tax }}</span>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="运费（含税）">
              <span style="font-size: 16px; font-weight: 600">¥{{ display.freight_total }}</span>
            </el-form-item>
          </el-col>
        </el-row>
        <el-divider />
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="其他费用（税前）">
              <el-input-number v-model="form.other_cost" :min="0" :precision="2" controls-position="right" style="width: 100%" @change="calcTax" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="其他费用税额">
              <span style="font-size: 16px; font-weight: 600">¥{{ display.other_tax }}</span>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="其他费用（含税）">
              <span style="font-size: 16px; font-weight: 600">¥{{ display.other_total }}</span>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注">
          <el-input v-model="form.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api, { getErrMsg } from '@/api'
import { exportToExcel } from '@/utils/exportToExcel'
import type { FreightSettlement } from '@/types'

const TAX_RATE = 0.09

const list = ref<FreightSettlement[]>([])
const loading = ref(false)
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const searchKeyword = ref('')

const showDialog = ref(false)
const saving = ref(false)
const editId = ref<number | null>(null)
const availableOrders = ref<{ id: number; order_no: string; customer_name: string; order_date: string }[]>([])

const form = reactive({
  sales_order_id: null as number | null,
  freight_cost: 0,
  other_cost: 0,
  remark: '',
})

const display = reactive({
  freight_tax: '0.00',
  freight_total: '0.00',
  other_tax: '0.00',
  other_total: '0.00',
})

function calcTax() {
  const fc = form.freight_cost || 0
  const oc = form.other_cost || 0
  display.freight_tax = (fc * TAX_RATE).toFixed(2)
  display.freight_total = (fc * (1 + TAX_RATE)).toFixed(2)
  display.other_tax = (oc * TAX_RATE).toFixed(2)
  display.other_total = (oc * (1 + TAX_RATE)).toFixed(2)
}

function resetForm() {
  form.sales_order_id = null
  form.freight_cost = 0
  form.other_cost = 0
  form.remark = ''
  calcTax()
}

async function fetchAvailableOrders() {
  try {
    const res = await api.get('/freight/available-orders') as { data: typeof availableOrders.value }
    availableOrders.value = res.data || []
  } catch {
    availableOrders.value = []
  }
}

async function openCreate() {
  editId.value = null
  resetForm()
  await fetchAvailableOrders()
  showDialog.value = true
}

function openEdit(row: FreightSettlement) {
  editId.value = row.id
  form.sales_order_id = row.sales_order_id
  form.freight_cost = row.freight_cost
  form.other_cost = row.other_cost
  form.remark = row.remark || ''
  calcTax()
  showDialog.value = true
}

async function save() {
  if (!form.sales_order_id) {
    ElMessage.warning('请选择销售订单')
    return
  }
  saving.value = true
  try {
    const payload = {
      sales_order_id: form.sales_order_id,
      freight_cost: form.freight_cost || 0,
      other_cost: form.other_cost || 0,
      remark: form.remark || '',
    }
    if (editId.value) {
      await api.put(`/freight/settlements/${editId.value}`, payload)
    } else {
      await api.post('/freight/settlements', payload)
    }
    showDialog.value = false
    fetchList()
  } catch (e: unknown) {
    ElMessage.error(getErrMsg(e, '保存失败'))
  } finally {
    saving.value = false
  }
}

async function deleteRow(row: FreightSettlement) {
  try {
    await api.delete(`/freight/settlements/${row.id}`)
    ElMessage.success('已删除')
    fetchList()
  } catch (e: unknown) {
    ElMessage.error(getErrMsg(e, '删除失败'))
  }
}

async function fetchList() {
  loading.value = true
  try {
    const params: Record<string, string | number | undefined> = { page: page.value, page_size: pageSize.value }
    if (searchKeyword.value) params.keyword = searchKeyword.value
    const res = await api.get('/freight/settlements', { params }) as { data: FreightSettlement[]; total: number }
    list.value = res.data || []
    total.value = res.total || 0
  } catch (e: unknown) {
    ElMessage.error(getErrMsg(e, '获取列表失败'))
  } finally {
    loading.value = false
  }
}

function exportExcel() {
  if (!list.value.length) return
  const rows = list.value.map((r) => ({
    '单据号': r.order_no || '',
    '客户': r.customer_name || '',
    '运费(税前)': `¥${(r.freight_cost || 0).toFixed(2)}`,
    '运费税额': `¥${(r.freight_tax || 0).toFixed(2)}`,
    '运费(含税)': `¥${(r.freight_total || 0).toFixed(2)}`,
    '其他费用(税前)': `¥${(r.other_cost || 0).toFixed(2)}`,
    '其他费用税额': `¥${(r.other_tax || 0).toFixed(2)}`,
    '其他费用(含税)': `¥${(r.other_total || 0).toFixed(2)}`,
    '备注': r.remark || '',
  }))
  exportToExcel(
    rows,
    [
      { label: '单据号', field: '单据号' },
      { label: '客户', field: '客户' },
      { label: '运费(税前)', field: '运费(税前)' },
      { label: '运费税额', field: '运费税额' },
      { label: '运费(含税)', field: '运费(含税)' },
      { label: '其他费用(税前)', field: '其他费用(税前)' },
      { label: '其他费用税额', field: '其他费用税额' },
      { label: '其他费用(含税)', field: '其他费用(含税)' },
      { label: '备注', field: '备注' },
    ],
    `费用结算_${new Date().toISOString().slice(0, 10)}`,
  )
}

onMounted(() => {
  fetchList()
})
</script>

<style scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.pagination-wrap {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}
.cost-cell {
  font-size: 13px;
  white-space: nowrap;
}
.cost-label {
  color: #999;
  font-size: 12px;
}
</style>
