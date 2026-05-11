<template>
  <div class="login-page">
    <!-- 背景装饰：扫描线 -->
    <div class="scan-line"></div>
    <!-- 背景网格 -->
    <div class="grid-bg"></div>

    <div class="login-card">
      <!-- 顶部品牌区 -->
      <div class="brand-area">
        <div class="brand-icon">
          <span class="icon-hex">⬡</span>
          <span class="icon-inner">CT</span>
        </div>
        <h1 class="brand-title">Industrial Vision OS</h1>
        <p class="brand-sub">工业智能无损检测平台 · v2.0</p>
      </div>

      <!-- 分割线 -->
      <div class="divider">
        <span class="divider-line"></span>
        <span class="divider-text">身份验证</span>
        <span class="divider-line"></span>
      </div>

      <!-- 登录表单 -->
      <el-form :model="loginForm" @submit.prevent="handleLogin" class="login-form">
        <el-form-item class="form-item">
          <el-input
            v-model="loginForm.username"
            placeholder="系统账号"
            prefix-icon="User"
            size="large"
            :disabled="isLoading"
            id="input-username"
          />
        </el-form-item>
        <el-form-item class="form-item">
          <el-input
            v-model="loginForm.password"
            type="password"
            placeholder="安全密钥"
            prefix-icon="Lock"
            size="large"
            show-password
            :disabled="isLoading"
            id="input-password"
            @keyup.enter="handleLogin"
          />
        </el-form-item>

        <el-button
          type="primary"
          :loading="isLoading"
          class="login-btn"
          size="large"
          id="btn-login"
          @click="handleLogin"
        >
          <span v-if="!isLoading">建立安全连接</span>
          <span v-else>鉴权中...</span>
        </el-button>
      </el-form>

      <!-- 底部提示 -->
      <p class="footer-tip">系统仅限授权人员访问 · 操作均有留存记录</p>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { login } from '../api/auth.js'

const router = useRouter()
const isLoading = ref(false)
const loginForm = ref({ username: '', password: '' })

const handleLogin = async () => {
  if (!loginForm.value.username || !loginForm.value.password) {
    return ElMessage.warning('账号和密码不能为空')
  }

  isLoading.value = true
  try {
    const res = await login(loginForm.value.username, loginForm.value.password)

    // 持久化 Token 与身份信息
    localStorage.setItem('token', res.access_token)
    localStorage.setItem('role', res.role)
    localStorage.setItem('username', res.username)

    ElMessage.success(`连接成功，欢迎回来 ${res.username}`)

    // 按角色重定向到专属面板
    if (res.role === 'admin') {
      router.push('/admin')
    } else if (res.role === 'auditor') {
      router.push('/auditor')
    } else {
      router.push('/workspace')
    }
  } catch (error) {
    // Axios 拦截器会弹 ElMessage，此处只做 loading 复位
  } finally {
    isLoading.value = false
  }
}
</script>

<style scoped>
/* ── 全页背景 ── */
.login-page {
  position: relative;
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background:
    radial-gradient(ellipse at 20% 50%, rgba(0, 60, 120, 0.3) 0%, transparent 60%),
    radial-gradient(ellipse at 80% 20%, rgba(0, 100, 80, 0.18) 0%, transparent 50%),
    #0f1623;
  overflow: hidden;
}

/* 背景网格 */
.grid-bg {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(0, 200, 255, 0.04) 1px, transparent 1px),
    linear-gradient(90deg, rgba(0, 200, 255, 0.04) 1px, transparent 1px);
  background-size: 60px 60px;
  pointer-events: none;
}

/* 扫描线动画 */
.scan-line {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 2px;
  background: linear-gradient(90deg, transparent, rgba(0, 200, 255, 0.6), transparent);
  animation: scan 4s linear infinite;
  pointer-events: none;
  z-index: 1;
}

@keyframes scan {
  0% { top: 0; opacity: 1; }
  95% { opacity: 0.8; }
  100% { top: 100%; opacity: 0; }
}

