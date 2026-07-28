<template>
  <el-container class="layout-container">
    <el-aside :width="collapsed ? '64px' : '220px'" class="layout-aside">
      <div class="logo" @click="collapsed = !collapsed">
        <span v-if="!collapsed">强恕实业</span>
        <span v-else>钢</span>
      </div>
      <el-menu
        :collapse="collapsed"
        :default-active="route.path"
        router
        background-color="#001529"
        text-color="#fff"
        active-text-color="#409eff"
      >
        <el-menu-item index="/dashboard">
          <el-icon><HomeFilled /></el-icon>
          <span>首页</span>
        </el-menu-item>
        <el-menu-item v-if="store.hasPerm('purchase.view')" index="/purchase/orders">
          <el-icon><ShoppingCart /></el-icon>
          <span>采购管理</span>
        </el-menu-item>
        <el-menu-item v-if="store.hasPerm('sale.view')" index="/sale/orders">
          <el-icon><TrendCharts /></el-icon>
          <span>销售管理</span>
        </el-menu-item>
        <el-menu-item v-if="store.hasPerm('freight.view')" index="/freight/settlement">
          <el-icon><Money /></el-icon>
          <span>费用结算</span>
        </el-menu-item>
        <el-sub-menu v-if="store.hasPerm('finance.view')" index="finance">
          <template #title>
            <el-icon><Money /></el-icon>
            <span>财务管理</span>
          </template>
          <el-menu-item index="/finance/summary">财务总览</el-menu-item>
          <el-menu-item index="/finance/receivable">应收款</el-menu-item>
          <el-menu-item index="/finance/payable">应付款</el-menu-item>
        </el-sub-menu>
        <el-sub-menu v-if="store.hasPerm('inventory.view')" index="inventory">
          <template #title>
            <el-icon><Box /></el-icon>
            <span>库存管理</span>
          </template>
          <el-menu-item index="/inventory/items">物料管理</el-menu-item>
          <el-menu-item index="/inventory/stock">库存查询</el-menu-item>
          <el-menu-item index="/inventory/warehouses">仓库管理</el-menu-item>
        </el-sub-menu>
        <el-sub-menu v-if="store.hasPerm('system.user') || store.hasPerm('system.role') || store.hasPerm('system.dict')" index="system">
          <template #title>
            <el-icon><Setting /></el-icon>
            <span>系统设置</span>
          </template>
          <el-menu-item index="/system/customers">客户管理</el-menu-item>
          <el-menu-item index="/system/suppliers">供应商管理</el-menu-item>
          <el-menu-item v-if="store.hasPerm('system.dict')" index="/system/dict">数据字典</el-menu-item>
          <el-divider style="border-color: #333; margin: 4px 0" />
          <el-menu-item v-if="store.hasPerm('system.user')" index="/system/users">用户管理</el-menu-item>
          <el-menu-item v-if="store.hasPerm('system.role')" index="/system/roles">角色管理</el-menu-item>
          <el-divider style="border-color: #333; margin: 4px 0" />
          <el-menu-item v-if="store.hasPerm('auditlog.view')" index="/system/audit-log">审计日志</el-menu-item>
          <el-divider style="border-color: #333; margin: 4px 0" />
          <el-menu-item v-if="store.hasPerm('system.reset')" index="/system/reset">系统初始化</el-menu-item>
        </el-sub-menu>
      </el-menu>
    </el-aside>
    <el-container>
      <el-header class="layout-header">
        <el-breadcrumb>
          <el-breadcrumb-item :to="{ path: '/' }">首页</el-breadcrumb-item>
          <el-breadcrumb-item>{{ route.meta.title }}</el-breadcrumb-item>
        </el-breadcrumb>
        <div class="header-right">
          <el-dropdown @command="handleCommand">
            <span class="header-user">
              {{ store.userInfo?.display_name || store.userInfo?.username || '用户' }}
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-item command="logout">退出登录</el-dropdown-item>
            </template>
          </el-dropdown>
        </div>
      </el-header>
      <el-main class="layout-main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { HomeFilled, ShoppingCart, TrendCharts, Money, Box, Setting, ArrowDown } from '@element-plus/icons-vue'
import { useRoute, useRouter } from 'vue-router'
import { ref } from 'vue'
import { useAppStore } from '@/stores/app'

const route = useRoute()
const router = useRouter()
const collapsed = ref(false)
const store = useAppStore()

function handleCommand(cmd: string) {
  if (cmd === 'logout') {
    store.logout()
    router.push('/login')
  }
}
</script>

<style scoped>
.layout-container {
  height: 100vh;
}
.layout-aside {
  background: #001529;
  overflow: hidden;
  transition: width 0.25s ease;
}
.layout-aside:hover {
  overflow-y: auto;
}
.layout-aside .el-menu {
  border-right: none;
}
.logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 20px;
  font-weight: bold;
  cursor: pointer;
}
.layout-header {
  background: #fff;
  border-bottom: 1px solid #eee;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
}
.header-right {
  display: flex;
  align-items: center;
}
.header-user {
  cursor: pointer;
  font-size: 14px;
  color: #333;
  display: flex;
  align-items: center;
  gap: 4px;
}
.layout-main {
  background: #f5f7fa;
  padding: 20px;
}
</style>
<style>
.el-menu--popup {
  background: #001529 !important;
}
.el-menu--popup .el-menu-item {
  background: #001529 !important;
  color: #fff !important;
  min-width: 150px !important;
}
.el-menu--popup .el-menu-item:hover {
  background: #409eff !important;
}
.el-menu--popup .el-menu-item.is-active {
  background: #409eff !important;
}
</style>
