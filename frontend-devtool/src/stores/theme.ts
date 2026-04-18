import { defineStore } from 'pinia';
import { ref, computed } from 'vue';
import { loadHighlightTheme } from '@/utils/theme-loader';

export type HighlightTheme = 'atom-one-dark' | 'atom-one-light';

interface ThemeOption {
  name: HighlightTheme;
  label: string;
}

export const useThemeStore = defineStore('theme', () => {
  // 当前代码高亮主题（默认夜间模式）
  const currentTheme = ref<HighlightTheme>('atom-one-dark');

  // 当前颜色模式（dark/light）
  const colorMode = ref<'dark' | 'light'>('dark');

  // 可用主题列表：仅夜间和日间两种模式
  const availableThemes = ref<ThemeOption[]>([
    { name: 'atom-one-dark', label: '夜间模式' },
    { name: 'atom-one-light', label: '日间模式' },
  ]);

  // 当前主题类名
  const themeClass = computed(() => `hljs-theme-${currentTheme.value}`);

  // 是否为夜间模式
  const isDarkMode = computed(() => colorMode.value === 'dark');

  // 切换代码高亮主题
  async function setTheme(theme: HighlightTheme) {
    await loadHighlightTheme(theme);
    currentTheme.value = theme;
  }

  // 设置颜色模式（同时更新代码高亮主题）
  async function setColorMode(mode: 'dark' | 'light') {
    colorMode.value = mode;

    // 更新 HTML data-theme 属性
    if (mode === 'light') {
      document.documentElement.setAttribute('data-theme', 'light');
    } else {
      document.documentElement.removeAttribute('data-theme');
    }

    // 同步更新代码高亮主题
    const highlightTheme = mode === 'dark' ? 'atom-one-dark' : 'atom-one-light';
    await setTheme(highlightTheme);
  }

  // 切换夜间/日间模式
  async function toggleMode() {
    const newMode = isDarkMode.value ? 'light' : 'dark';
    await setColorMode(newMode);
  }

  return {
    currentTheme,
    colorMode,
    availableThemes,
    themeClass,
    isDarkMode,
    setTheme,
    setColorMode,
    toggleMode,
  };
});
