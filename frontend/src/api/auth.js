import request from './request.js'

/**
 * 用户登录，返回 JWT Token
 * 使用 OAuth2 FormData 格式，与后端 OAuth2PasswordRequestForm 对接
 */
export function login(username, password) {
  const formData = new FormData()
  formData.append('username', username)
  formData.append('password', password)
  return request({ url: '/auth/login', method: 'post', data: formData })
}

/**
 * 获取当前登录用户信息，用于 Token 有效性验证
 */
export function getCurrentUser() {
  return request({ url: '/auth/me', method: 'get' })
}
