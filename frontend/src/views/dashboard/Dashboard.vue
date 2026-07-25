<template>
  <div>
    <!-- 欢迎区域 -->
    <el-card
      shadow="never"
      style="margin-bottom: 16px; background: linear-gradient(135deg, #409eff, #337ecc); color: #fff; border: none"
    >
      <div style="display: flex; justify-content: space-between; align-items: center">
        <div>
          <h2 style="margin: 0 0 4px; font-size: 22px">
            欢迎回来，{{ store.userInfo?.display_name || store.userInfo?.username || '用户' }}
          </h2>
          <p style="margin: 0; opacity: 0.85; font-size: 14px">{{ now }}</p>
        </div>
        <el-button
          round
          dark
          style="border-color: rgba(255, 255, 255, 0.4); color: #fff; background: rgba(255, 255, 255, 0.1)"
          @click="$router.push('/finance/summary')"
          >查看财务总览</el-button
        >
      </div>
    </el-card>

    <!-- 财务摘要 -->
    <el-row :gutter="16" style="margin-bottom: 16px">
      <el-col :span="6">
        <el-card shadow="hover" style="border-left: 4px solid #e6a23c">
          <div class="stat-card">
            <div class="stat-label">应收总额</div>
            <div class="stat-value" style="color: #e6a23c">¥{{ (summary.total_receivable || 0).toFixed(2) }}</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" style="border-left: 4px solid #67c23a">
          <div class="stat-card">
            <div class="stat-label">已收金额</div>
            <div class="stat-value" style="color: #67c23a">¥{{ (summary.total_paid || 0).toFixed(2) }}</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" style="border-left: 4px solid #e6a23c">
          <div class="stat-card">
            <div class="stat-label">应付总额</div>
            <div class="stat-value" style="color: #e6a23c">¥{{ (summary.total_payable || 0).toFixed(2) }}</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" style="border-left: 4px solid #409eff">
          <div class="stat-card">
            <div class="stat-label">当前利润</div>
            <div class="stat-value" style="color: #409eff">¥{{ (summary.profit || 0).toFixed(2) }}</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 快捷入口 & 最近订单 -->
    <el-row :gutter="16">
      <el-col :span="6">
        <el-card shadow="hover">
          <template #header><span style="font-weight: 600">快捷入口</span></template>
          <div class="quick-grid">
            <div class="quick-item" @click="$router.push('/purchase/orders')">
              <el-icon :size="28" color="#e6a23c"><ShoppingCart /></el-icon>
              <span>采购管理</span>
            </div>
            <div class="quick-item" @click="$router.push('/sale/orders')">
              <el-icon :size="28" color="#67c23a"><TrendCharts /></el-icon>
              <span>销售管理</span>
            </div>
            <div class="quick-item" @click="$router.push('/inventory/stock')">
              <el-icon :size="28" color="#409eff"><Box /></el-icon>
              <span>库存查询</span>
            </div>
            <div class="quick-item" @click="$router.push('/finance/receivable')">
              <el-icon :size="28" color="#f56c6c"><Money /></el-icon>
              <span>应收款</span>
            </div>
            <div class="quick-item" @click="$router.push('/finance/payable')">
              <el-icon :size="28" color="#e6a23c"><Money /></el-icon>
              <span>应付款</span>
            </div>
            <div class="quick-item" @click="$router.push('/system/customers')">
              <el-icon :size="28" color="#409eff"><User /></el-icon>
              <span>客户管理</span>
            </div>
            <div class="quick-item" @click="$router.push('/system/suppliers')">
              <el-icon :size="28" color="#67c23a"><User /></el-icon>
              <span>供应商管理</span>
            </div>
            <div class="quick-item" @click="$router.push('/inventory/items')">
              <el-icon :size="28" color="#909399"><Box /></el-icon>
              <span>物料管理</span>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="9">
        <el-card shadow="hover">
          <template #header>
            <div style="display: flex; justify-content: space-between; align-items: center">
              <span style="font-weight: 600">最近采购单</span>
              <el-button link @click="$router.push('/purchase/orders')">查看更多</el-button>
            </div>
          </template>
          <el-table v-loading="loadingPO" :data="recentPurchase" stripe size="small">
            <template #empty><el-empty description="暂无" :image-size="60" /></template>
            <el-table-column prop="order_no" label="单据号" width="140" />
            <el-table-column prop="supplier_name" label="供应商" min-width="80" />
            <el-table-column prop="total_amount" label="金额" width="90">
              <template #default="{ row }">¥{{ (row.total_amount || 0).toFixed(2) }}</template>
            </el-table-column>
            <el-table-column prop="status" label="状态" width="70">
              <template #default="{ row }">
                <el-tag
                  :type="row.status === 'received' ? 'success' : row.status === 'confirmed' ? 'warning' : 'info'"
                  size="small"
                >
                  {{ purchaseStatusMap[row.status] || row.status }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>

      <el-col :span="9">
        <el-card shadow="hover">
          <template #header>
            <div style="display: flex; justify-content: space-between; align-items: center">
              <span style="font-weight: 600">最近销售单</span>
              <el-button link @click="$router.push('/sale/orders')">查看更多</el-button>
            </div>
          </template>
          <el-table v-loading="loadingSO" :data="recentSales" stripe size="small">
            <template #empty><el-empty description="暂无" :image-size="60" /></template>
            <el-table-column prop="order_no" label="单据号" width="140" />
            <el-table-column prop="customer_name" label="客户" min-width="80" />
            <el-table-column prop="total_amount" label="金额" width="90">
              <template #default="{ row }">¥{{ (row.total_amount || 0).toFixed(2) }}</template>
            </el-table-column>
            <el-table-column prop="status" label="状态" width="70">
              <template #default="{ row }">
                <el-tag
                  :type="row.status === 'delivered' ? 'success' : row.status === 'confirmed' ? 'warning' : 'info'"
                  size="small"
                >
                  {{ salesStatusMap[row.status] || row.status }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ShoppingCart, TrendCharts, Box, Money, User } from '@element-plus/icons-vue'
import { useAppStore } from '@/stores/app'
import api from '@/api'
import type { AccountSummary, PurchaseOrder, SalesOrder } from '@/types'

const purchaseStatusMap: Record<string, string> = {
  draft: '草稿', confirmed: '已确认', received: '已入库', cancelled: '已取消',
}
const salesStatusMap: Record<string, string> = {
  draft: '草稿', confirmed: '已确认', delivered: '已发货', cancelled: '已取消',
}

const store = useAppStore()
const now = ref(new Date().toLocaleString('zh-CN', { year: 'numeric', month: 'long', day: 'numeric', weekday: 'long' }))

const summary = ref<AccountSummary>({
  total_receivable: 0,
  total_paid: 0,
  balance_receivable: 0,
  total_payable: 0,
  total_paid_payable: 0,
  balance_payable: 0,
  profit: 0,
  unpaid_receivable_count: 0,
  unpaid_payable_count: 0,
  overdue_receivable: 0,
  overdue_payable: 0,
})

const recentPurchase = ref<PurchaseOrder[]>([])
const recentSales = ref<SalesOrder[]>([])
const loadingPO = ref(false)
const loadingSO = ref(false)

onMounted(async () => {
  loadingPO.value = true
  loadingSO.value = true
  await Promise.all([
    api.get('/finance/summary').then(r => { summary.value = r as unknown as AccountSummary }).catch(() => {}),
    api.get('/purchase/orders', { params: { page: 1, page_size: 5 } }).then(r => {
      recentPurchase.value = (r.data || []).map((o: PurchaseOrder) => ({ ...o, item_count: o.items?.length || 0 }))
    }).catch(() => {}),
    api.get('/sale/orders', { params: { page: 1, page_size: 5 } }).then(r => {
      recentSales.value = (r.data || []).map((o: SalesOrder) => ({ ...o, item_count: o.items?.length || 0 }))
    }).catch(() => {}),
  ])
  loadingPO.value = false
  loadingSO.value = false
})
</script>

<style scoped>
.stat-card {
  padding: 4px 0;
}
.stat-label {
  font-size: 13px;
  color: #999;
  margin-bottom: 6px;
}
.stat-value {
  font-size: 22px;
  font-weight: bold;
}
.quick-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}
.quick-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 14px 8px;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.2s;
}
.quick-item:hover {
  background: #f0f5ff;
}
.quick-item span {
  font-size: 12px;
  color: #666;
}
</style>