/* ── 卡片 ── */
.login-card {
  position: relative;
  z-index: 2;
  width: 420px;
  padding: 40px 44px 36px;
  background: rgba(20, 35, 55, 0.9);
  border: 1px solid rgba(0, 180, 220, 0.22);
  border-radius: 16px;
  box-shadow:
    0 0 0 1px rgba(0, 180, 220, 0.08),
    0 20px 60px rgba(0, 0, 0, 0.6),
    inset 0 1px 0 rgba(255, 255, 255, 0.06);
  backdrop-filter: blur(20px);
  animation: fadeUp 0.5s ease both;
}

@keyframes fadeUp {
  from { opacity: 0; transform: translateY(20px); }
  to   { opacity: 1; transform: translateY(0); }
}

/* 卡片顶部高光边 */
.login-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 20%;
  right: 20%;
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(0, 200, 255, 0.5), transparent);
  border-radius: 50%;
}

/* ── 品牌区 ── */
.brand-area {
  text-align: center;
  margin-bottom: 28px;
}

.brand-icon {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 56px;
  height: 56px;
  margin-bottom: 16px;
}

.icon-hex {
  position: absolute;
  font-size: 56px;
  color: rgba(0, 180, 220, 0.25);
  line-height: 1;
}

.icon-inner {
  position: relative;
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 1px;
  color: #00c8ff;
}

.brand-title {
  margin: 0 0 6px 0;
  font-size: 22px;
  font-weight: 700;
  color: #e8f4ff;
  letter-spacing: 1.5px;
}

.brand-sub {
  margin: 0;
  font-size: 12px;
  color: rgba(150, 200, 230, 0.6);
  letter-spacing: 0.5px;
}

/* ── 分割线 ── */
.divider {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 24px;
}

.divider-line {
  flex: 1;
  height: 1px;
  background: rgba(0, 180, 220, 0.15);
}

.divider-text {
  font-size: 11px;
  color: rgba(0, 180, 220, 0.5);
  letter-spacing: 2px;
  white-space: nowrap;
}

/* ── 表单 ── */
.login-form {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.form-item {
  margin-bottom: 14px !important;
}

:deep(.el-input__wrapper) {
  background-color: rgba(20, 40, 65, 0.8);
  box-shadow: 0 0 0 1px rgba(0, 180, 220, 0.25) inset !important;
  border-radius: 8px;
  transition: box-shadow 0.2s;
}

:deep(.el-input__wrapper:hover) {
  box-shadow: 0 0 0 1px rgba(0, 180, 220, 0.4) inset !important;
}

:deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 1px rgba(0, 200, 255, 0.7) inset, 0 0 12px rgba(0, 200, 255, 0.15) !important;
}

:deep(.el-input__inner) {
  color: #c8e6f7;
  font-size: 14px;
}

:deep(.el-input__inner::placeholder) {
  color: rgba(100, 150, 180, 0.5);
}

:deep(.el-input__prefix-icon) {
  color: rgba(0, 180, 220, 0.5);
}

.login-btn {
  width: 100%;
  height: 46px;
  background: linear-gradient(135deg, #006fa8, #00a0cc);
  border: none;
  border-radius: 8px;
  font-size: 15px;
  font-weight: 600;
  letter-spacing: 2px;
  color: #fff;
  margin-top: 6px;
  transition: all 0.25s;
  box-shadow: 0 4px 20px rgba(0, 160, 200, 0.3);
}

.login-btn:hover {
  background: linear-gradient(135deg, #0082c8, #00b8e8);
  box-shadow: 0 6px 24px rgba(0, 180, 220, 0.45);
  transform: translateY(-1px);
}

.login-btn:active {
  transform: translateY(0);
}

/* ── 底部提示 ── */
.footer-tip {
  margin: 20px 0 0;
  text-align: center;
  font-size: 11px;
  color: rgba(100, 140, 160, 0.5);
  letter-spacing: 0.5px;
}
</style>