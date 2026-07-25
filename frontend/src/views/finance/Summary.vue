<template>
  <div>
    <el-card style="margin-bottom: 20px">
      <template #header>
        <div class="page-header">
          <span style="font-weight: 600; font-size: 16px">财务总览</span>
          <el-button @click="exportExcel">导出 Excel</el-button>
        </div>
      </template>
      <el-row :gutter="20">
        <el-col :span="6">
          <el-card>
            <div class="stat-card">
              <div class="stat-label">应收总额</div>
              <div class="stat-value" style="color: #e6a23c">¥{{ summary.total_receivable?.toFixed(2) ?? '0.00' }}</div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card>
            <div class="stat-card">
              <div class="stat-label">已收金额</div>
              <div class="stat-value" style="color: #67c23a">¥{{ summary.total_paid?.toFixed(2) ?? '0.00' }}</div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card>
            <div class="stat-card">
              <div class="stat-label">未收余额</div>
              <div class="stat-value" style="color: #f56c6c">
                ¥{{ summary.balance_receivable?.toFixed(2) ?? '0.00' }}
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card>
            <div class="stat-card">
              <div class="stat-label">逾期应收</div>
              <div class="stat-value" style="color: #f56c6c">
                ¥{{ summary.overdue_receivable?.toFixed(2) ?? '0.00' }}
              </div>
              <div class="stat-sub">未清 {{ summary.unpaid_receivable_count || 0 }} 笔</div>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <el-row :gutter="20" style="margin-bottom: 20px">
        <el-col :span="6">
          <el-card>
            <div class="stat-card">
              <div class="stat-label">应付总额</div>
              <div class="stat-value" style="color: #e6a23c">¥{{ summary.total_payable?.toFixed(2) ?? '0.00' }}</div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card>
            <div class="stat-card">
              <div class="stat-label">已付金额</div>
              <div class="stat-value" style="color: #67c23a">¥{{ summary.total_paid_payable?.toFixed(2) ?? '0.00' }}</div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card>
            <div class="stat-card">
              <div class="stat-label">未付余额</div>
              <div class="stat-value" style="color: #f56c6c">¥{{ summary.balance_payable?.toFixed(2) ?? '0.00' }}</div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card>
            <div class="stat-card">
              <div class="stat-label">逾期应付</div>
              <div class="stat-value" style="color: #f56c6c">¥{{ summary.overdue_payable?.toFixed(2) ?? '0.00' }}</div>
              <div class="stat-sub">未清 {{ summary.unpaid_payable_count || 0 }} 笔</div>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <div style="margin-bottom: 20px">
        <div style="font-size: 13px; color: #999; margin-bottom: 8px; padding-left: 4px">费用明细（税率 9%）</div>
        <el-row :gutter="20" style="margin-bottom: 12px">
          <el-col :span="8">
            <el-card>
              <div class="stat-card">
                <div class="stat-label">运费（税前）</div>
                <div class="stat-value" style="color: #909399">¥{{ summary.total_freight_cost?.toFixed(2) ?? '0.00' }}</div>
              </div>
            </el-card>
          </el-col>
          <el-col :span="8">
            <el-card>
              <div class="stat-card">
                <div class="stat-label">运费税额</div>
                <div class="stat-value" style="color: #909399">¥{{ (summary.freight_tax || 0).toFixed(2) }}</div>
              </div>
            </el-card>
          </el-col>
          <el-col :span="8">
            <el-card>
              <div class="stat-card">
                <div class="stat-label">运费（含税）</div>
                <div class="stat-value" style="color: #909399">¥{{ (summary.freight_total || 0).toFixed(2) }}</div>
              </div>
            </el-card>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="8">
            <el-card>
              <div class="stat-card">
                <div class="stat-label">其他费用（税前）</div>
                <div class="stat-value" style="color: #909399">¥{{ summary.total_other_cost?.toFixed(2) ?? '0.00' }}</div>
              </div>
            </el-card>
          </el-col>
          <el-col :span="8">
            <el-card>
              <div class="stat-card">
                <div class="stat-label">其他费用税额</div>
                <div class="stat-value" style="color: #909399">¥{{ (summary.other_tax || 0).toFixed(2) }}</div>
              </div>
            </el-card>
          </el-col>
          <el-col :span="8">
            <el-card>
              <div class="stat-card">
                <div class="stat-label">其他费用（含税）</div>
                <div class="stat-value" style="color: #909399">¥{{ (summary.other_total || 0).toFixed(2) }}</div>
              </div>
            </el-card>
          </el-col>
        </el-row>
      </div>

      <el-row :gutter="20">
        <el-col :span="6">
          <el-card>
            <div class="stat-card">
              <div class="stat-label">当前利润（应收-应付-费用）</div>
              <div class="stat-value" style="color: #409eff">¥{{ summary.profit?.toFixed(2) ?? '0.00' }}</div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card>
            <div class="stat-card">
              <div class="stat-label">实际利润（实收-实付）</div>
              <div class="stat-value" style="color: #409eff">
                ¥{{ ((summary.total_paid || 0) - (summary.total_paid_payable || 0)).toFixed(2) }}
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card>
            <div class="stat-card">
              <div class="stat-label">净利润（税后）</div>
              <div class="stat-formula">(实收-实付) × 0.87 - 运费(含税) - 其他费用(含税)</div>
              <div class="stat-value" style="color: #409eff">
                ¥{{ netProfitAfterTax.toFixed(2) }}
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card>
            <div class="stat-card">
              <div class="stat-label">净现金流</div>
              <div class="stat-value" style="color: #409eff">
                ¥{{ ((summary.balance_receivable || 0) - (summary.balance_payable || 0)).toFixed(2) }}
              </div>
              <div class="stat-sub">正=净应收, 负=净应付</div>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api, { getErrMsg } from '@/api'
