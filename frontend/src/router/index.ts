import { createRouter, createWebHistory } from 'vue-router'
import Layout from '../layout/MainLayout.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/login',
      name: 'Login',
      component: () => import('../views/Login.vue'),
      meta: { title: '登录', noAuth: true },
    },
    {
      path: '/',
      component: Layout,
      redirect: '/dashboard',
      children: [
        {
          path: 'dashboard',
          name: 'Dashboard',
          component: () => import('../views/dashboard/Dashboard.vue'),
          meta: { title: '首页' },
        },
        {
          path: 'purchase/orders',
          name: 'PurchaseOrders',
          component: () => import('../views/purchase/OrderList.vue'),
          meta: { title: '采购单' },
        },
        {
          path: 'sale/orders',
          name: 'SalesOrders',
          component: () => import('../views/sale/OrderList.vue'),
          meta: { title: '销售单' },
        },
        {
          path: 'freight/settlement',
          name: 'FreightSettlement',
          component: () => import('../views/freight/SettlementList.vue'),
          meta: { title: '费用结算' },
        },
        {
          path: 'finance/summary',
          name: 'FinanceSummary',
          component: () => import('../views/finance/Summary.vue'),
          meta: { title: '财务总览' },
        },
        {
          path: 'finance/receivable',
          name: 'Receivable',
          component: () => import('../views/finance/Receivable.vue'),
          meta: { title: '应收款' },
        },
        {
          path: 'finance/payable',
          name: 'Payable',
          component: () => import('../views/finance/Payable.vue'),
          meta: { title: '应付款' },
        },
        {
          path: 'inventory/items',
          name: 'Items',
          component: () => import('../views/inventory/ItemList.vue'),
          meta: { title: '物料管理' },
        },
        {
          path: 'inventory/stock',
          name: 'Stock',
          component: () => import('../views/inventory/StockList.vue'),
          meta: { title: '库存查询' },
        },
        {
          path: 'inventory/warehouses',
          name: 'Warehouses',
          component: () => import('../views/inventory/WarehouseList.vue'),
          meta: { title: '仓库管理' },
        },
        {
          path: 'system/customers',
          name: 'Customers',
          component: () => import('../views/system/CustomerList.vue'),
          meta: { title: '客户管理' },
        },
        {
          path: 'system/suppliers',
          name: 'Suppliers',
          component: () => import('../views/system/SupplierList.vue'),
          meta: { title: '供应商管理' },
        },
        {
          path: 'system/dict',
          name: 'Dict',
          component: () => import('../views/system/DictManager.vue'),
          meta: { title: '数据字典' },
        },
        {
          path: 'system/users',
          name: 'Users',
          component: () => import('../views/system/UserList.vue'),
          meta: { title: '用户管理' },
        },
        {
          path: 'system/roles',
          name: 'Roles',
          component: () => import('../views/system/RoleList.vue'),
          meta: { title: '角色管理' },
        },
        {
          path: 'system/audit-log',
          name: 'AuditLog',
          component: () => import('../views/system/AuditLog.vue'),
          meta: { title: '审计日志' },
        },
        {
          path: 'system/reset',
          name: 'SystemReset',
          component: () => import('../views/system/SystemReset.vue'),
          meta: { title: '系统初始化' },
        },
      ],
    },
  ],
})

// 导航守卫
router.beforeEach((to, _from, next) => {
  const token = localStorage.getItem('erp_token')
  document.title = (to.meta.title as string) || '强恕实业'
  if (to.meta.noAuth) {
    next()
  } else if (!token) {
    next('/login')
  } else {
    next()
  }
})

export default router
