<template>
  <div class="login-container">
    <div class="login-left">
      <div class="left-content">
        <div class="brand">
          <div class="brand-icon">
            <svg viewBox="0 0 48 48" fill="none" width="56" height="56">
              <rect x="4" y="20" width="8" height="24" rx="1" fill="#409eff" />
              <rect x="18" y="10" width="8" height="34" rx="1" fill="#64b5f6" />
              <rect x="32" y="16" width="8" height="28" rx="1" fill="#90caf9" />
              <circle cx="24" cy="6" r="4" fill="#ffd54f" />
            </svg>
          </div>
          <h1 class="brand-title">强恕实业</h1>
          <p class="brand-subtitle">钢材贸易数字化管理平台</p>
        </div>
        <div class="brand-features">
          <div class="feature-item">
            <el-icon :size="20"><Check /></el-icon>
            <span>采购 / 销售全流程管理</span>
          </div>
          <div class="feature-item">
            <el-icon :size="20"><Check /></el-icon>
            <span>库存实时查询与监控</span>
          </div>
          <div class="feature-item">
            <el-icon :size="20"><Check /></el-icon>
            <span>财务应收应付一体化</span>
          </div>
          <div class="feature-item">
            <el-icon :size="20"><Check /></el-icon>
            <span>角色权限精细化管理</span>
          </div>
        </div>
        <p class="brand-copyright">© 2026 强恕实业 版权所有</p>
      </div>
    </div>
    <div class="login-right">
      <div class="login-card-wrapper">
        <div class="login-card">
          <div class="login-header">
            <h2 class="login-title">欢迎登录</h2>
            <p class="login-desc">请输入您的账号信息</p>
          </div>
          <el-form ref="formRef" :model="form" :rules="rules" @keyup.enter="handleLogin">
            <el-form-item prop="username">
              <el-input v-model="form.username" placeholder="用户名" size="large" :prefix-icon="User" />
            </el-form-item>
            <el-form-item prop="password">
              <el-input
                v-model="form.password"
                type="password"
                placeholder="密码"
                size="large"
                show-password
                :prefix-icon="Lock"
              />
            </el-form-item>
            <p v-if="error" class="login-error">
              <el-icon><WarningFilled /></el-icon>
              {{ error }}
            </p>
            <el-form-item>
              <el-button type="primary" size="large" :loading="loading" class="login-btn" @click="handleLogin">
                {{ loading ? '登录中...' : '登 录' }}
              </el-button>
            </el-form-item>
          </el-form>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import type { FormInstance } from 'element-plus'
import { useRouter } from 'vue-router'
import { User, Lock, Check, WarningFilled } from '@element-plus/icons-vue'
import { getErrMsg } from '@/api'
import { useAppStore } from '@/stores/app'

const router = useRouter()
const store = useAppStore()

const form = reactive({ username: '', password: '' })
const loading = ref(false)
const error = ref('')
const formRef = ref<FormInstance | null>(null)

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

async function handleLogin() {
  error.value = ''
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  try {
    await store.login(form.username, form.password)
    router.replace('/')
  } catch (err: unknown) {
    error.value = getErrMsg(err, '登录失败')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-container {
  height: 100vh;
  display: flex;
  background: #f0f2f5;
}

/* ===== 左侧品牌区域 ===== */
.login-left {
  width: 520px;
  min-width: 520px;
  background: linear-gradient(160deg, #001529 0%, #002a4d 50%, #003d6b 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  overflow: hidden;
}
.login-left::before {
  content: '';
  position: absolute;
  inset: 0;
  background:
    radial-gradient(ellipse 600px 400px at 20% 30%, rgba(64, 158, 255, 0.12) 0%, transparent 100%),
    radial-gradient(ellipse 500px 500px at 80% 70%, rgba(100, 181, 246, 0.08) 0%, transparent 100%);
}
.login-left::after {
  content: '';
  position: absolute;
  inset: 0;
  background-image: url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%23ffffff' fill-opacity='0.03'%3E%3Cpath d='M36 34v-4h-2v4h-4v2h4v4h2v-4h4v-2h-4zm0-30V0h-2v4h-4v2h4v4h2V6h4V4h-4zM6 34v-4H4v4H0v2h4v4h2v-4h4v-2H6zM6 4V0H4v4H0v2h4v4h2V6h4V4H6z'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E");
  opacity: 0.5;
}
.left-content {
  position: relative;
  z-index: 1;
  padding: 60px 48px;
}
.brand {
  margin-bottom: 56px;
}
.brand-icon {
  margin-bottom: 20px;
  filter: drop-shadow(0 4px 12px rgba(64, 158, 255, 0.3));
}
.brand-title {
  font-size: 36px;
  font-weight: 700;
  color: #fff;
  margin: 0 0 8px;
  letter-spacing: 4px;
}
.brand-subtitle {
  font-size: 15px;
  color: rgba(255, 255, 255, 0.6);
  margin: 0;
  letter-spacing: 2px;
}
.brand-features {
  display: flex;
  flex-direction: column;
  gap: 18px;
  margin-bottom: 80px;
}
.feature-item {
  display: flex;
  align-items: center;
  gap: 10px;
  color: rgba(255, 255, 255, 0.75);
  font-size: 14px;
}
.feature-item .el-icon {
  color: #409eff;
  flex-shrink: 0;
}
.brand-copyright {
  color: rgba(255, 255, 255, 0.3);
  font-size: 12px;
  margin: 0;
}

/* ===== 右侧登录区域 ===== */
.login-right {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  min-width: 0;
}
.login-card-wrapper {
  width: 400px;
  padding: 20px;
}
.login-card {
  padding: 40px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 16px rgba(0, 0, 0, 0.08);
}
.login-header {
  margin-bottom: 32px;
}
.login-title {
  font-size: 24px;
  font-weight: 600;
  color: #1d2129;
  margin: 0 0 8px;
}
.login-desc {
  font-size: 14px;
  color: #86909c;
  margin: 0;
}

.login-header {
  text-align: center;
}
.login-title {
  letter-spacing: 1px;
}
.login-desc {
  margin-top: 4px;
}

:deep(.el-input__prefix) {
  font-size: 18px;
}
:deep(.el-input__wrapper) {
  padding-left: 12px;
}
.login-btn {
  width: 100%;
  height: 44px;
  font-size: 16px;
  letter-spacing: 6px;
  border-radius: 8px;
  margin-top: 4px;
}
.login-error {
  color: #f56c6c;
  font-size: 13px;
  margin: -8px 0 12px;
  display: flex;
  align-items: center;
  gap: 6px;
  line-height: 1.3;
}
</style>
