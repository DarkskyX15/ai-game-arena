import { createApp } from 'vue';
import { createPinia } from 'pinia';
import App from './App.vue';
import { hljsVuePlugin } from '@/utils/highlight';
import { initHighlightTheme } from '@/utils/theme-loader';
import './styles/variables.css';
import './styles/variables-light.css';
import './styles/scrollbar.css';

const app = createApp(App);
const pinia = createPinia();

app.use(pinia);
app.use(hljsVuePlugin);
app.mount('#app');

// 初始化默认主题（动态加载）
initHighlightTheme('atom-one-dark').catch(console.error);
