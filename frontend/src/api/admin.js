import request from './request.js'

/**
 * 获取所有用户列表（仅 admin）
 */
export function listUsers() {
  return request({ url: '/admin/users', method: 'get' })
}

/**
 * 管理员创建新用户
 */
export function createUser(data) {
  return request({ url: '/admin/users', method: 'post', data })
}

/**
 * 更新用户（角色 / 状态 / 密码）
 */
export function updateUser(userId, data) {
  return request({ url: `/admin/users/${userId}`, method: 'patch', data })
}

/**
 * 删除用户
 */
export function deleteUser(userId) {
  return request({ url: `/admin/users/${userId}`, method: 'delete' })
}

/**
 * 获取全链路操作日志（仅 admin）
 */
export function getOperationLogs(limit = 100, offset = 0) {
  return request({ url: `/admin/logs?limit=${limit}&offset=${offset}`, method: 'get' })
}

