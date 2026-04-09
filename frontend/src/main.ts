import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import { pinia } from './stores'
import { setupElementPlus } from './plugins/element-plus'
import i18n from './i18n'
import './style.css'

const app = createApp(App)

app.use(pinia)
app.use(router)
app.use(i18n)
setupElementPlus(app)

app.mount('#app')
