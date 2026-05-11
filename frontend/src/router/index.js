import { createRouter, createWebHistory } from 'vue-router'
import Login from '../views/Login.vue'
import Workspace from '../views/Workspace.vue'
import AuditorDashboard from '../views/AuditorDashboard.vue'
import AdminPanel from '../views/AdminPanel.vue'

const routes = [
  { path: '/', redirect: '/login' },
  { path: '/login', component: Login },
  {
    path: '/workspace',
    component: Workspace,
    meta: { requiresAuth: true, roles: ['operator'] }
  },
  {
    path: '/auditor',
    component: AuditorDashboard,
    meta: { requiresAuth: true, roles: ['auditor'] }
  },
  {
    path: '/admin',
    component: AdminPanel,
    meta: { requiresAuth: true, roles: ['admin'] }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

/**
 * 根据角色获取默认首页路径
 */
function getDefaultPath(role) {
  if (role === 'auditor') return '/auditor'
  if (role === 'admin') return '/admin'
  return '/workspace'  // operator 或未知角色
}

// 路由拦截器：没有 Token 踢回登录页，角色不符禁止跨界
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  const role = localStorage.getItem('role')
  const defaultPath = getDefaultPath(role)

  // 1. 未登录，访问受保护页面 → 强制登录
  if (to.meta.requiresAuth && !token) {
    return next('/login')
  }

  // 2. 已登录，再访问登录页 → 重定向到角色首页
  if (to.path === '/login' && token) {
    return next(defaultPath)
  }

  // 3. 已登录，但角色无权访问目标路由 → 重定向到角色首页（避免循环）
  if (to.meta.roles && !to.meta.roles.includes(role) && to.path !== defaultPath) {
    return next(defaultPath)
  }

  // 一切合法，顺利通行
  next()
})

export default router