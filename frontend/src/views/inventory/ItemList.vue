<template>
  <div>
    <el-card>
      <template #header>
        <div class="page-header">
          <span>物料管理</span>
          <div>
            <el-input
              v-model="keyword"
              placeholder="搜索编码/品名/规格"
              clearable
              style="width: 240px; margin-right: 12px"
              @clear="fetchItems"
              @keyup.enter="fetchItems"
            />
            <el-select
              v-model="categoryFilter"
              placeholder="品类"
              clearable
              style="width: 120px; margin-right: 12px"
              @change="fetchItems"
            >
              <el-option v-for="c in dictCategory" :key="c.id" :label="c.label" :value="c.label" />
            </el-select>
            <el-button
              type="primary"
              @click="resetForm(); showDialog = true"
              >新增物料</el-button
            >
            <el-button @click="exportExcel">导出 Excel</el-button>
          </div>
        </div>
      </template>
      <el-table v-loading="loading" :data="items" border stripe>
        <el-table-column prop="code" label="编码" width="120" />
        <el-table-column prop="name" label="品名" min-width="130" />
        <el-table-column prop="category" label="类别" width="80" />
        <el-table-column prop="spec" label="规格" min-width="150" />
        <el-table-column prop="material" label="材质" width="100" />
        <el-table-column prop="origin" label="产地" width="90" />
        <el-table-column prop="standard" label="标准" min-width="160" />
        <el-table-column prop="theoretical_weight" label="理计单重(kg)" width="120" />
        <el-table-column prop="unit" label="单位" width="60" />
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link @click="editItem(row)">编辑</el-button>
            <el-popconfirm title="确定删除该物料？" @confirm="deleteItem(row)">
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
          @current-change="fetchItems"
        />
      </div>
    </el-card>

    <el-dialog v-model="showDialog" :title="isEdit ? '编辑物料' : '新增物料'" width="60%">
      <el-form :model="form" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="编码" required>
              <el-input v-model="form.code" :disabled="isEdit" />
            </el-form-item>
            <el-form-item label="品名" required>
              <el-select v-model="form.name" clearable filterable allow-create style="width: 100%">
                <el-option v-for="c in dictItemName" :key="c.id" :label="c.label" :value="c.label" />
              </el-select>
            </el-form-item>
            <el-form-item label="类别">
              <el-select v-model="form.category" clearable style="width: 100%">
                <el-option v-for="c in dictCategory" :key="c.id" :label="c.label" :value="c.label" />
              </el-select>
            </el-form-item>
            <el-form-item label="规格">
              <el-input v-model="form.spec" />
            </el-form-item>
            <el-form-item label="材质">
              <el-select v-model="form.material" clearable filterable style="width: 100%">
                <el-option v-for="c in dictMaterial" :key="c.id" :label="c.label" :value="c.label" />
              </el-select>
            </el-form-item>
            <el-form-item label="产地">
              <el-select v-model="form.origin" clearable filterable style="width: 100%">
                <el-option v-for="c in dictOrigin" :key="c.id" :label="c.label" :value="c.label" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="标准">
              <el-select v-model="form.standard" clearable filterable style="width: 100%">
                <el-option v-for="c in dictStandard" :key="c.id" :label="c.label" :value="c.label" />
              </el-select>
            </el-form-item>
            <el-form-item label="理计单重(kg)">
              <el-input-number v-model="form.theoretical_weight" :min="0" :precision="3" style="width: 100%" />
            </el-form-item>
            <el-form-item label="单位" required>
              <el-select v-model="form.unit" clearable filterable style="width: 100%">
                <el-option v-for="u in dictUnit" :key="u.id" :label="u.label" :value="u.label" />
              </el-select>
            </el-form-item>
            <el-form-item label="库存预警(kg)">
              <el-input-number v-model="form.min_stock" :min="0" :precision="1" style="width: 100%" placeholder="0=不预警" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="showDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveItem">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api, { getErrMsg } from '@/api'
