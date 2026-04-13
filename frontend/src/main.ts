import { createApp } from 'vue'
import * as Vue from 'vue'
import App from './App.vue'
import router from './router'
import { pinia } from './stores'
import { setupElementPlus } from './plugins/element-plus'
import i18n from './i18n'
import './style.css'

// 将 Vue 暴露到全局，供游戏模块 Visualizer 使用
;(window as any).Vue = Vue

const app = createApp(App)

app.use(pinia)
app.use(router)
app.use(i18n)
setupElementPlus(app)

app.mount('#app')
