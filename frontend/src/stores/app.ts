import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '@/api'
import type { User } from '@/types'

const TOKEN_KEY = 'erp_token'

export const useAppStore = defineStore('app', () => {
  const collapsed = ref(false)
  const token = ref(localStorage.getItem(TOKEN_KEY) || '')
  const userInfo = ref<User | null>(null)
  const permissions = ref<string[]>([])

  const isLoggedIn = computed(() => !!token.value)

  function hasPerm(code: string): boolean {
    return permissions.value.includes(code)
  }

  function toggleCollapsed() {
    collapsed.value = !collapsed.value
  }

  async function login(username: string, password: string) {
    const res = await api.post('/common/login', { username, password }) as { access_token: string }
    token.value = res.access_token
    localStorage.setItem(TOKEN_KEY, res.access_token)
    await fetchUserInfo()
  }

  async function fetchUserInfo() {
    const res = await api.get('/common/me') as User & { permissions?: string[] }
    userInfo.value = res
    permissions.value = res.permissions || []
    return res
  }

  function logout() {
    token.value = ''
    userInfo.value = null
    permissions.value = []
    localStorage.removeItem(TOKEN_KEY)
  }

  // 如果已有 token，启动时加载用户信息
  if (token.value) {
    fetchUserInfo().catch(() => logout())
  }

  return { collapsed, token, userInfo, permissions, isLoggedIn, hasPerm, toggleCollapsed, login, logout, fetchUserInfo }
})