import { exportToExcel } from '@/utils/exportToExcel'
import type { Item, DictEntry } from '@/types'

const items = ref<Item[]>([])
const loading = ref(false)
const keyword = ref('')
const categoryFilter = ref('')
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)

const showDialog = ref(false)
const saving = ref(false)
const isEdit = ref(false)
const editId = ref<number | null>(null)
const form = ref<Partial<Item>>({ unit: '件' })
const dictCategory = ref<DictEntry[]>([])
const dictMaterial = ref<DictEntry[]>([])
const dictOrigin = ref<DictEntry[]>([])
const dictStandard = ref<DictEntry[]>([])
const dictUnit = ref<DictEntry[]>([])
const dictItemName = ref<DictEntry[]>([])

async function fetchItems() {
  loading.value = true
  try {
    const params: Record<string, string | number | undefined> = { page: page.value, page_size: pageSize.value }
    if (keyword.value) params.keyword = keyword.value
    if (categoryFilter.value) params.category = categoryFilter.value
    const res = await api.get('/inventory/items', { params }) as { data: Item[]; total: number }
    items.value = res.data
    total.value = res.total
  } catch (e: unknown) {
    ElMessage.error(getErrMsg(e, '获取物料列表失败'))
  } finally {
    loading.value = false
  }
}

function exportExcel() {
  exportToExcel(
    items.value,
    [
      { label: '编码', field: 'code' },
      { label: '品名', field: 'name' },
      { label: '类别', field: 'category' },
      { label: '规格', field: 'spec' },
      { label: '材质', field: 'material' },
      { label: '产地', field: 'origin' },
      { label: '标准', field: 'standard' },
      { label: '理计单重(kg)', field: 'theoretical_weight' },
      { label: '库存预警(kg)', field: 'min_stock' },
      { label: '单位', field: 'unit' },
    ],
    `物料_${new Date().toISOString().slice(0, 10)}`,
  )
}

function resetForm() {
  form.value = { unit: '件' }
  isEdit.value = false
  editId.value = null
}

function editItem(row: Item) {
  isEdit.value = true
  editId.value = row.id
  form.value = {
    code: row.code,
    name: row.name,
    category: row.category,
    spec: row.spec,
    material: row.material,
    origin: row.origin,
    standard: row.standard,
    theoretical_weight: row.theoretical_weight,
    unit: row.unit,
    min_stock: row.min_stock,
  }
  showDialog.value = true
}

async function saveItem() {
  saving.value = true
  try {
    if (isEdit.value && editId.value) {
      const { code, ...rest } = form.value
      await api.put(`/inventory/items/${editId.value}`, rest)
    } else {
      await api.post('/inventory/items', form.value)
    }
    showDialog.value = false
    resetForm()
    fetchItems()
  } catch (e: unknown) {
    ElMessage.error(getErrMsg(e, '保存失败'))
  } finally {
    saving.value = false
  }
}

async function deleteItem(row: Item) {
  try {
    await api.delete(`/inventory/items/${row.id}`)
    fetchItems()
  } catch (e: unknown) {
    ElMessage.error(getErrMsg(e, '删除失败'))
  }
}

async function fetchDict() {
  try {
    const [cat, mat, ori, std, unit, inm] = await Promise.all([
      api.get('/common/dict/category'),
      api.get('/common/dict/material'),
      api.get('/common/dict/origin'),
      api.get('/common/dict/standard'),
      api.get('/common/dict/unit'),
      api.get('/common/dict/item_name'),
    ])
    dictCategory.value = cat.data || []
    dictMaterial.value = mat.data || []
    dictOrigin.value = ori.data || []
    dictStandard.value = std.data || []
    dictUnit.value = unit.data || []
    dictItemName.value = inm.data || []
  } catch (e: unknown) {
    ElMessage.error('获取字典数据失败')
  }
}

onMounted(() => {
  fetchItems()
  fetchDict()
})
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
