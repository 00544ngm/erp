<template>
  <el-card>
    <template #header>
      <div style="display: flex; justify-content: space-between; align-items: center">
        <span>应收款</span>
        <el-button @click="exportExcel">导出 Excel</el-button>
      </div>
    </template>
    <div style="margin-bottom: 12px; display: flex; gap: 8px; flex-wrap: wrap">
      <el-input
        v-model="searchKeyword"
        placeholder="搜索客户/单据号"
        clearable
        style="width: 200px"
        @clear="applyFilter"
        @keyup.enter="applyFilter"
      />
      <el-select v-model="searchStatus" placeholder="状态" clearable style="width: 120px" @change="applyFilter">
        <el-option label="未收款" value="unpaid" />
        <el-option label="部分收款" value="partial" />
        <el-option label="已收清" value="paid" />
      </el-select>
      <el-date-picker
        v-model="searchDateRange"
        type="daterange"
        range-separator="至"
        start-placeholder="到期日起"
        end-placeholder="到期日止"
        style="width: 240px"
        @change="applyFilter"
      />
      <el-button
        @click="searchKeyword = ''; searchStatus = ''; searchDateRange = null; applyFilter()"
        >重置</el-button
      >
    </div>
    <el-table v-loading="loading" :data="list" border stripe show-summary :summary-method="summaryMethod" @row-click="showDetail">
      <el-table-column prop="voucher_no" label="单据号" width="150" />
      <el-table-column prop="customer_name" label="客户" min-width="120" />
      <el-table-column prop="order_no" label="关联订单" width="150" />
      <el-table-column prop="total_amount" label="应收金额" width="120">
        <template #default="{ row }">¥{{ row.total_amount?.toFixed(2) }}</template>
      </el-table-column>
      <el-table-column prop="paid_amount" label="已收金额" width="120">
        <template #default="{ row }">¥{{ row.paid_amount?.toFixed(2) }}</template>
      </el-table-column>
      <el-table-column prop="balance" label="余额" width="120">
        <template #default="{ row }">¥{{ row.balance?.toFixed(2) }}</template>
      </el-table-column>
      <el-table-column prop="due_date" label="到期日" width="110" />
      <el-table-column prop="status" label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.status === 'paid' ? 'success' : row.status === 'partial' ? 'warning' : 'info'">
            {{ row.status === 'paid' ? '已收清' : row.status === 'partial' ? '部分收款' : '未收款' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="100" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" link :disabled="row.status === 'paid' || !row.balance" @click.stop="openPay(row)">收款</el-button>
        </template>
      </el-table-column>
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

    <!-- 付款弹窗 -->
    <el-dialog v-model="payDialog" title="收款" width="400px">
      <div v-if="payRow">
        <el-descriptions :column="2" border size="small">
          <el-descriptions-item label="客户">{{ payRow.customer_name }}</el-descriptions-item>
          <el-descriptions-item label="应收金额">¥{{ payRow.total_amount?.toFixed(2) }}</el-descriptions-item>
          <el-descriptions-item label="已收金额">¥{{ payRow.paid_amount?.toFixed(2) }}</el-descriptions-item>
          <el-descriptions-item label="剩余余额">¥{{ payRow.balance?.toFixed(2) }}</el-descriptions-item>
        </el-descriptions>
        <el-form :model="payForm" style="margin-top: 16px">
          <el-form-item label="收款金额" required>
            <el-input-number
              v-model="payForm.amount"
              :min="0.01"
              :max="payRow.balance"
              :precision="2"
              style="width: 100%"
            />
          </el-form-item>
        </el-form>
      </div>
      <template #footer>
        <el-button @click="payDialog = false">取消</el-button>
        <el-button type="primary" :loading="paying" @click="submitPay">确认收款</el-button>
      </template>
    </el-dialog>

    <!-- 详情弹窗 -->
    <el-dialog v-model="detailVisible" title="应收款详情" width="95%" top="5vh">
      <template v-if="detailOrder">
        <el-descriptions :column="4" border>
          <el-descriptions-item label="单据号">{{ detailRow?.voucher_no }}</el-descriptions-item>
          <el-descriptions-item label="客户">{{ detailRow?.customer_name }}</el-descriptions-item>
          <el-descriptions-item label="到期日">{{ detailRow?.due_date }}</el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag
              :type="detailRow?.status === 'paid' ? 'success' : detailRow?.status === 'partial' ? 'warning' : 'info'"
            >
              {{ detailRow?.status === 'paid' ? '已收清' : detailRow?.status === 'partial' ? '部分收款' : '未收款' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="应收金额">¥{{ detailRow?.total_amount?.toFixed(2) }}</el-descriptions-item>
          <el-descriptions-item label="已收金额">¥{{ detailRow?.paid_amount?.toFixed(2) }}</el-descriptions-item>
          <el-descriptions-item label="余额">¥{{ detailRow?.balance?.toFixed(2) }}</el-descriptions-item>
        </el-descriptions>
        <h4 style="margin: 16px 0 8px">关联销售单 #{{ detailOrder.order_no }}</h4>
        <el-table :data="detailOrder.items" border stripe max-height="50vh">
          <el-table-column type="index" label="#" width="50" />
          <el-table-column prop="item_category" label="类别" width="70" />
          <el-table-column prop="item_name" label="品名" min-width="100" />
          <el-table-column prop="item_spec" label="规格" min-width="120" />
          <el-table-column prop="item_material" label="材质" width="80" />
          <el-table-column prop="warehouse_name" label="仓库" width="80" />
          <el-table-column prop="quantity" label="数量" width="70" />
          <el-table-column prop="unit" label="单位" width="60" />
          <el-table-column prop="total_weight" label="总重(kg)" width="90" />
          <el-table-column prop="taxed_unit_price" label="含税单价" width="90" />
          <el-table-column prop="taxed_amount" label="含税金额" width="90" />
        </el-table>
      </template>
      <template #footer>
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
import type { Receivable, SalesOrder, DateRange } from '@/types'

const list = ref<Receivable[]>([])
const loading = ref(false)
const sumTotalAmount = ref(0)
const sumPaidAmount = ref(0)
const sumBalance = ref(0)
const payDialog = ref(false)
const paying = ref(false)
const payRow = ref<Receivable | null>(null)
const payForm = ref({ amount: 0 })

const searchKeyword = ref('')
const searchStatus = ref('')
const searchDateRange = ref<DateRange>(null)

const detailVisible = ref(false)
const detailRow = ref<Receivable | null>(null)
const detailOrder = ref<SalesOrder | null>(null)

const page = ref(1)
const pageSize = ref(20)
const total = ref(0)

function summaryMethod({ columns }: { columns: { property: string }[] }) {
  const sums: (string | number)[] = []
  columns.forEach((col) => {
    if (!col.property) {
      sums.push('合计')
    } else if (col.property === 'total_amount') {
      sums.push(`¥${sumTotalAmount.value.toFixed(2)}`)
    } else if (col.property === 'paid_amount') {
      sums.push(`¥${sumPaidAmount.value.toFixed(2)}`)
    } else if (col.property === 'balance') {
      sums.push(`¥${sumBalance.value.toFixed(2)}`)
    } else {
      sums.push('')
    }
  })
  return sums
}

function applyFilter() {
  page.value = 1
  fetch()
}

async function fetch() {
  loading.value = true
  try {
    const params: Record<string, string | number | undefined> = { page: page.value, page_size: pageSize.value }
    if (searchKeyword.value) params.keyword = searchKeyword.value
    if (searchStatus.value) params.status = searchStatus.value
    if (searchDateRange.value) {
      params.date_from = searchDateRange.value[0].toISOString().slice(0, 10)
      params.date_to = searchDateRange.value[1].toISOString().slice(0, 10)
    }
    const res = await api.get('/finance/receivable', { params }) as { data: Receivable[]; total: number; sum_total_amount?: number; sum_paid_amount?: number; sum_balance?: number }
    list.value = res.data || []
    total.value = res.total || 0
    sumTotalAmount.value = res.sum_total_amount ?? 0
    sumPaidAmount.value = res.sum_paid_amount ?? 0
    sumBalance.value = res.sum_balance ?? 0
  } catch (e: unknown) {
    ElMessage.error(getErrMsg(e, '获取应收款列表失败'))
  } finally {
    loading.value = false
  }
}

function exportExcel() {
  exportToExcel(
    list.value,
    [
      { label: '单据号', field: 'voucher_no' },
      { label: '客户', field: 'customer_name' },
      { label: '关联订单', field: 'order_no' },
      { label: '应收金额', field: 'total_amount', formatter: (v: number) => `¥${(v || 0).toFixed(2)}` },
      { label: '已收金额', field: 'paid_amount', formatter: (v: number) => `¥${(v || 0).toFixed(2)}` },
      { label: '余额', field: 'balance', formatter: (v: number) => `¥${(v || 0).toFixed(2)}` },
      { label: '到期日', field: 'due_date' },
      {
        label: '状态',
        field: 'status',
        formatter: (v: string) => (v === 'paid' ? '已收清' : v === 'partial' ? '部分收款' : '未收款'),
      },
    ],
    `应收款_${new Date().toISOString().slice(0, 10)}`,
  )
}

async function showDetail(row: Receivable) {
  detailRow.value = row
  detailVisible.value = true
  detailOrder.value = null
  if (row.order_id) {
    try {
      const res = await api.get(`/sale/orders/${row.order_id}`) as SalesOrder
      detailOrder.value = res
    } catch {
      /* ignore */
    }
  }
}

function openPay(row: Receivable) {
  payRow.value = row
  payForm.value = { amount: row.balance }
  payDialog.value = true
}

async function submitPay() {
  paying.value = true
  try {
    await api.post(`/finance/receivable/${payRow.value!.id}/pay`, payForm.value)
    payDialog.value = false
    fetch()
  } catch (e: unknown) {
    ElMessage.error(getErrMsg(e, '收款失败'))
  } finally {
    paying.value = false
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
