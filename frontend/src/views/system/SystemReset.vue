<template>
  <el-card>
    <template #header>
      <span>系统初始化</span>
    </template>
    <el-alert
      title="此操作将清空所有业务数据"
      type="warning"
      :closable="false"
      show-icon
      description="清空范围：采购单、销售单、费用结算、应收款、应付款、库存出入库记录。物料、供应商、客户、仓库、用户、角色、字典等基础档案不受影响。"
      style="margin-bottom: 20px"
    />
    <el-button type="danger" size="large" :loading="resetting" @click="firstConfirm">
      {{ resetting ? '正在重置...' : '初始化系统' }}
    </el-button>
  </el-card>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api, { getErrMsg } from '@/api'

const resetting = ref(false)

async function firstConfirm() {
  try {
    await ElMessageBox.confirm(
      '此操作将清空所有业务数据（采购单、销售单、费用结算、应收款、应付款、库存记录），且不可恢复。确定要继续吗？',
      '危险操作',
      { confirmButtonText: '确定重置', cancelButtonText: '取消', type: 'warning' },
    )
    await secondConfirm()
  } catch {
    /* 取消 */
  }
}

async function secondConfirm() {
  try {
    await ElMessageBox.confirm(
      '再次确认：所有业务数据将被永久删除。请确认您已做好备份。',
      '再次确认',
      { confirmButtonText: '确认，立即重置', cancelButtonText: '取消', type: 'error' },
    )
    await doReset()
  } catch {
    /* 取消 */
  }
}

async function doReset() {
  resetting.value = true
  try {
    await api.post('/common/reset')
    ElMessage.success('系统初始化成功')
  } catch (e: unknown) {
    ElMessage.error(getErrMsg(e, '重置失败'))
  } finally {
    resetting.value = false
  }
}
</script>
