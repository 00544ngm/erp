<template>
  <el-card>
    <template #header>
      <div class="page-header">
        <span>仓库管理</span>
        <el-button type="primary" @click="openAdd">新增仓库</el-button>
      </div>
    </template>
    <el-table :data="list" border stripe v-loading="loading">
      <el-table-column prop="code" label="仓库编码" width="120" />
      <el-table-column prop="name" label="仓库名称" min-width="150" />
      <el-table-column prop="address" label="地址" min-width="200" />
      <el-table-column label="状态" width="80">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'info'">{{ row.is_active ? '启用' : '停用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" link @click="openEdit(row)">编辑</el-button>
          <el-popconfirm title="确定删除?" @confirm="doDelete(row.id)">
            <template #reference>
              <el-button type="danger" link>删除</el-button>
            </template>
          </el-popconfirm>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑仓库' : '新增仓库'" width="500px">
      <el-form :model="form" label-width="100px">
        <el-form-item label="仓库编码" required>
          <el-input v-model="form.code" :disabled="isEdit" />
        </el-form-item>
        <el-form-item label="仓库名称" required>
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="地址">
          <el-input v-model="form.address" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api'
import type { Warehouse } from '@/types'

const list = ref<Warehouse[]>([])
const loading = ref(false)
const dialogVisible = ref(false)
const saving = ref(false)
const isEdit = ref(false)
const editId = ref<number | null>(null)
const form = ref<Record<string, any>>({})

async function fetchList() {
  loading.value = true
  try {
    const res: any = await api.get('/inventory/warehouses')
    list.value = res.data || []
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || '获取仓库列表失败')
  } finally {
    loading.value = false
  }
}

function openAdd() {
  isEdit.value = false
  editId.value = null
  form.value = {}
  dialogVisible.value = true
}

function openEdit(row: any) {
  isEdit.value = true
  editId.value = row.id
  form.value = { code: row.code, name: row.name, address: row.address }
  dialogVisible.value = true
}

async function save() {
  saving.value = true
  try {
    if (isEdit.value && editId.value) {
      await api.put(`/inventory/warehouses/${editId.value}`, { name: form.value.name, address: form.value.address })
    } else {
      await api.post('/inventory/warehouses', form.value)
    }
    dialogVisible.value = false
    fetchList()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || '保存失败')
  } finally {
    saving.value = false
  }
}

async function doDelete(id: number) {
  try {
    await api.delete(`/inventory/warehouses/${id}`)
    fetchList()
  } catch {
    // 错误已在拦截器中处理
  }
}

onMounted(fetchList)
</script>

<style scoped>
.page-header { display: flex; justify-content: space-between; align-items: center; }
</style>
