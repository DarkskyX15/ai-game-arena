<template>
  <div class="floating-toolbar">
    <!-- 主容器 -->
    <div class="toolbar-container" :class="{ collapsed: !isExpanded }">
      <!-- 内容区域 -->
      <div class="toolbar-content">
        <!-- 切换左侧面板内容 (R/V) -->
        <button
          class="toolbar-btn panel-btn"
          @click="togglePanelContent()"
          :title="uiStore.activePanel === 'renderer' ? '切换到 Visualizer' : '切换到 Renderer'"
        >
          {{ uiStore.activePanel === 'renderer' ? 'R' : 'V' }}
        </button>

        <div class="divider"></div>

        <!-- 切换右侧面板展开 -->
        <button
          class="toolbar-btn"
          :class="{ active: uiStore.rightExpanded }"
          @click="uiStore.toggleRight()"
          title="切换右侧面板"
        >
          P
        </button>

        <div class="divider"></div>

        <!-- 切换颜色模式 -->
        <button
          class="toolbar-btn theme-btn"
          @click="themeStore.toggleMode()"
          :title="themeStore.isDarkMode ? '切换到日间模式' : '切换到夜间模式'"
        >
          {{ themeStore.isDarkMode ? 'N' : 'D' }}
        </button>
      </div>

      <!-- 展开/收起按钮 -->
      <button class="toggle-btn" @click="toggleExpanded" :title="isExpanded ? '收起' : '展开'">
        <span class="toggle-icon" :class="{ rotated: !isExpanded }">&lt;</span>
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import { useUIStore } from '@/stores/ui';
import { useThemeStore } from '@/stores/theme';

const uiStore = useUIStore();
const themeStore = useThemeStore();

const isExpanded = ref(true);

function toggleExpanded() {
  isExpanded.value = !isExpanded.value;
}

function togglePanelContent() {
  const newPanel = uiStore.activePanel === 'renderer' ? 'visualizer' : 'renderer';
  uiStore.switchPanel(newPanel);
}
</script>

<style scoped>
.floating-toolbar {
  position: fixed;
  bottom: var(--space-xl);
  left: var(--space-xl);
  z-index: 128;
}

/* 主容器 */
.toolbar-container {
  display: flex;
  align-items: center;
  background-color: var(--color-bg-panel);
  border: 1px solid var(--color-border-accent);
  border-radius: var(--radius-lg);
  overflow: hidden;
}

/* 内容区域 - 使用 max-width 实现平滑动画 */
.toolbar-content {
  display: flex;
  align-items: center;
  gap: var(--space-md);
  padding: 0 var(--space-lg);
  max-width: 200px;
  opacity: 1;
  transition: max-width var(--duration-normal) var(--ease-default), 
              opacity var(--duration-fast) var(--ease-default), 
              padding var(--duration-normal) var(--ease-default);
  white-space: nowrap;
  overflow: hidden;
}

/* 收起状态 */
.toolbar-container.collapsed .toolbar-content {
  max-width: 0;
  padding: 0;
  opacity: 0;
}

/* 展开/收起按钮 */
.toggle-btn {
  width: 36px;
  height: 40px;
  border: none;
  border-left: 1px solid var(--color-border-accent);
  background-color: var(--color-bg-panel);
  color: var(--color-text-primary);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background-color var(--duration-fast);
  flex-shrink: 0;
}

.toggle-btn:hover {
  background-color: var(--color-secondary-hover);
}

.toggle-icon {
  font-size: var(--font-size-sm);
  transition: transform var(--duration-normal) var(--ease-default);
  display: inline-block;
}

.toggle-icon.rotated {
  transform: rotate(180deg);
}

/* 分隔线 */
.divider {
  width: 1px;
  height: 20px;
  background-color: var(--color-border-accent);
}

/* 工具栏按钮 - 扁平风格 */
.toolbar-btn {
  width: 32px;
  height: 32px;
  border: 1px solid var(--color-border-accent);
  background-color: transparent;
  color: var(--color-text-primary);
  cursor: pointer;
  font-size: var(--font-size-sm);
  font-weight: var(--font-weight-normal);
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background-color var(--duration-fast), border-color var(--duration-fast);
  border-radius: var(--radius-md);
}

.toolbar-btn:hover {
  background-color: var(--color-secondary-hover);
}

.toolbar-btn.active {
  background-color: var(--color-primary);
  border-color: var(--color-primary);
}

.panel-btn {
  font-weight: var(--font-weight-bold);
}

.theme-btn {
  font-weight: var(--font-weight-bold);
}
</style>
