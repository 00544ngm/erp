import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '@/api'

const TOKEN_KEY = 'erp_token'

export const useAppStore = defineStore('app', () => {
  const collapsed = ref(false)
  const token = ref(localStorage.getItem(TOKEN_KEY) || '')
  const userInfo = ref<any>(null)

  const isLoggedIn = computed(() => !!token.value)

  function toggleCollapsed() {
    collapsed.value = !collapsed.value
  }

  async function login(username: string, password: string) {
    const res: any = await api.post('/common/login', { username, password })
    token.value = res.access_token
    localStorage.setItem(TOKEN_KEY, res.access_token)
    await fetchUserInfo()
  }

  async function fetchUserInfo() {
    const res: any = await api.get('/common/me')
    userInfo.value = res
    return res
  }

  function logout() {
    token.value = ''
    userInfo.value = null
    localStorage.removeItem(TOKEN_KEY)
  }

  // 如果已有 token，启动时加载用户信息
  if (token.value) {
    fetchUserInfo().catch(() => logout())
  }

  return { collapsed, token, userInfo, isLoggedIn, toggleCollapsed, login, logout, fetchUserInfo }
})
