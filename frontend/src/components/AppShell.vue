<template>
  <div class="app-shell" :class="{ 'no-sidebar': hideSidebar }" :style="shellStyle">
    <aside v-if="!hideSidebar" class="shell-sidebar">
      <div class="shell-brand">
        <div class="brand-mark">IV</div>
        <div>
          <div class="brand-title">Industrial Vision OS</div>
          <div class="brand-sub">智能质检平台</div>
        </div>
      </div>

      <nav v-if="!hideNav && !slots.sidebar" class="shell-nav">
        <button
          v-for="item in navItems"
          :key="item.path"
          type="button"
          class="nav-item"
          :class="{ active: activePath === item.path }"
          @click="go(item.path)"
        >
          <el-icon class="nav-icon"><component :is="item.icon" /></el-icon>
          <span>{{ item.label }}</span>
        </button>
      </nav>

      <div v-else-if="slots.sidebar" class="shell-sidebar-slot">
        <slot name="sidebar" />
      </div>

      <div class="shell-side-footer">
        <button type="button" class="theme-toggle" @click="toggleTheme">
          <el-icon class="theme-icon">
            <Sunny v-if="!isDark" />
            <Moon v-else />
          </el-icon>
          <div class="theme-copy">
            <span class="footer-label">主题模式</span>
            <strong>{{ isDark ? '暗黑模式' : '浅色模式' }}</strong>
          </div>
        </button>
      </div>
    </aside>

    <div class="shell-main">
      <header class="shell-header">
        <div class="header-primary">
          <div v-if="hideSidebar" class="header-brand-badge">
            <div class="brand-mark small">IV</div>
            <div>
              <div class="brand-title">Industrial Vision OS</div>
              <div class="brand-sub">智能质检平台</div>
            </div>
          </div>
          <div>
            <div class="header-kicker">工业 CT 缺陷平台</div>
            <h1 class="header-title">{{ pageTitle }}</h1>
          </div>
        </div>
        <div class="header-actions">
          <button v-if="hideSidebar" type="button" class="header-theme-toggle" @click="toggleTheme">
            <el-icon>
              <Sunny v-if="!isDark" />
              <Moon v-else />
            </el-icon>
            <span>{{ isDark ? '暗黑模式' : '浅色模式' }}</span>
          </button>
          <div class="status-chip">
            <span class="status-dot"></span>
            <span>系统在线</span>
          </div>
          <div class="user-chip">
            <el-tag size="small" :type="tagType">{{ roleLabel }}</el-tag>
            <span class="user-name">{{ currentUsername }}</span>
          </div>
          <el-button text class="logout-btn" @click="handleLogout">
            <el-icon><SwitchButton /></el-icon>
            退出
          </el-button>
        </div>
      </header>

      <main class="shell-content">
        <slot />
      </main>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, onMounted, useSlots } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuth } from '../composables/useAuth.js'

const props = defineProps({
  pageTitle: { type: String, required: true },
  hideNav: { type: Boolean, default: false },
  hideSidebar: { type: Boolean, default: false },
  sidebarWidth: { type: String, default: null },
})

const slots = useSlots()
const route = useRoute()
const router = useRouter()
const { currentUsername, currentRole, roleLabel, handleLogout } = useAuth()

const navItems = [
  { path: '/workspace', label: '标注工作台', icon: 'EditPen', roles: ['operator'] },
  { path: '/auditor', label: '审计与训练', icon: 'DataAnalysis', roles: ['auditor'] },
  { path: '/admin', label: '系统大盘', icon: 'Monitor', roles: ['admin'] },
].filter(item => item.roles.includes(currentRole.value))

const activePath = computed(() => route.path)
const tagType = computed(() => ({ admin: 'danger', auditor: 'warning', operator: 'primary' }[currentRole.value] || 'info'))
const shellStyle = computed(() => props.sidebarWidth ? { '--app-sidebar-width': props.sidebarWidth } : undefined)
const theme = ref(localStorage.getItem('theme') || 'light')
const isDark = computed(() => theme.value === 'dark')

const applyTheme = (nextTheme) => {
  theme.value = nextTheme
  document.documentElement.setAttribute('data-theme', nextTheme)
  localStorage.setItem('theme', nextTheme)
}

