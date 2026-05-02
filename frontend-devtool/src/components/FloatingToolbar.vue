<template>
  <div class="floating-toolbar">
    <!-- 主容器 -->
    <div class="toolbar-container" :class="{ collapsed: !isExpanded }">
      <!-- 内容区域 -->
      <div class="toolbar-content">
        <!-- WebSocket 连接状态 -->
        <button
          class="toolbar-btn ws-btn"
          :class="wsStatusClass"
          @click="toggleWSConnection()"
          :title="wsButtonTitle"
        >
          {{ wsButtonText }}
        </button>

        <div class="divider"></div>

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
    <div class="badge-container">
      <span v-if="modeLabel" class="badge badge--mode" :class="{ dimmed: !isExpanded }">{{ modeLabel }}</span>
      <span class="badge badge--version" :class="{ dimmed: !isExpanded }">v{{ version }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue';
import { useUIStore } from '@/stores/ui';
import { useThemeStore } from '@/stores/theme';
import { useWebSocketStore } from '@/stores/websocket';
import { DEVTOOL_VERSION } from '@/config/api';

const uiStore = useUIStore();
const themeStore = useThemeStore();
const wsStore = useWebSocketStore();

const version = DEVTOOL_VERSION;

const modeLabel = computed(() => {
  const cfg = wsStore.serverConfig;
  if (!cfg) return null;
  return cfg.load_js ? 'Build' : 'HMR';
});

// 根据服务器配置动态更新浏览器标签页标题
watch(
  () => wsStore.serverConfig,
  (cfg) => {
    if (cfg && cfg.game_type) {
      const mode = cfg.load_js ? 'Build' : 'HMR';
      document.title = `AIGA DevTool - ${cfg.game_type} [${mode}]`;
    } else {
      document.title = 'AIGA DevTool';
    }
  },
  { immediate: true }
);

const isExpanded = ref(false);

// WebSocket 状态样式
const wsStatusClass = computed(() => ({
  'ws-connected': wsStore.isConnected,
  'ws-connecting': wsStore.isConnecting,
  'ws-error': wsStore.hasError,
  'ws-disconnected': !wsStore.isConnected && !wsStore.isConnecting && !wsStore.hasError,
}));

// WebSocket 按钮文字
const wsButtonText = computed(() => {
  if (wsStore.isConnected) return 'C';
  if (wsStore.isConnecting) return '...';
  return 'X';
});

// WebSocket 按钮标题
const wsButtonTitle = computed(() => {
  if (wsStore.isConnected) return 'WS 已连接，点击断开';
  if (wsStore.isConnecting) return 'WS 连接中...';
  if (wsStore.hasError) return `WS 错误: ${wsStore.lastError}，点击重连`;
  return 'WS 未连接，点击连接';
});

function toggleExpanded() {
  isExpanded.value = !isExpanded.value;
}

function togglePanelContent() {
  const newPanel = uiStore.activePanel === 'renderer' ? 'visualizer' : 'renderer';
  uiStore.switchPanel(newPanel);
}

function toggleWSConnection() {
  if (wsStore.isConnected) {
    wsStore.disconnect();
  } else {
    wsStore.connect();
  }
}

// 组件挂载时自动连接
onMounted(() => {
  wsStore.connect();
});

// 组件卸载时断开连接
onUnmounted(() => {
  wsStore.disconnect();
});
</script>

<style scoped>
.floating-toolbar {
  pointer-events: none;
  position: fixed;
  bottom: var(--space-xl);
  left: var(--space-xl);
  z-index: 128;
  display: flex;
  align-items: flex-end;
}

/* 主容器 */
.toolbar-container {
  pointer-events: auto;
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

/* 徽章容器 - 纵向排列版本号和模式标签 */
.badge-container {
  pointer-events: none;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--space-xs);
  margin-left: var(--space-sm);
}

.badge {
  pointer-events: none;
  font-family: 'Courier New', Courier, monospace;
  font-weight: var(--font-weight-bold);
  color: var(--color-text-primary);
  user-select: none;
  border-radius: var(--radius-sm);
  padding: 0 var(--space-sm);
  transition:
    background-color var(--duration-fast) var(--ease-default),
    opacity var(--duration-fast) var(--ease-default),
    color var(--duration-fast) var(--ease-default);
}

.badge--version {
  font-size: var(--font-size-lg);
  background-color: var(--color-primary-hover);
}

.badge--mode {
  font-size: var(--font-size-sm);
  background-color: var(--color-success);
}

.badge.dimmed {
  opacity: 0.3;
  color: var(--color-text-muted);
  background-color: transparent;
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

/* WebSocket 状态按钮 */
.ws-btn {
  font-weight: var(--font-weight-bold);
  transition: background-color var(--duration-fast), border-color var(--duration-fast), color var(--duration-fast);
}

.ws-connected {
  background-color: var(--color-success, #52c41a) !important;
  border-color: var(--color-success, #52c41a) !important;
  color: #fff !important;
}

.ws-connecting {
  background-color: var(--color-warning, #faad14) !important;
  border-color: var(--color-warning, #faad14) !important;
  color: #fff !important;
  animation: pulse 1s infinite;
}

.ws-error {
  background-color: var(--color-error, #f5222d) !important;
  border-color: var(--color-error, #f5222d) !important;
  color: #fff !important;
}

.ws-disconnected {
  background-color: var(--color-secondary, #8b949e) !important;
  border-color: var(--color-secondary, #8b949e) !important;
  color: #fff !important;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.6; }
}
</style>
