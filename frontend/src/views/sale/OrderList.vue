<template>
  <div>
    <el-card>
      <template #header>
        <div class="page-header">
          <span>销售单</span>
          <div>
            <el-button v-if="!showForm" type="primary" @click="openForm">新增销售单</el-button>
            <el-button v-if="!showForm" @click="showImport = true">导入 Excel</el-button>
            <el-button v-if="!showForm" @click="exportExcel">导出 Excel</el-button>
            <template v-else>
              <el-button type="primary" :loading="saving" @click="saveOrder">{{ editId ? '保存修改' : '保存销售单' }}</el-button>
              <el-button @click="cancelForm">取消</el-button>
            </template>
          </div>
        </div>
      </template>

      <!-- 新增表单 -->
      <template v-if="showForm">
        <el-card shadow="never" style="margin-bottom:16px;background:#fafafa">
          <el-form :model="form" label-width="80px">
            <el-row :gutter="32">
              <el-col :span="8">
                <el-form-item label="客户" required>
                  <el-select v-model="form.customer_id" filterable style="width:100%">
                    <el-option v-for="c in customers" :key="c.id" :label="c.name" :value="c.id" />
                  </el-select>
                </el-form-item>
              </el-col>
              <el-col :span="8">
                <el-form-item label="日期">
                  <el-date-picker v-model="form.order_date" type="date" style="width:100%" />
                </el-form-item>
              </el-col>
              <el-col :span="24">
                <el-form-item label="备注">
                  <el-input v-model="form.remark" type="textarea" rows="2" />
                </el-form-item>
              </el-col>
            </el-row>
          </el-form>

          <el-divider content-position="left">物料信息</el-divider>
          <el-form :model="itemForm" label-position="top" style="padding:0 4px">
            <el-row :gutter="32" style="margin-bottom:18px">
              <el-col :span="5">
                <el-form-item label="类别">
                  <el-select v-model="itemForm.item_category" clearable filterable allow-create style="width:100%">
                    <el-option v-for="c in dictCategory" :key="c.label" :label="c.label" :value="c.label" />
                  </el-select>
                </el-form-item>
              </el-col>
              <el-col :span="7">
                <el-form-item label="品名">
                  <el-select v-model="itemForm.item_id" filterable style="width:100%" @change="onItemChange">
                    <el-option v-for="i in allItems" :key="i.id" :label="i.name" :value="i.id" />
                  </el-select>
                </el-form-item>
              </el-col>
              <el-col :span="5">
                <el-form-item label="规格">
                  <el-select v-model="itemForm.item_spec" clearable filterable allow-create style="width:100%">
                    <el-option v-for="c in dictSpec" :key="c.label" :label="c.label" :value="c.label" />
                  </el-select>
                </el-form-item>
              </el-col>
              <el-col :span="3">
                <el-form-item label="材质">
                  <el-select v-model="itemForm.item_material" clearable filterable allow-create style="width:100%">
                    <el-option v-for="c in dictMaterial" :key="c.label" :label="c.label" :value="c.label" />
                  </el-select>
                </el-form-item>
              </el-col>
              <el-col :span="4">
                <el-form-item label="产地">
                  <el-select v-model="itemForm.item_origin" clearable filterable allow-create style="width:100%">
                    <el-option v-for="c in dictOrigin" :key="c.label" :label="c.label" :value="c.label" />
                  </el-select>
                </el-form-item>
              </el-col>
            </el-row>

            <el-row :gutter="32" style="margin-bottom:18px">
              <el-col :span="5">
                <el-form-item label="标准">
                  <el-select v-model="itemForm.item_standard" clearable filterable allow-create style="width:100%">
                    <el-option v-for="c in dictStandard" :key="c.label" :label="c.label" :value="c.label" />
                  </el-select>
                </el-form-item>
              </el-col>
              <el-col :span="5">
                <el-form-item label="仓库">
                  <el-select v-model="itemForm.warehouse_id" clearable style="width:100%">
                    <el-option v-for="w in warehouses" :key="w.id" :label="w.name" :value="w.id" />
                  </el-select>
                </el-form-item>
              </el-col>
              <el-col :span="6">
                <el-form-item label="卡号/捆包号">
                  <el-select v-model="itemForm.package_no" filterable allow-create clearable style="width:100%">
                    <el-option v-for="p in packageNumbers" :key="p" :label="p" :value="p" />
                  </el-select>
                </el-form-item>
              </el-col>
              <el-col :span="4">
                <el-form-item label="理计单重 (kg)">
                  <el-input-number v-model="itemForm.item_theoretical_weight" :min="0" :precision="3" controls-position="right" style="width:100%" @change="onTheoreticalWeightChange" />
                </el-form-item>
              </el-col>
              <el-col :span="4">
                <el-form-item label="实际单重 (kg)">
                  <el-input-number v-model="itemForm.actual_weight" :min="0" :precision="3" controls-position="right" style="width:100%" @change="calcTotalWeight" />
                </el-form-item>
              </el-col>
            </el-row>

            <el-row :gutter="32" style="margin-bottom:18px">
              <el-col :span="4">
                <el-form-item label="数量">
                  <el-input-number v-model="itemForm.quantity" :min="0" :precision="2" controls-position="right" style="width:100%" @change="calcTotalWeight" />
                </el-form-item>
              </el-col>
              <el-col :span="4">
                <el-form-item label="数量单位">
                  <el-select v-model="itemForm.unit" clearable filterable allow-create style="width:100%">
                    <el-option v-for="u in units" :key="u.label" :label="u.label" :value="u.label" />
                  </el-select>
                </el-form-item>
              </el-col>
              <el-col :span="5">
                <el-form-item label="计价标准">
                  <el-select v-model="itemForm.pricing_standard" style="width:100%" @change="calcTotalWeight">
                    <el-option label="过磅" value="过磅" /><el-option label="理计" value="理计" />
                  </el-select>
                </el-form-item>
              </el-col>
              <el-col :span="5">
                <el-form-item label="总重量 (kg)">{{ (itemForm.total_weight || 0).toFixed(3) }}</el-form-item>
              </el-col>
              <el-col :span="6">
                <el-form-item label="含税单价 (元/kg)">
                  <el-input-number v-model="itemForm.taxed_unit_price" :min="0" :precision="2" controls-position="right" style="width:100%" @change="calcItem" />
                </el-form-item>
              </el-col>
            </el-row>

            <el-row :gutter="32" style="margin-bottom:18px">
              <el-col :span="4">
                <el-form-item label="含税金额">¥{{ (itemForm.taxed_amount || 0).toFixed(2) }}</el-form-item>
              </el-col>
              <el-col :span="4">
                <el-form-item label="不含税单价">¥{{ (itemForm.untaxed_unit_price || 0).toFixed(2) }}</el-form-item>
              </el-col>
              <el-col :span="4">
                <el-form-item label="不含税金额">¥{{ (itemForm.untaxed_amount || 0).toFixed(2) }}</el-form-item>
              </el-col>
              <el-col :span="4">
                <el-form-item label="税额">¥{{ (itemForm.tax_amount || 0).toFixed(2) }}</el-form-item>
              </el-col>
              <el-col :span="5">
                <el-form-item label="合同号">
                  <el-input v-model="itemForm.contract_no" />
                </el-form-item>
              </el-col>
            </el-row>

            <el-row :gutter="32">
              <el-col :span="12">
                <el-form-item label="备注">
                  <el-input v-model="itemForm.remark" />
                </el-form-item>
              </el-col>
            </el-row>
          </el-form>
          <div style="display:flex;gap:12px;margin-top:18px">
            <el-button type="primary" @click="addItem">＋ 新增明细行</el-button>
            <el-button @click="openPurchaseImport">从采购单导入</el-button>
            <el-button @click="resetItemForm">重置</el-button>
          </div>
        </el-card>

        <el-card shadow="never" style="margin-bottom:16px">
          <template #header>
            <span>已添加明细（{{ form.items.length }} 项）</span>
          </template>
          <el-table :data="form.items" border stripe max-height="400" style="width:100%">
            <el-table-column type="index" label="#" width="45" fixed />
            <el-table-column prop="item_name" label="品名" min-width="90" />
            <el-table-column prop="item_spec" label="规格" min-width="100" />
            <el-table-column prop="item_material" label="材质" width="70" />
            <el-table-column prop="package_no" label="卡号" width="90" />
            <el-table-column prop="warehouse_name" label="仓库" width="70" />
            <el-table-column prop="total_weight" label="总重(kg)" width="80" />
            <el-table-column prop="taxed_unit_price" label="含税单价" width="90" />
            <el-table-column prop="taxed_amount" label="含税金额" width="90" />
            <el-table-column label="操作" width="85" fixed="right">
              <template #default="{ $index }">
                <el-button type="primary" link @click="editItemRow($index)">编辑</el-button>
                <el-button type="danger" link @click="form.items.splice($index, 1)">×</el-button>
              </template>
            </el-table-column>
          </el-table>
          <div style="margin-top:8px;font-weight:600;text-align:right">
            合计：总重量 {{ form.items.reduce((s: number, r: any) => s + (r.total_weight || 0), 0).toFixed(3) }} kg &nbsp;
            含税总金额 ¥{{ form.items.reduce((s: number, r: any) => s + (r.taxed_amount || 0), 0).toFixed(2) }}
          </div>
        </el-card>

        <!-- 从采购单导入对话框 -->
        <el-dialog v-model="showPurchaseImport" title="选择已入库采购单" width="80%" top="8vh">
          <div style="margin-bottom:12px;display:flex;gap:8px">
            <el-input v-model="poKeyword" placeholder="搜索单据号/供应商" clearable style="width:200px" @keyup.enter="fetchPurchaseOrders" />
            <el-button @click="fetchPurchaseOrders">查询</el-button>
          </div>
          <el-table :data="purchaseOrders" border stripe v-loading="loadingPO" max-height="50vh">
            <el-table-column prop="order_no" label="单据号" width="160" />
            <el-table-column prop="supplier_name" label="供应商" min-width="140" />
            <el-table-column prop="order_date" label="日期" width="110" />
            <el-table-column prop="total_amount" label="含税总金额" width="130">
              <template #default="{ row }">¥{{ row.total_amount?.toFixed(2) }}</template>
            </el-table-column>
            <el-table-column prop="item_count" label="明细行数" width="90" align="center" />
            <el-table-column label="操作" width="80" fixed="right">
              <template #default="{ row }">
                <el-button type="primary" link @click="importFromPurchase(row)">选择</el-button>
              </template>
            </el-table-column>
          </el-table>
          <div class="pagination-wrap">
            <el-pagination
              v-model:current-page="poPage" :page-size="20" :total="poTotal"
              layout="prev, pager, next, total" @current-change="fetchPurchaseOrders"
            />
          </div>
        </el-dialog>
      </template>

      <!-- 搜索筛选 -->
      <div class="filter-bar" style="margin-bottom:12px;display:flex;gap:8px;flex-wrap:wrap">
        <el-input v-model="searchKeyword" placeholder="搜索单据号/客户" clearable style="width:200px" @clear="fetchOrders" @keyup.enter="fetchOrders" />
        <el-select v-model="searchStatus" placeholder="状态" clearable style="width:110px" @change="fetchOrders">
          <el-option label="草稿" value="draft" />
          <el-option label="已确认" value="confirmed" />
          <el-option label="已发货" value="delivered" />
          <el-option label="已取消" value="cancelled" />
        </el-select>
        <el-date-picker v-model="searchDateRange" type="daterange" range-separator="至" start-placeholder="开始日期" end-placeholder="结束日期" style="width:240px" @change="fetchOrders" />
        <el-button @click="searchKeyword=''; searchStatus=''; searchDateRange=null; fetchOrders()">重置</el-button>
      </div>
      <!-- 订单列表 -->
      <el-table :data="orders" border stripe v-loading="loading">
        <el-table-column prop="order_no" label="单据号" width="160" />
        <el-table-column prop="customer_name" label="客户" min-width="150" />
        <el-table-column prop="order_date" label="日期" width="120" />
        <el-table-column prop="total_amount" label="含税总金额" width="140">
          <template #default="{ row }">¥{{ row.total_amount?.toFixed(2) }}</template>
        </el-table-column>
        <el-table-column prop="item_count" label="明细行数" width="90" align="center" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'delivered' ? 'success' : row.status === 'confirmed' ? 'warning' : 'info'">
              {{ statusMap[row.status] || row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link @click="viewOrder(row)">查看</el-button>
            <el-popconfirm v-if="row.status === 'draft'" title="确定确认该销售单？" @confirm="updateStatus(row, 'confirmed')">
              <template #reference><el-button type="warning" link>确认</el-button></template>
            </el-popconfirm>
            <el-popconfirm v-if="row.status === 'confirmed'" title="确定发货？将自动生成应收款和出库记录" @confirm="updateStatus(row, 'delivered')">
              <template #reference><el-button type="success" link>发货</el-button></template>
            </el-popconfirm>
            <el-popconfirm v-if="row.status === 'confirmed'" title="确定取消该销售单？" @confirm="updateStatus(row, 'cancelled')">
              <template #reference><el-button type="danger" link>取消</el-button></template>
            </el-popconfirm>
            <el-popconfirm title="确定删除该销售单？" @confirm="deleteOrder(row)">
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
          @current-change="fetchOrders"
        />
      </div>
    </el-card>

    <!-- 详情弹窗 -->
    <el-dialog v-model="showDetail" title="销售单详情" width="95%" top="5vh">
      <template v-if="currentOrder">
        <el-descriptions :column="4" border>
          <el-descriptions-item label="单据号">{{ currentOrder.order_no }}</el-descriptions-item>
          <el-descriptions-item label="客户">{{ currentOrder.customer_name }}</el-descriptions-item>
          <el-descriptions-item label="日期">{{ currentOrder.order_date }}</el-descriptions-item>
          <el-descriptions-item label="预计交货">{{ currentOrder.delivery_date || '-' }}</el-descriptions-item>
          <el-descriptions-item label="状态">{{ statusMap[currentOrder.status] }}</el-descriptions-item>
          <el-descriptions-item label="含税总金额">¥{{ currentOrder.total_amount?.toFixed(2) }}</el-descriptions-item>
          <el-descriptions-item label="备注" :span="3">{{ currentOrder.remark || '-' }}</el-descriptions-item>
        </el-descriptions>
        <el-table :data="currentOrder.items" border stripe style="margin-top:16px" max-height="60vh">
          <el-table-column type="index" label="#" width="50" fixed />
          <el-table-column prop="item_category" label="类别" width="70" />
          <el-table-column prop="item_name" label="品名" min-width="100" fixed />
          <el-table-column prop="item_spec" label="规格" min-width="120" />
          <el-table-column prop="item_material" label="材质" width="80" />
          <el-table-column prop="item_origin" label="产地" width="70" />
          <el-table-column prop="warehouse_name" label="仓库" width="80" />
          <el-table-column prop="package_no" label="卡号/捆包号" width="120" />
          <el-table-column prop="item_theoretical_weight" label="理计单重(kg)" width="100" />
          <el-table-column prop="actual_weight" label="实际单重(kg)" width="110" />
          <el-table-column prop="quantity" label="数量" width="70" />
          <el-table-column prop="unit" label="数量单位" width="60" />
          <el-table-column prop="pricing_standard" label="计价标准" width="80" />
          <el-table-column prop="total_weight" label="总重量(kg)" width="100" />
          <el-table-column prop="taxed_unit_price" label="含税单价(元/kg)" width="100" />
          <el-table-column prop="taxed_amount" label="含税金额" width="100" />
          <el-table-column prop="untaxed_unit_price" label="不含税单价(元/kg)" width="110" />
          <el-table-column prop="untaxed_amount" label="不含税金额" width="100" />
          <el-table-column prop="tax_amount" label="税额" width="80" />
          <el-table-column prop="item_standard" label="标准" min-width="150" />
          <el-table-column prop="contract_no" label="合同号" width="110" />
          <el-table-column prop="remark" label="备注" min-width="100" />
        </el-table>
      </template>
      <template #footer>
        <el-button @click="exportDetail">导出明细</el-button>
        <el-button v-if="currentOrder?.status === 'draft'" type="warning" @click="editOrder(currentOrder)">编辑</el-button>
        <el-button @click="showDetail = false">关闭</el-button>
      </template>
    </el-dialog>

    <!-- 导入 Excel 对话框 -->
    <el-dialog v-model="showImport" title="导入 Excel" width="80%" top="5vh" :close-on-click-modal="false" @close="resetImport">
      <template v-if="!importPreview.length">
        <el-upload
          drag
          :auto-upload="false"
          :show-file-list="false"
          accept=".xlsx,.xls"
          :on-change="handleImportFile"
          style="margin-bottom:16px"
        >
          <el-icon :size="48" style="color:#409eff"><UploadFilled /></el-icon>
          <div style="font-size:14px;margin-top:8px">拖拽或点击选择 Excel 文件</div>
          <template #tip>
            <div style="font-size:12px;color:#999;margin-top:4px">支持 .xlsx / .xls 格式，23 列标准模板</div>
          </template>
        </el-upload>
        <div v-if="importLoading" style="text-align:center;padding:20px">
          <el-icon class="is-loading" :size="24"><Loading /></el-icon>
          <span style="margin-left:8px">正在解析文件...</span>
        </div>
      </template>

      <template v-else>
        <el-card shadow="never" style="margin-bottom:16px;background:#fafafa">
          <el-form :model="importForm" inline>
            <el-form-item label="客户" required>
              <el-select v-model="importForm.customer_id" filterable style="width:200px">
                <el-option v-for="c in customers" :key="c.id" :label="c.name" :value="c.id" />
              </el-select>
            </el-form-item>
            <el-form-item label="日期">
              <el-date-picker v-model="importForm.order_date" type="date" style="width:160px" />
            </el-form-item>
            <el-form-item label="共 {{ importPreview.length }} 行">
              <el-tag type="info">{{ importPreview.length }} 项明细</el-tag>
            </el-form-item>
          </el-form>
        </el-card>

        <el-table :data="importPreview" border stripe max-height="500" style="width:100%">
          <el-table-column type="index" label="#" width="45" fixed />
          <el-table-column label="匹配" width="55">
            <template #default="{ row }">
              <el-tooltip :content="row.item_matched ? '已匹配现有物料' : '未匹配，将自动创建'">
                <el-tag :type="row.item_matched ? 'success' : 'warning'" size="small" style="width:100%;text-align:center">
                  {{ row.item_matched ? '✓' : '新' }}
                </el-tag>
              </el-tooltip>
            </template>
          </el-table-column>
          <el-table-column prop="item_category" label="类别" width="70" />
          <el-table-column prop="item_name" label="品名" min-width="100" fixed />
          <el-table-column prop="item_spec" label="规格" min-width="120" />
          <el-table-column prop="item_material" label="材质" width="80" />
          <el-table-column prop="item_origin" label="产地" width="70" />
          <el-table-column prop="warehouse_name" label="仓库" width="80" />
          <el-table-column prop="package_no" label="卡号/捆包号" width="120" />
          <el-table-column prop="item_theoretical_weight" label="理计单重" width="80" />
          <el-table-column prop="actual_weight" label="实际单重" width="80" />
          <el-table-column prop="quantity" label="数量" width="70" />
          <el-table-column prop="unit" label="单位" width="60" />
          <el-table-column prop="pricing_standard" label="计价" width="70" />
          <el-table-column prop="total_weight" label="总重(kg)" width="90" />
          <el-table-column prop="taxed_unit_price" label="含税单价" width="90" />
          <el-table-column prop="taxed_amount" label="含税金额" width="90" />
          <el-table-column prop="untaxed_unit_price" label="不含税单价" width="90" />
          <el-table-column prop="untaxed_amount" label="不含税金额" width="90" />
          <el-table-column prop="tax_amount" label="税额" width="70" />
          <el-table-column prop="item_standard" label="标准" min-width="120" />
          <el-table-column prop="contract_no" label="合同号" width="110" />
          <el-table-column prop="remark" label="备注" min-width="100" />
        </el-table>
      </template>

      <template #footer>
        <el-button @click="showImport = false">取消</el-button>
        <el-button v-if="importPreview.length" type="primary" :loading="importSaving" @click="confirmImport">
          确认导入
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api'
import { exportToExcel } from '@/utils/exportToExcel'
import type { SalesOrder, SalesOrderItem, PurchaseOrder, Customer, Item, Warehouse, DictEntry } from '@/types'

const orders = ref<SalesOrder[]>([])
const loading = ref(false)
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const statusMap: Record<string, string> = { draft: '草稿', confirmed: '已确认', delivered: '已发货', cancelled: '已取消' }
const searchKeyword = ref('')
const searchStatus = ref('')
const searchDateRange = ref<any>(null)

const showForm = ref(false)
const saving = ref(false)
const editId = ref<number | null>(null)
const customers = ref<Customer[]>([])
const allItems = ref<Item[]>([])
const warehouses = ref<Warehouse[]>([])
const packageNumbers = ref<string[]>([])
const units = ref<DictEntry[]>([])
const dictCategory = ref<DictEntry[]>([])
const dictMaterial = ref<DictEntry[]>([])
const dictOrigin = ref<DictEntry[]>([])
const dictStandard = ref<DictEntry[]>([])
const dictSpec = ref<DictEntry[]>([])
const form = ref<{ customer_id: number | null; order_date: string; delivery_date?: string | null; items: SalesOrderItem[]; remark: string }>({ customer_id: null, order_date: new Date().toISOString().slice(0, 10), items: [], remark: '' })
const showPurchaseImport = ref(false)
const purchaseOrders = ref<PurchaseOrder[]>([])
const loadingPO = ref(false)
const poPage = ref(1)
const poTotal = ref(0)
const poKeyword = ref('')

const itemForm = ref<Record<string, any>>({
  item_id: null, warehouse_id: null, package_no: '', actual_weight: null,
  quantity: 1, unit: '件', pricing_standard: '过磅',
  total_weight: 0, taxed_unit_price: 0,
  taxed_amount: 0, untaxed_unit_price: 0, untaxed_amount: 0, tax_amount: 0,
  contract_no: '', remark: '',
  item_category: '', item_spec: '', item_material: '', item_origin: '', item_standard: '',
  item_theoretical_weight: null,
})

function getItemInfo(itemId: number) {
  return allItems.value.find(i => i.id === itemId)
}

function onTheoreticalWeightChange() {
  if (itemForm.value.pricing_standard === '理计') {
    calcTotalWeight()
  }
}

function calcTotalWeight() {
  const row = itemForm.value
  if (row.pricing_standard === '理计') {
    const tw = row.item_theoretical_weight
    row.total_weight = tw ? Math.round((tw * (row.quantity || 0)) * 1000) / 1000 : 0
  } else {
    row.total_weight = Math.round(((row.actual_weight || 0) * (row.quantity || 0)) * 1000) / 1000
  }
  calcItem()
}

function calcItem() {
  const row = itemForm.value
  const price = row.taxed_unit_price || 0
  const weight = row.total_weight || 0
  row.taxed_amount = Math.round(price * weight * 100) / 100
  row.untaxed_unit_price = Math.round((price / 1.13) * 100) / 100
  row.untaxed_amount = Math.round((row.untaxed_unit_price * weight) * 100) / 100
  row.tax_amount = Math.round((row.untaxed_amount * 0.13) * 100) / 100
}

function onItemChange() {
  const info = getItemInfo(itemForm.value.item_id)
  if (info) {
    itemForm.value.item_category = info.category || ''
    itemForm.value.item_spec = info.spec || ''
    itemForm.value.item_material = info.material || ''
    itemForm.value.item_origin = info.origin || ''
    itemForm.value.item_standard = info.standard || ''
    itemForm.value.item_theoretical_weight = info.theoretical_weight ?? null
  }
  if (itemForm.value.pricing_standard === '理计') {
    calcTotalWeight()
  }
}

function resetItemForm() {
  itemForm.value = {
    item_id: null, warehouse_id: null, package_no: '', actual_weight: null,
    quantity: 1, unit: '件', pricing_standard: '过磅',
    total_weight: 0, taxed_unit_price: 0,
    taxed_amount: 0, untaxed_unit_price: 0, untaxed_amount: 0, tax_amount: 0,
    contract_no: '', remark: '',
    item_category: '', item_spec: '', item_material: '', item_origin: '', item_standard: '',
    item_theoretical_weight: null,
  }
}

function addItem() {
  const row = { ...itemForm.value }
  const info = getItemInfo(row.item_id)
  row.item_name = info?.name || ''
  if (!row.item_spec) row.item_spec = info?.spec || ''
  form.value.items.push(row)
  resetItemForm()
}

function editItemRow(index: number) {
  const row = form.value.items[index]
  const fields = [
    'item_id', 'warehouse_id', 'package_no', 'actual_weight', 'quantity', 'unit',
    'pricing_standard', 'total_weight', 'taxed_unit_price', 'taxed_amount',
    'untaxed_unit_price', 'untaxed_amount', 'tax_amount',
    'contract_no', 'remark', 'item_name', 'item_category', 'item_spec',
    'item_material', 'item_origin', 'item_standard', 'item_theoretical_weight',
  ]
  for (const f of fields) {
    itemForm.value[f] = row[f] ?? null
  }
  form.value.items.splice(index, 1)
}

function openPurchaseImport() {
  showPurchaseImport.value = true
  poPage.value = 1
  poKeyword.value = ''
  fetchPurchaseOrders()
}

async function fetchPurchaseOrders() {
  loadingPO.value = true
  try {
    const params: any = { status: 'received', page: poPage.value, page_size: 20 }
    if (poKeyword.value) params.keyword = poKeyword.value
    const res: any = await api.get('/purchase/orders', { params })
    purchaseOrders.value = res.data.map((o: any) => ({ ...o, item_count: o.items?.length || 0 }))
    poTotal.value = res.total || 0
  } finally {
    loadingPO.value = false
  }
}

function importFromPurchase(po: any) {
  if (!po.items?.length) {
    ElMessage.warning('该采购单没有明细')
    return
  }
  for (const i of po.items) {
    form.value.items.push({
      item_id: i.item_id,
      warehouse_id: i.warehouse_id,
      package_no: i.package_no || '',
      actual_weight: i.actual_weight,
      quantity: i.quantity,
      unit: i.unit || '件',
      pricing_standard: i.pricing_standard || '过磅',
      total_weight: i.total_weight || 0,
      taxed_unit_price: i.taxed_unit_price || 0,
      taxed_amount: i.taxed_amount || 0,
      untaxed_unit_price: i.untaxed_unit_price || 0,
      untaxed_amount: i.untaxed_amount || 0,
      tax_amount: i.tax_amount || 0,
      non_tax_amount: null,
      contract_no: i.contract_no || '',
      remark: i.remark || '',
      item_name: i.item_name || '',
      item_spec: i.item_spec || '',
      item_category: i.item_category || '',
      item_material: i.item_material || '',
      item_origin: i.item_origin || '',
      item_standard: i.item_standard || '',
      item_theoretical_weight: i.item_theoretical_weight,
    })
  }
  showPurchaseImport.value = false
  ElMessage.success(`已导入 ${po.items.length} 条明细`)
}

async function fetchOrders() {
  loading.value = true
  try {
    const params: any = { page: page.value, page_size: pageSize.value }
    if (searchKeyword.value) params.keyword = searchKeyword.value
    if (searchStatus.value) params.status = searchStatus.value
    if (searchDateRange.value) {
      params.date_from = searchDateRange.value[0].toISOString().slice(0, 10)
      params.date_to = searchDateRange.value[1].toISOString().slice(0, 10)
    }
    const res: any = await api.get('/sale/orders', { params })
    orders.value = res.data.map((o: any) => ({ ...o, item_count: o.items?.length || 0 }))
    total.value = res.total
  } finally {
    loading.value = false
  }
}

function exportExcel() {
  exportToExcel(orders.value, [
    { label: '单据号', field: 'order_no' },
    { label: '客户', field: 'customer_name' },
    { label: '日期', field: 'order_date' },
    { label: '含税总金额', field: 'total_amount', formatter: (v: number) => `¥${(v || 0).toFixed(2)}` },
    { label: '明细行数', field: 'item_count' },
    { label: '状态', field: 'status', formatter: (v: string) => statusMap[v] || v },
  ], `销售单_${new Date().toISOString().slice(0, 10)}`)
}

function exportDetail() {
  if (!currentOrder.value) return
  exportToExcel(currentOrder.value.items || [], [
    { label: '类别', field: 'item_category' },
    { label: '品名', field: 'item_name' },
    { label: '规格', field: 'item_spec' },
    { label: '材质', field: 'item_material' },
    { label: '产地', field: 'item_origin' },
    { label: '仓库', field: 'warehouse_name' },
    { label: '卡号/捆包号', field: 'package_no' },
    { label: '理计单重(kg)', field: 'item_theoretical_weight' },
    { label: '实际单重(kg)', field: 'actual_weight' },
    { label: '数量', field: 'quantity' },
    { label: '数量单位', field: 'unit' },
    { label: '计价标准', field: 'pricing_standard' },
    { label: '总重量(kg)', field: 'total_weight' },
    { label: '含税单价(元/kg)', field: 'taxed_unit_price' },
    { label: '含税金额', field: 'taxed_amount' },
    { label: '不含税单价(元/kg)', field: 'untaxed_unit_price' },
    { label: '不含税金额', field: 'untaxed_amount' },
    { label: '税额', field: 'tax_amount' },
    { label: '标准', field: 'item_standard' },
    { label: '合同号', field: 'contract_no' },
    { label: '备注', field: 'remark' },
  ], `销售单明细_${currentOrder.value.order_no}`)
}

function viewOrder(row: any) {
  currentOrder.value = row
  showDetail.value = true
}

function editOrder(row: any) {
  showDetail.value = false
  showForm.value = true
  editId.value = row.id
  form.value = {
    customer_id: row.customer_id,
    order_date: row.order_date,
    items: row.items.map((i: any) => ({
      item_id: i.item_id,
      warehouse_id: i.warehouse_id,
      package_no: i.package_no,
      actual_weight: i.actual_weight,
      quantity: i.quantity,
      unit: i.unit,
      pricing_standard: i.pricing_standard,
      total_weight: i.total_weight,
      taxed_unit_price: i.taxed_unit_price,
      taxed_amount: i.taxed_amount,
      untaxed_unit_price: i.untaxed_unit_price,
      untaxed_amount: i.untaxed_amount,
      tax_amount: i.tax_amount,
      contract_no: i.contract_no,
      remark: i.remark,
      item_name: i.item_name,
      item_spec: i.item_spec,
      item_category: i.item_category,
      item_material: i.item_material,
      item_origin: i.item_origin,
      item_standard: i.item_standard,
      item_theoretical_weight: i.item_theoretical_weight,
    })),
  }
}

async function updateStatus(row: any, status: string) {
  await api.put(`/sale/orders/${row.id}/status`, { status })
  fetchOrders()
}

async function deleteOrder(row: any) {
  await api.delete(`/sale/orders/${row.id}`)
  fetchOrders()
}

async function saveOrder() {
  saving.value = true
  try {
    const fmt = (d: any) => d instanceof Date ? d.toISOString().slice(0, 10) : d
    const payload = {
      customer_id: form.value.customer_id,
      order_date: fmt(form.value.order_date),
      delivery_date: form.value.delivery_date ? fmt(form.value.delivery_date) : null,
      remark: form.value.remark || '',
      items: form.value.items,
    }
    if (editId.value) {
      await api.put(`/sale/orders/${editId.value}`, payload)
    } else {
      await api.post('/sale/orders', payload)
    }
    showForm.value = false
    editId.value = null
    form.value = { customer_id: null, order_date: new Date().toISOString().slice(0, 10), items: [], remark: '' }
    fetchOrders()
  } catch (e: any) {
    const detail = e?.response?.data?.detail
    const msg = Array.isArray(detail) ? detail.map((d: any) => d.msg).join('; ') : (detail || e?.message || '保存失败')
    ElMessage.error(msg)
  } finally {
    saving.value = false
  }
}

function openForm() {
  editId.value = null
  showForm.value = true
}

function cancelForm() {
  showForm.value = false
  editId.value = null
  form.value = { customer_id: null, order_date: new Date().toISOString().slice(0, 10), items: [], remark: '' }
  resetItemForm()
}

const showDetail = ref(false)
const currentOrder = ref<SalesOrder | null>(null)

// ─── 导入 Excel ──────────────────────────────────────────
const showImport = ref(false)
const importLoading = ref(false)
const importSaving = ref(false)
const importPreview = ref<any[]>([])
const importForm = ref<{ customer_id: number | null; order_date: string }>({ customer_id: null, order_date: new Date().toISOString().slice(0, 10) })

async function handleImportFile(uploadFile: any) {
  importLoading.value = true
  try {
    const formData = new FormData()
    formData.append('file', uploadFile.raw)
    const res: any = await api.post('/sale/orders/import-preview', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    importPreview.value = res.data || []
  } catch (err: any) {
    importPreview.value = []
  } finally {
    importLoading.value = false
  }
}

async function confirmImport() {
  if (!importForm.value.customer_id) {
    ElMessage.warning('请选择客户')
    return
  }
  const unmatched = importPreview.value.filter((r: any) => !r.item_matched)
  if (unmatched.length > 0) {
    ElMessage.warning(`${unmatched.length} 项物料未匹配，将自动创建新物料`)
  }
  importSaving.value = true
  try {
    const payload = {
      customer_id: importForm.value.customer_id,
      order_date: importForm.value.order_date,
      items: importPreview.value.map((row: any) => ({
        item_id: row.item_id,
        warehouse_id: row.warehouse_id,
        package_no: row.package_no,
        actual_weight: row.actual_weight,
        quantity: row.quantity || 1,
        unit: row.unit || '件',
        pricing_standard: row.pricing_standard,
        total_weight: row.total_weight,
        taxed_unit_price: row.taxed_unit_price,
        taxed_amount: row.taxed_amount,
        untaxed_unit_price: row.untaxed_unit_price,
        untaxed_amount: row.untaxed_amount,
        tax_amount: row.tax_amount,
        non_tax_amount: row.non_tax_amount,
        contract_no: row.contract_no,
        remark: row.remark,
        item_name: row.item_name,
        item_spec: row.item_spec,
        item_category: row.item_category,
        item_material: row.item_material,
        item_origin: row.item_origin,
        item_standard: row.item_standard,
        item_theoretical_weight: row.item_theoretical_weight,
      })),
    }
    await api.post('/sale/orders', payload)
    ElMessage.success('导入成功')
    showImport.value = false
    resetImport()
    fetchOrders()
  } finally {
    importSaving.value = false
  }
}

function resetImport() {
  importPreview.value = []
  importLoading.value = false
  importSaving.value = false
  importForm.value = { customer_id: null, order_date: new Date().toISOString().slice(0, 10) }
}

onMounted(async () => {
  fetchOrders()
  const [cRes, iRes, wRes, pRes, uRes, catRes, matRes, oriRes, stdRes, specRes] = await Promise.all([
    api.get('/common/customers'),
    api.get('/inventory/items', { params: { page_size: 200 } }),
    api.get('/inventory/warehouses'),
    api.get('/common/package-numbers'),
    api.get('/common/dict/unit'),
    api.get('/common/dict/category'),
    api.get('/common/dict/material'),
    api.get('/common/dict/origin'),
    api.get('/common/dict/standard'),
    api.get('/common/dict/spec'),
  ])
  customers.value = cRes.data || []
  allItems.value = iRes.data || []
  warehouses.value = wRes.data || []
  packageNumbers.value = pRes.data || []
  units.value = uRes.data || []
  dictCategory.value = catRes.data || []
  dictMaterial.value = matRes.data || []
  dictOrigin.value = oriRes.data || []
  dictStandard.value = stdRes.data || []
  dictSpec.value = specRes.data || []
})
</script>

<style scoped>
.page-header { display: flex; justify-content: space-between; align-items: center; }
.pagination-wrap { margin-top: 16px; display: flex; justify-content: flex-end; }
</style>
