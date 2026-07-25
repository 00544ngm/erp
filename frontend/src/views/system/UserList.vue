<template>
  <el-card>
    <template #header>
      <div class="page-header">
        <span>用户管理</span>
        <el-button type="primary" @click="openAdd">新增用户</el-button>
      </div>
    </template>
    <el-table v-loading="loading" :data="users" border stripe>
      <el-table-column prop="username" label="用户名" width="140" />
      <el-table-column prop="display_name" label="显示名" min-width="140" />
      <el-table-column label="角色" min-width="180">
        <template #default="{ row }">
          <el-tag v-for="r in row.roles" :key="r.id" style="margin-right: 4px">{{ r.name }}</el-tag>
          <span v-if="!row.roles?.length" class="text-muted">无</span>
        </template>
      </el-table-column>
      <el-table-column prop="is_active" label="状态" width="80">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'info'">{{ row.is_active ? '启用' : '停用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="创建时间" width="180" />
      <el-table-column label="操作" width="260" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" link @click="openEdit(row)">编辑</el-button>
          <el-button type="warning" link @click="openRoleAssign(row)">分配角色</el-button>
          <el-popconfirm v-if="row.username !== 'admin'" title="确定删除该用户？" @confirm="doDelete(row)">
            <template #reference>
              <el-button type="danger" link>删除</el-button>
            </template>
          </el-popconfirm>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑用户' : '新增用户'" width="420px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="用户名" required>
          <el-input v-model="form.username" :disabled="isEdit" />
        </el-form-item>
        <el-form-item label="显示名">
          <el-input v-model="form.display_name" />
        </el-form-item>
        <el-form-item label="密码" :required="!isEdit">
          <el-input v-model="form.password" type="password" show-password :placeholder="isEdit ? '留空不修改' : ''" />
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="form.is_active" active-text="启用" inactive-text="停用" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="roleDialog" title="分配角色" width="400px">
      <el-checkbox-group v-model="selectedRoleIds">
        <el-checkbox v-for="r in allRoles" :key="r.id" :value="r.id" style="display: flex; margin-bottom: 8px">{{
          r.name
        }}</el-checkbox>
      </el-checkbox-group>
      <template #footer>
        <el-button @click="roleDialog = false">取消</el-button>
        <el-button type="primary" :loading="savingRole" @click="saveRoles">保存</el-button>
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api, { getErrMsg } from '@/api'
import type { User, Role } from '@/types'

const users = ref<User[]>([])
const allRoles = ref<Role[]>([])
const loading = ref(false)
const dialogVisible = ref(false)
const saving = ref(false)
const isEdit = ref(false)
const editId = ref<number | null>(null)
const form = ref<{ username: string; display_name: string; password: string; is_active: boolean }>({ username: '', display_name: '', password: '', is_active: true })

const roleDialog = ref(false)
const savingRole = ref(false)
const selectedRoleIds = ref<number[]>([])
const currentUser = ref<User | null>(null)

async function fetchUsers() {
  loading.value = true
  try {
    const res = await api.get('/system/users') as { data: User[] }
    users.value = res.data || []
  } catch (e: unknown) {
    ElMessage.error(getErrMsg(e, '获取用户列表失败'))
  } finally {
    loading.value = false
  }
}

async function fetchRoles() {
  try {
    const res = await api.get('/system/roles') as { data: Role[] }
    allRoles.value = res.data || []
  } catch (e: unknown) {
    ElMessage.error(getErrMsg(e, '获取角色列表失败'))
  }
}

function openAdd() {
  isEdit.value = false
  editId.value = null
  form.value = { username: '', display_name: '', password: '', is_active: true }
  dialogVisible.value = true
}

function openEdit(row: User) {
  isEdit.value = true
  editId.value = row.id
  form.value = { username: row.username, display_name: row.display_name ?? '', password: '', is_active: row.is_active ?? true }
  dialogVisible.value = true
}

async function save() {
  saving.value = true
  try {
    if (isEdit.value && editId.value) {
      await api.put(`/system/users/${editId.value}`, form.value)
    } else {
      await api.post('/system/users', form.value)
    }
    dialogVisible.value = false
    fetchUsers()
  } catch (e: unknown) {
    ElMessage.error(getErrMsg(e, '保存失败'))
  } finally {
    saving.value = false
  }
}

async function doDelete(row: User) {
  try {
    await api.delete(`/system/users/${row.id}`)
    fetchUsers()
  } catch {
    // 错误已在拦截器中处理
  }
}

function openRoleAssign(row: User) {
  currentUser.value = row
  selectedRoleIds.value = (row.roles || []).map((r: Role) => r.id)
  roleDialog.value = true
}

async function saveRoles() {
  savingRole.value = true
  try {
    await api.put(`/system/users/${currentUser.value!.id}/roles`, { role_ids: selectedRoleIds.value })
    roleDialog.value = false
    fetchUsers()
  } catch (e: unknown) {
    ElMessage.error(getErrMsg(e, '保存角色分配失败'))
  } finally {
    savingRole.value = false
  }
}

onMounted(() => {
  fetchUsers()
  fetchRoles()
})
</script>

<style scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.text-muted {
  color: #999;
}
</style>
