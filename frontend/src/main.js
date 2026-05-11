import { createApp } from 'vue'
import App from './App.vue'
import router from './router'

// 1. 引入Element Plus核心组件库
import ElementPlus from 'element-plus'
// 2. 引入Element Plus全局样式文件
import 'element-plus/dist/index.css'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'

const app = createApp(App)
for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
    app.component(key, component)
}

app.use(router)
// 3. 将Element Plus作为插件挂载到全局Vue实例上
app.use(ElementPlus)

app.mount('#app')