import { exportToExcel } from '@/utils/exportToExcel'
import type { AccountSummary } from '@/types'

const AFTER_TAX_RATIO = 0.87

const summary = ref<AccountSummary>({
  total_receivable: 0,
  total_paid: 0,
  balance_receivable: 0,
  total_payable: 0,
  total_paid_payable: 0,
  balance_payable: 0,
  profit: 0,
})

const netProfitAfterTax = computed(() => {
  const s = summary.value
  const actualProfit = (s.total_paid || 0) - (s.total_paid_payable || 0)
  return actualProfit * AFTER_TAX_RATIO - (s.freight_total || 0) - (s.other_total || 0)
})

function exportExcel() {
  const s = summary.value
  if (!s || (!s.total_receivable && !s.total_payable)) return
  const rows = [
    { 指标: '应收总额', 金额: `¥${(s.total_receivable || 0).toFixed(2)}` },
    { 指标: '已收金额', 金额: `¥${(s.total_paid || 0).toFixed(2)}` },
    { 指标: '未收余额', 金额: `¥${(s.balance_receivable || 0).toFixed(2)}` },
    { 指标: '逾期应收', 金额: `¥${(s.overdue_receivable || 0).toFixed(2)}` },
    { 指标: '未清应收笔数', 金额: String(s.unpaid_receivable_count || 0) },
    { 指标: '应付总额', 金额: `¥${(s.total_payable || 0).toFixed(2)}` },
    { 指标: '已付金额', 金额: `¥${(s.total_paid_payable || 0).toFixed(2)}` },
    { 指标: '未付余额', 金额: `¥${(s.balance_payable || 0).toFixed(2)}` },
    { 指标: '逾期应付', 金额: `¥${(s.overdue_payable || 0).toFixed(2)}` },
    { 指标: '未清应付笔数', 金额: String(s.unpaid_payable_count || 0) },
    { 指标: '运费（税前）', 金额: `¥${(s.total_freight_cost || 0).toFixed(2)}` },
    { 指标: '运费税额(9%)', 金额: `¥${(s.freight_tax || 0).toFixed(2)}` },
    { 指标: '运费（含税）', 金额: `¥${(s.freight_total || 0).toFixed(2)}` },
    { 指标: '其他费用（税前）', 金额: `¥${(s.total_other_cost || 0).toFixed(2)}` },
    { 指标: '其他费用税额(9%)', 金额: `¥${(s.other_tax || 0).toFixed(2)}` },
    { 指标: '其他费用（含税）', 金额: `¥${(s.other_total || 0).toFixed(2)}` },
    { 指标: '当前利润', 金额: `¥${(s.profit || 0).toFixed(2)}` },
    { 指标: '实际利润', 金额: `¥${((s.total_paid || 0) - (s.total_paid_payable || 0)).toFixed(2)}` },
    { 指标: '净利润(税后)', 金额: `¥${netProfitAfterTax.value.toFixed(2)}` },
    { 指标: '净现金流', 金额: `¥${((s.balance_receivable || 0) - (s.balance_payable || 0)).toFixed(2)}` },
  ]
  exportToExcel(
    rows,
    [
      { label: '指标', field: '指标' },
      { label: '金额', field: '金额' },
    ],
    `财务总览_${new Date().toISOString().slice(0, 10)}`,
  )
}

onMounted(async () => {
  try {
    const res = await api.get('/finance/summary') as AccountSummary
    summary.value = res
  } catch (e: unknown) {
    ElMessage.error(getErrMsg(e, '获取财务汇总失败'))
  }
})
</script>

<style scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.stat-card {
  text-align: center;
  padding: 10px 0;
}
.stat-label {
  font-size: 14px;
  color: #999;
  margin-bottom: 8px;
}
.stat-value {
  font-size: 26px;
  font-weight: bold;
}
.stat-sub {
  font-size: 12px;
  color: #999;
  margin-top: 4px;
}
.stat-formula {
  font-size: 11px;
  color: #aaa;
  margin-bottom: 4px;
  font-style: italic;
}
</style>
