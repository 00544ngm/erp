import axios, { isAxiosError } from 'axios'
import { ElMessage } from 'element-plus'

const api = axios.create({
  baseURL: '/api',
  timeout: 15000,
})

// 请求拦截器 — 自动带 token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('erp_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 响应拦截器
api.interceptors.response.use(
  (res) => res.data,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('erp_token')
      // 不在登录页才跳转
      if (window.location.pathname !== '/login') {
        window.location.href = '/login'
      }
    } else if (err.response?.status === 403) {
      ElMessage.error('无权限执行该操作')
    }
    return Promise.reject(err)
  },
)

export function getErrMsg(e: unknown, fallback = '操作失败'): string {
  if (isAxiosError(e)) {
    return e.response?.data?.detail || e.message
  }
  if (e instanceof Error) {
    return e.message
  }
  return fallback
}

export default api