const toggleTheme = () => {
  applyTheme(isDark.value ? 'light' : 'dark')
}

onMounted(() => {
  applyTheme(theme.value)
})

const go = (path) => {
  if (route.path !== path) router.push(path)
}
</script>

<style scoped>
.app-shell {
  display: grid;
  grid-template-columns: var(--app-sidebar-width) minmax(0, 1fr);
  height: 100vh;
  min-height: 100vh;
  overflow: hidden;
  background: transparent;
}

.app-shell.no-sidebar {
  grid-template-columns: minmax(0, 1fr);
}

.shell-sidebar {
  display: flex;
  flex-direction: column;
  gap: 28px;
  padding: 24px 18px 20px;
  background: var(--app-sidebar-surface);
  border-right: 1px solid var(--app-border);
  backdrop-filter: blur(16px);
  height: 100vh;
  overflow: hidden;
}

.shell-brand {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 8px 10px;
}

.brand-mark {
  width: 46px;
  height: 46px;
  display: grid;
  place-items: center;
  border-radius: 16px;
  background: linear-gradient(135deg, var(--app-primary), #6ea8ff);
  color: #fff;
  font-weight: 800;
  letter-spacing: 1px;
  box-shadow: var(--app-shadow-sm);
}

.brand-title {
  font-size: 15px;
  font-weight: 700;
  color: var(--app-text);
}

.brand-sub {
  margin-top: 4px;
  font-size: 12px;
  color: var(--app-text-soft);
}

.shell-nav {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.shell-sidebar-slot {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  border: 0;
  border-radius: 14px;
  background: transparent;
  color: var(--app-text-soft);
  padding: 14px 16px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.nav-item:hover {
  background: var(--app-primary-soft);
  color: var(--app-primary);
}

.nav-item.active {
  background: linear-gradient(135deg, #edf4ff, #e8f2ff);
  color: var(--app-primary);
  box-shadow: inset 0 0 0 1px rgba(59, 130, 246, 0.12);
}

.nav-icon {
  font-size: 18px;
}

.shell-side-footer {
  margin-top: auto;
}

.theme-toggle {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 16px;
  border: 1px solid var(--app-border);
  border-radius: 16px;
  background: var(--app-surface-muted);
  color: var(--app-text-soft);
  cursor: pointer;
  transition: all 0.2s ease;
}

.theme-toggle:hover {
  border-color: var(--app-border-strong);
  background: var(--app-surface-strong);
}

.header-theme-toggle {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  border: 1px solid var(--app-border);
  border-radius: 14px;
  background: var(--app-chip-surface);
  color: var(--app-text-soft);
  cursor: pointer;
  transition: all 0.2s ease;
}

.header-theme-toggle:hover {
  border-color: var(--app-border-strong);
  background: var(--app-surface-strong);
}

.theme-icon {
  font-size: 18px;
  color: var(--app-primary);
}

.theme-copy {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
}

.theme-copy strong {
  color: var(--app-text);
}

.shell-main {
  min-width: 0;
  min-height: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.shell-header {
  min-height: var(--app-header-height);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 18px 28px 12px;
}

.header-primary {
  display: flex;
  align-items: center;
  gap: 18px;
}

.header-brand-badge {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 14px;
  border-radius: 16px;
  border: 1px solid var(--app-border);
  background: var(--app-chip-surface);
}

.brand-mark.small {
  width: 38px;
  height: 38px;
  border-radius: 14px;
  font-size: 13px;
}

.header-kicker {
  font-size: 12px;
  color: var(--app-text-faint);
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.header-title {
  margin: 6px 0 0;
  font-size: 28px;
  line-height: 1.1;
  color: var(--app-text);
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.status-chip,
.user-chip {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  border-radius: 14px;
  border: 1px solid var(--app-border);
  background: var(--app-chip-surface);
  color: var(--app-text-soft);
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--app-success);
  box-shadow: 0 0 0 6px rgba(34, 197, 94, 0.12);
}

.user-name {
  font-weight: 600;
  color: var(--app-text);
}

.logout-btn {
  color: var(--app-text-soft);
}

.shell-content {
  flex: 1;
  min-height: 0;
  padding: 8px 28px 28px;
  overflow: hidden;
}
</style>
