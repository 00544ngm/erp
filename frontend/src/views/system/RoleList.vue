<template>
  <el-card>
    <template #header>
      <div class="page-header">
        <span>角色管理</span>
        <el-button type="primary" @click="openAdd">新增角色</el-button>
      </div>
    </template>
    <el-table v-loading="loading" :data="roles" border stripe>
      <el-table-column prop="name" label="角色名称" width="140" />
      <el-table-column prop="code" label="编码" width="120" />
      <el-table-column prop="description" label="描述" min-width="200" />
      <el-table-column label="权限数" width="90">
        <template #default="{ row }"> {{ row.permissions?.length || 0 }} 项 </template>
      </el-table-column>
      <el-table-column label="操作" width="220" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" link @click="openEdit(row)">编辑</el-button>
          <el-button type="warning" link @click="openPermAssign(row)">分配权限</el-button>
          <el-popconfirm v-if="row.code !== 'admin'" title="确定删除该角色？" @confirm="doDelete(row)">
            <template #reference>
              <el-button type="danger" link>删除</el-button>
            </template>
          </el-popconfirm>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑角色' : '新增角色'" width="420px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="角色名称" required>
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="编码" required>
          <el-input v-model="form.code" :disabled="isEdit" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="permDialog" title="分配权限" width="500px">
      <el-checkbox-group v-model="selectedPermIds">
        <div v-for="group in permGroups" :key="group.label" style="margin-bottom: 12px">
          <div style="font-weight: 600; margin-bottom: 4px; font-size: 14px">{{ group.label }}</div>
          <el-checkbox v-for="p in group.perms" :key="p.id" :value="p.id" style="margin-right: 12px">{{
            p.name
          }}</el-checkbox>
        </div>
      </el-checkbox-group>
      <template #footer>
        <el-button @click="permDialog = false">取消</el-button>
        <el-button type="primary" :loading="savingPerm" @click="savePerms">保存</el-button>
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import api from '@/api'
import type { Role, Permission } from '@/types'

const roles = ref<Role[]>([])
const allPermissions = ref<Permission[]>([])
const loading = ref(false)
const dialogVisible = ref(false)
const saving = ref(false)
const isEdit = ref(false)
const editId = ref<number | null>(null)
const form = ref<Partial<Role>>({ name: '', code: '', description: '' })

const permDialog = ref(false)
const savingPerm = ref(false)
const selectedPermIds = ref<number[]>([])
const currentRole = ref<Role | null>(null)

const permGroups = computed(() => {
  const groups: Record<string, { label: string; perms: Permission[] }> = {
    purchase: { label: '采购管理', perms: [] },
    sale: { label: '销售管理', perms: [] },
    finance: { label: '财务管理', perms: [] },
    inventory: { label: '库存管理', perms: [] },
    system: { label: '系统设置', perms: [] },
  }
  for (const p of allPermissions.value) {
    const prefix = p.code.split('.')[0]
    if (groups[prefix]) {
      groups[prefix].perms.push(p)
    }
  }
  return Object.values(groups).filter((g) => g.perms.length > 0)
})

async function fetchRoles() {
  loading.value = true
  try {
    const res = await api.get('/system/roles') as { data: Role[] }
    roles.value = res.data || []
  } finally {
    loading.value = false
  }
}

async function fetchPermissions() {
  const res = await api.get('/system/permissions') as { data: Permission[] }
  allPermissions.value = res.data || []
}

function openAdd() {
  isEdit.value = false
  editId.value = null
  form.value = { name: '', code: '', description: '' }
  dialogVisible.value = true
}

function openEdit(row: Role) {
  isEdit.value = true
  editId.value = row.id
  form.value = { name: row.name, code: row.code, description: row.description }
  dialogVisible.value = true
}

async function save() {
  saving.value = true
  try {
    if (isEdit.value && editId.value) {
      await api.put(`/system/roles/${editId.value}`, form.value)
    } else {
      await api.post('/system/roles', form.value)
    }
    dialogVisible.value = false
    fetchRoles()
  } finally {
    saving.value = false
  }
}

async function doDelete(row: Role) {
  try {
    await api.delete(`/system/roles/${row.id}`)
    fetchRoles()
  } catch {
    // 错误已在拦截器中处理
  }
}

function openPermAssign(row: Role) {
  currentRole.value = row
  selectedPermIds.value = (row.permissions || []).map((p: Permission) => p.id)
  permDialog.value = true
}

async function savePerms() {
  savingPerm.value = true
  try {
    await api.put(`/system/roles/${currentRole.value!.id}/permissions`, { permission_ids: selectedPermIds.value })
    permDialog.value = false
    fetchRoles()
  } finally {
    savingPerm.value = false
  }
}

onMounted(() => {
  fetchRoles()
  fetchPermissions()
})
</script>

<style scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>
