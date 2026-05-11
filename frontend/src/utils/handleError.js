import { ElMessage } from 'element-plus'

/**
 * 统一前端错误处理
 * - 已被 Axios 拦截器处理过的 401 错误不再重复弹窗
 * - 提取后端 detail 字段作为错误消息
 * - 对于静默模式只打印 console.error
 */
export function handleError(error, { silent = false, message = '' } = {}) {
  // 401 已由 request.js 拦截器处理，跳过
  if (error?.response?.status === 401) return

  const detail = error?.response?.data?.detail || error?.message || ''
  const msg = message || detail || '操作失败'

  if (silent) {
    console.error(`[Error] ${msg}`, error)
  } else {
    ElMessage.error({ message: msg, duration: 5000, showClose: true })
  }
}
