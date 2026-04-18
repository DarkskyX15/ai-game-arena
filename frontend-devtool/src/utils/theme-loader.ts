import type { HighlightTheme } from '@/stores/theme';

// 静态导入两种主题的 CSS URL
//@ts-ignore
import AtomOneDarkUrl from 'highlight.js/styles/atom-one-dark.min.css?url';
//@ts-ignore
import AtomOneLightUrl from 'highlight.js/styles/atom-one-light.min.css?url';

// 主题 CSS URL 映射
const themeUrlMap: Record<HighlightTheme, string> = {
  'atom-one-dark': AtomOneDarkUrl,
  'atom-one-light': AtomOneLightUrl,
};

let currentLinkElement: HTMLLinkElement | null = null;

/**
 * 动态加载 highlight.js 主题 CSS 文件
 * 使用静态导入的 URL，Vite 会正确处理为单独的资源文件
 */
export async function loadHighlightTheme(theme: HighlightTheme): Promise<void> {
  // 移除旧主题
  if (currentLinkElement) {
    currentLinkElement.remove();
    currentLinkElement = null;
  }

  // 获取主题 URL
  const cssUrl = themeUrlMap[theme];
  if (!cssUrl) {
    throw new Error(`Unknown theme: ${theme}`);
  }

  // 创建 link 元素加载 CSS
  const link = document.createElement('link');
  link.id = 'hljs-theme';
  link.rel = 'stylesheet';
  link.href = cssUrl;

  // 等待 CSS 加载完成
  await new Promise<void>((resolve, reject) => {
    link.onload = () => resolve();
    link.onerror = () => reject(new Error(`Failed to load theme: ${theme}`));
    document.head.appendChild(link);
  });

  currentLinkElement = link;
}

/**
 * 初始化主题（加载默认主题）
 */
export async function initHighlightTheme(theme: HighlightTheme): Promise<void> {
  await loadHighlightTheme(theme);
}
