<template>
  <el-card>
    <template #header>
      <div class="page-header">
        <span>数据字典管理</span>
      </div>
    </template>
    <el-row :gutter="20">
      <el-col :span="6">
        <el-card shadow="never">
          <template #header>字典类型</template>
          <el-menu :default-active="activeType" @select="activeType = $event">
            <el-menu-item v-for="t in dictTypes" :key="t.key" :index="t.key">
              {{ t.label }}
            </el-menu-item>
          </el-menu>
        </el-card>
      </el-col>
      <el-col :span="18">
        <div class="table-header">
          <span style="font-weight: 600; font-size: 15px">{{ currentTypeLabel }} — {{ items.length }} 项</span>
          <el-button type="primary" size="small" @click="openAdd">+ 新增</el-button>
        </div>
        <el-table v-loading="loading" :data="items" border stripe style="margin-top: 12px">
          <el-table-column prop="sort_order" label="排序" width="80" />
          <el-table-column prop="label" label="标签" min-width="200" />
          <el-table-column label="操作" width="160">
            <template #default="{ row }">
              <el-button type="primary" link @click="openEdit(row)">编辑</el-button>
              <el-popconfirm title="确定删除该字典项？" @confirm="deleteItem(row)">
                <template #reference>
                  <el-button type="danger" link>删除</el-button>
                </template>
              </el-popconfirm>
            </template>
          </el-table-column>
        </el-table>
      </el-col>
    </el-row>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑字典项' : '新增字典项'" width="400px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="标签" required>
          <el-input v-model="form.label" />
        </el-form-item>
        <el-form-item label="排序">
          <el-input-number v-model="form.sort_order" :min="0" style="width: 100%" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveItem">保存</el-button>
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import api from '@/api'
import type { DictEntry } from '@/types'

const dictTypes = [
  { key: 'category', label: '类别' },
  { key: 'material', label: '材质' },
  { key: 'origin', label: '产地' },
  { key: 'standard', label: '标准' },
  { key: 'unit', label: '数量单位' },
  { key: 'spec', label: '规格' },
  { key: 'item_name', label: '品名' },
]
const activeType = ref('material')
const items = ref<DictEntry[]>([])
const loading = ref(false)

const currentTypeLabel = computed(() => dictTypes.find((t) => t.key === activeType.value)?.label || '')

const dialogVisible = ref(false)
const isEdit = ref(false)
const saving = ref(false)
const editId = ref<number | null>(null)
const form = ref({ label: '', sort_order: 0 })

async function fetchItems() {
  loading.value = true
  try {
    const res = await api.get(`/common/dict/${activeType.value}`) as { data: DictEntry[] }
    items.value = res.data || []
  } finally {
    loading.value = false
  }
}

function openAdd() {
  isEdit.value = false
  editId.value = null
  form.value = { label: '', sort_order: items.value.length }
  dialogVisible.value = true
}

function openEdit(row: DictEntry) {
  isEdit.value = true
  editId.value = row.id
  form.value = { label: row.label, sort_order: row.sort_order ?? 0 }
  dialogVisible.value = true
}

async function saveItem() {
  saving.value = true
  try {
    if (isEdit.value) {
      await api.put(`/common/dict/${activeType.value}/${editId.value}`, form.value)
    } else {
      await api.post(`/common/dict/${activeType.value}`, form.value)
    }
    dialogVisible.value = false
    fetchItems()
  } finally {
    saving.value = false
  }
}

async function deleteItem(row: DictEntry) {
  try {
    await api.delete(`/common/dict/${activeType.value}/${row.id}`)
    fetchItems()
  } catch {
    // 错误已在拦截器中处理
  }
}

watch(activeType, fetchItems, { immediate: true })
</script>

<style scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.table-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>
