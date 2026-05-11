import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from "../router/index.js";


const request = axios.create({
    baseURL: '/api/v1',
    timeout: 120000
})

// 请求拦截器：注入Bearer Token
request.interceptors.request.use(
  config => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers['Authorization'] = `Bearer ${token}`
    }
    return config
  },
  error => Promise.reject(error)
)

// 响应拦截器：处理401鉴权失败
request.interceptors.response.use(
  response => response.data,
  error => {
    if (error.response && error.response.status === 401) {
      ElMessage.error('身份凭证已过期，请重新建立连接')
      localStorage.clear()
      router.push('/login')
    } else {
      ElMessage.error(error.response?.data?.detail || '服务端异常')
    }
    return Promise.reject(error)
  }
)

export default request