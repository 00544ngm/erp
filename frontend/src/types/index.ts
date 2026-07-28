// ─── 基础响应 ──────────────────────────────────────────────
export interface ApiResponse<T> {
  data: T
  total?: number
  msg?: string
}

// ─── 供应商/客户 ──────────────────────────────────────────
export interface Supplier {
  id: number
  code: string
  name: string
  contact_person?: string
  contact_phone?: string
  address?: string
  tax_id?: string
  is_active?: boolean
}

export interface Customer {
  id: number
  code: string
  name: string
  contact_person?: string
  contact_phone?: string
  address?: string
  tax_id?: string
  credit_limit?: number
  is_active?: boolean
}

// ─── 物料/仓库/库存 ────────────────────────────────────────
export interface Item {
  id: number
  code: string
  name: string
  category?: string
  spec?: string
  material?: string
  origin?: string
  standard?: string
  theoretical_weight?: number
  unit: string
  min_stock?: number
  is_active?: boolean
  remark?: string
}

export interface Warehouse {
  id: number
  code: string
  name: string
  address?: string
  is_active?: boolean
}

export interface StockEntry {
  id: number
  entry_no: string
  entry_type: 'inbound' | 'outbound' | 'inventory'
  warehouse_id: number
  item_id: number
  quantity: number
  unit: string
  ref_order_type?: string
  ref_order_id?: number
  remark?: string
  warehouse_name?: string
  item_name?: string
  created_at?: string
}

export interface StockItem {
  item_id: number
  item_code: string
  item_name: string
  item_spec?: string
  item_category?: string
  item_material?: string
  warehouse_id: number
  warehouse_name: string
  quantity: number
  unit: string
  min_stock?: number
  stock_warning?: boolean
}

// ─── 采购单 ────────────────────────────────────────────────
export interface PurchaseOrderItem {
  id?: number
  order_id?: number
  item_id: number
  warehouse_id?: number
  package_no?: string
  actual_weight?: number
  quantity: number
  unit: string
  pricing_standard?: string
  total_weight?: number
  taxed_unit_price?: number
  taxed_amount?: number
  untaxed_unit_price?: number
  untaxed_amount?: number
  tax_amount?: number
  contract_no?: string
  remark?: string
  item_name?: string
  item_spec?: string
  item_category?: string
  item_material?: string
  item_origin?: string
  item_standard?: string
  item_theoretical_weight?: number
  processing_fee?: number
  warehouse_name?: string
}

export interface PurchaseOrder {
  id: number
  order_no: string
  supplier_id: number
  supplier_name?: string
  order_date: string
  expected_date?: string
  status: 'draft' | 'confirmed' | 'received' | 'cancelled'
  total_amount?: number
  remark?: string
  created_by?: number
  items?: PurchaseOrderItem[]
  item_count?: number
  created_at?: string
}

// ─── 销售单 ────────────────────────────────────────────────
export interface SalesOrderItem {
  id?: number
  order_id?: number
  item_id: number
  warehouse_id?: number
  package_no?: string
  actual_weight?: number
  quantity: number
  unit: string
  pricing_standard?: string
  total_weight?: number
  taxed_unit_price?: number
  taxed_amount?: number
  untaxed_unit_price?: number
  untaxed_amount?: number
  tax_amount?: number
  contract_no?: string
  remark?: string
  item_name?: string
  item_spec?: string
  item_category?: string
  item_material?: string
  item_origin?: string
  item_standard?: string
  item_theoretical_weight?: number
  warehouse_name?: string
}

export interface SalesOrder {
  id: number
  order_no: string
  customer_id: number
  customer_name?: string
  customer_address?: string
  customer_phone?: string
  order_date: string
  delivery_date?: string
  purchase_order_id?: number
  processing_fee?: number
  status: 'draft' | 'confirmed' | 'delivered' | 'cancelled'
  total_amount?: number
  remark?: string
  created_by?: number
  items?: SalesOrderItem[]
  item_count?: number
  created_at?: string
}

// ─── 财务 ──────────────────────────────────────────────────
export interface Payable {
  id: number
  voucher_no: string
  supplier_id: number
  supplier_name?: string
  order_id?: number
  order_no?: string
  total_amount: number
  paid_amount: number
  balance: number
  due_date?: string
  status: 'unpaid' | 'partial' | 'paid'
  remark?: string
}

export interface Receivable {
  id: number
  voucher_no: string
  customer_id: number
  customer_name?: string
  order_id?: number
  order_no?: string
  total_amount: number
  paid_amount: number
  balance: number
  due_date?: string
  status: 'unpaid' | 'partial' | 'paid'
  remark?: string
}

export interface AccountSummary {
  total_receivable: number
  total_paid: number
  balance_receivable: number
  total_payable: number
  total_paid_payable: number
  balance_payable: number
  profit: number
  total_freight_cost?: number
  total_other_cost?: number
  freight_tax?: number
  freight_total?: number
  other_tax?: number
  other_total?: number
  unpaid_receivable_count?: number
  unpaid_payable_count?: number
  overdue_receivable?: number
  overdue_payable?: number
}

// ─── 系统 ──────────────────────────────────────────────────
export interface Permission {
  id: number
  name: string
  code: string
  description?: string
}

export interface Role {
  id: number
  name: string
  code: string
  description?: string
  is_active?: boolean
  permissions?: Permission[]
}

export interface User {
  id: number
  username: string
  display_name?: string
  is_active?: boolean
  roles?: Role[]
  created_at?: string
}

export interface DictEntry {
  id: number
  dict_type: string
  label: string
  sort_order?: number
  is_active?: boolean
}

// ─── 通用 ──────────────────────────────────────────────────
export type DateRange = [Date, Date] | null

export interface ImportPreviewRow {
  item_name?: string
  item_spec?: string
  item_category?: string
  item_material?: string
  item_origin?: string
  item_standard?: string
  item_theoretical_weight?: number
  warehouse_name?: string
  warehouse_id?: number
  item_id?: number
  item_matched?: boolean
  package_no?: string
  actual_weight?: number
  quantity?: number
  unit?: string
  pricing_standard?: string
  total_weight?: number
  taxed_unit_price?: number
  taxed_amount?: number
  untaxed_unit_price?: number
  untaxed_amount?: number
  tax_amount?: number
  contract_no?: string
  remark?: string
  [key: string]: unknown
}

export interface AuditLog {
  id: number
  user_id: number
  username: string
  action: string
  resource_type: string
  resource_id?: number
  detail?: string
  ip_address?: string
  created_at?: string
}

// ─── 费用结算 ────────────────────────────────────────────
export interface FreightSettlement {
  id: number
  sales_order_id: number
  order_no?: string
  customer_name?: string
  order_date?: string
  freight_cost: number
  freight_tax: number
  freight_total: number
  other_cost: number
  other_tax: number
  other_total: number
  remark?: string
  created_at?: string
}
