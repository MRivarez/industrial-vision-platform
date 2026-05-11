import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    host: '0.0.0.0',   // 监听所有网卡，局域网可访问
    port: 3000,
    open: false,       // 服务器模式下不自动弹窗；本地开发可改回true
    proxy: {
      // 所有/api请求由Vite服务端转发给FastAPI，客户端无需直连后端
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        secure: false,
      }
    }
  }
})