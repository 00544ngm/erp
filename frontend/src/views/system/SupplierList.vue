<template>
  <el-card>
    <template #header>
      <div class="page-header">
        <span>供应商管理</span>
        <el-button type="primary" @click="openAdd">新增供应商</el-button>
      </div>
    </template>
    <el-table v-loading="loading" :data="list" border stripe>
      <el-table-column prop="code" label="供应商编码" width="120" />
      <el-table-column prop="name" label="供应商名称" min-width="150" />
      <el-table-column prop="contact_person" label="联系人" width="100" />
      <el-table-column prop="contact_phone" label="联系电话" width="130" />
      <el-table-column prop="address" label="地址" min-width="200" />
      <el-table-column label="操作" width="100" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" link @click="openEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>
    <div class="pagination-wrap">
      <el-pagination
        v-model:current-page="page"
        :page-size="pageSize"
        :total="total"
        layout="prev, pager, next, total"
        @current-change="fetch"
      />
    </div>
    <el-dialog v-model="showDialog" :title="isEdit ? '编辑供应商' : '新增供应商'" width="40%">
      <el-form :model="form" label-width="100px">
        <el-form-item label="供应商编码" required><el-input v-model="form.code" /></el-form-item>
        <el-form-item label="供应商名称" required><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="联系人"><el-input v-model="form.contact_person" /></el-form-item>
        <el-form-item label="联系电话"><el-input v-model="form.contact_phone" /></el-form-item>
        <el-form-item label="地址"><el-input v-model="form.address" /></el-form-item>
        <el-form-item label="税号"><el-input v-model="form.tax_id" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import api from '@/api'
import type { Supplier } from '@/types'

const list = ref<Supplier[]>([])
const loading = ref(false)
const showDialog = ref(false)
const saving = ref(false)
const isEdit = ref(false)
const editId = ref<number | null>(null)
const form = ref<Partial<Supplier>>({})
const page = ref(1)
const pageSize = ref(50)
const total = ref(0)

async function fetch() {
  loading.value = true
  try {
    const res = await api.get('/common/suppliers', { params: { page: page.value, page_size: pageSize.value } }) as { data: Supplier[], total: number }
    list.value = res.data || []
    total.value = res.total || 0
  } finally {
    loading.value = false
  }
}

function openAdd() {
  isEdit.value = false
  editId.value = null
  form.value = {}
  showDialog.value = true
}

function openEdit(row: Supplier) {
  isEdit.value = true
  editId.value = row.id
  form.value = {
    code: row.code,
    name: row.name,
    contact_person: row.contact_person,
    contact_phone: row.contact_phone,
    address: row.address,
    tax_id: row.tax_id,
  }
  showDialog.value = true
}

async function save() {
  saving.value = true
  try {
    if (isEdit.value && editId.value) {
      await api.put(`/common/suppliers/${editId.value}`, form.value)
    } else {
      await api.post('/common/suppliers', form.value)
    }
    showDialog.value = false
    form.value = {}
    fetch()
  } finally {
    saving.value = false
  }
}

onMounted(fetch)
</script>

<style scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.pagination-wrap {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}
</style>
