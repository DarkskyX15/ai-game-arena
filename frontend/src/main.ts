import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import { pinia } from './stores'
import { setupElementPlus } from './plugins/element-plus'
import './style.css'

const app = createApp(App)

app.use(pinia)
app.use(router)
setupElementPlus(app)

app.mount('#app')
