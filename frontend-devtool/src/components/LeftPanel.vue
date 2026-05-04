<template>
  <div class="left-panel-container">
    <!-- 顶部标签页栏 -->
    <Transition :name="tabTransitionName" mode="out-in">
      <div class="tab-bar" :key="uiStore.activePanel">
        <!-- Renderer 标签页 -->
        <template v-if="uiStore.activePanel === 'renderer'">
          <div
            v-for="tab in rendererStore.instances"
            :key="tab.id"
            class="tab-item"
            :class="{ active: rendererStore.activeInstanceId === tab.id }"
            @click="rendererStore.switchToInstance(tab.id)"
          >
            <span class="tab-label">{{ tab.nickname }}</span>
            <span
              class="tab-close"
              @click.stop="removeRendererTab(tab.id)"
            >×</span>
          </div>
          <button class="tab-add" @click="addRendererTab" title="添加 Renderer">+</button>
        </template>

        <!-- Visualizer 标签页 -->
        <template v-else>
          <div
            v-for="tab in visualizerStore.instances"
            :key="tab.id"
            class="tab-item"
            :class="{ active: visualizerStore.activeInstanceId === tab.id }"
            @click="visualizerStore.switchToInstance(tab.id)"
          >
            <span class="tab-label">{{ tab.nickname }}</span>
            <span
              class="tab-close"
              @click.stop="removeVisualizerTab(tab.id)"
            >×</span>
          </div>
          <button class="tab-add" @click="addVisualizerTab" title="添加 Visualizer">+</button>
        </template>
      </div>
    </Transition>

    <!-- 面板内容 - KeepAlive + component :is 确保跨面板切换不销毁 -->
    <div class="panel-content-wrapper">
      <Transition :name="transitionName" mode="out-in">
        <KeepAlive :include="keepAliveInclude">
          <component
            :is="currentViewComponent"
            :key="currentViewKey"
            :instance-id="currentInstanceId"
            :panel="uiStore.activePanel"
          />
        </KeepAlive>
      </Transition>
    </div>

    <!-- Renderer 创建对话框 -->
    <Teleport to="body">
      <Transition name="dialog-fade">
        <div v-if="showRendererDialog" class="dialog-overlay">
          <div class="dialog-box">
            <div class="dialog-header">创建 Renderer</div>
            <div class="dialog-body">
              <div class="form-group">
                <label class="form-label">昵称</label>
                <input
                  v-model="rendererNicknameInput"
                  type="text"
                  class="form-input"
                  placeholder="输入 Renderer 昵称"
                  @keyup.enter="confirmAddRenderer"
                />
              </div>
            </div>
            <div class="dialog-footer">
              <button class="dialog-btn cancel" @click="cancelAddRenderer">取消</button>
              <button class="dialog-btn confirm" @click="confirmAddRenderer">确认</button>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>

    <!-- Visualizer 创建对话框 -->
    <Teleport to="body">
      <Transition name="dialog-fade">
        <div v-if="showVisualizerDialog" class="dialog-overlay">
          <div class="dialog-box">
            <div class="dialog-header">创建 Visualizer</div>
            <div class="dialog-body">
              <div class="form-group">
                <label class="form-label">昵称</label>
                <input
                  v-model="visualizerNicknameInput"
                  type="text"
                  class="form-input"
                  placeholder="输入 Visualizer 昵称"
                />
              </div>
              <div class="form-group">
                <label class="form-label">模式</label>
                <div class="mode-options">
                  <div
                    class="mode-option"
                    :class="{ active: selectedVisualizerMode === 'player' }"
                    @click="selectedVisualizerMode = 'player'"
                  >
                    <div class="mode-label">Player</div>
                    <div class="mode-desc">作为玩家连接到游戏，可进行操作</div>
                  </div>
                  <div
                    class="mode-option"
                    :class="{ active: selectedVisualizerMode === 'viewer' }"
                    @click="selectedVisualizerMode = 'viewer'"
                  >
                    <div class="mode-label">Viewer</div>
                    <div class="mode-desc">作为观众连接到游戏，仅观看不可操作</div>
                  </div>
                </div>
              </div>
            </div>
            <div class="dialog-footer">
              <button class="dialog-btn cancel" @click="cancelAddVisualizer">取消</button>
              <button class="dialog-btn confirm" @click="confirmAddVisualizer">确认</button>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue';
import { useUIStore } from '@/stores/ui';
import { useRendererTabsStore } from '@/stores/rendererTabs';
import { useVisualizerTabsStore } from '@/stores/visualizerTabs';
import { useWebSocketStore } from '@/stores/websocket';
import RendererView from './RendererView.vue';
import VisualizerView from './VisualizerView.vue';
import EmptyPlaceholder from './EmptyPlaceholder.vue';

const uiStore = useUIStore();
const rendererStore = useRendererTabsStore();
const visualizerStore = useVisualizerTabsStore();
const wsStore = useWebSocketStore();

// 计算面板内容过渡动画类名
// 跨面板切换：垂直方向 slide-up / slide-down
// 同面板切换标签：水平方向 slide-left / slide-right
const prevViewKey = ref('')
const transitionName = ref('slide-up')

// 计算标签页栏过渡动画类名（使用淡入淡出效果）
const tabTransitionName = computed(() => {
  return uiStore.activePanel === 'renderer' ? 'tab-fade-left' : 'tab-fade-right';
});

// component :is 动态组件
const currentViewComponent = computed(() => {
  if (uiStore.activePanel === 'renderer') {
    return rendererStore.activeInstance ? RendererView : EmptyPlaceholder;
  }
  return visualizerStore.activeInstance ? VisualizerView : EmptyPlaceholder;
});

const currentViewKey = computed(() => {
  if (uiStore.activePanel === 'renderer') {
    return rendererStore.activeInstanceId || 'renderer-empty';
  }
  return visualizerStore.activeInstanceId || 'visualizer-empty';
});

const currentInstanceId = computed(() => {
  return uiStore.activePanel === 'renderer'
    ? rendererStore.activeInstanceId
    : visualizerStore.activeInstanceId;
});

// KeepAlive 动态缓存列表：仅保留仍有活跃实例的组件类型
// 当某类型的实例全部移除后，对应组件名从 include 中移除，
// KeepAlive 自动销毁其缓存 → 触发 onUnmounted（作为安全兜底）
const keepAliveInclude = computed(() => {
  const names: string[] = ['EmptyPlaceholder'];
  if (rendererStore.hasInstances) names.push('RendererView');
  if (visualizerStore.hasInstances) names.push('VisualizerView');
  return names;
});

watch(currentViewKey, (newKey, oldKey) => {
  if (!oldKey) {
    prevViewKey.value = newKey
    return
  }
  const newType = newKey.startsWith('renderer-') ? 'renderer' : 'visualizer'
  const oldType = oldKey.startsWith('renderer-') ? 'renderer' : 'visualizer'

  if (newType !== oldType) {
    transitionName.value = newType === 'renderer' ? 'slide-up' : 'slide-down'
  } else {
    const instances = newType === 'renderer' ? rendererStore.instances : visualizerStore.instances
    const oldIdx = instances.findIndex(i => i.id === oldKey)
    const newIdx = instances.findIndex(i => i.id === newKey)
    transitionName.value = newIdx > oldIdx ? 'slide-left' : 'slide-right'
  }
  prevViewKey.value = newKey
})

// 计数器
let rendererCounter = 0;
let visualizerPlayerCounter = 0;
let visualizerViewerCounter = 0;

// 生成 Renderer ID (a_ 前缀)
function generateRendererId(): string {
  rendererCounter++;
  return `a_${Date.now().toString(36)}${rendererCounter}`;
}

// 生成 Visualizer ID (p_ 或 v_ 前缀)
function generateVisualizerId(mode: 'player' | 'viewer'): string {
  if (mode === 'player') {
    visualizerPlayerCounter++;
    return `p_${Date.now().toString(36)}${visualizerPlayerCounter}`;
  } else {
    visualizerViewerCounter++;
    return `v_${Date.now().toString(36)}${visualizerViewerCounter}`;
  }
}

// Renderer 创建对话框
const showRendererDialog = ref(false);
const rendererNicknameInput = ref('');

// Visualizer 创建对话框
const showVisualizerDialog = ref(false);
const selectedVisualizerMode = ref<'player' | 'viewer'>('player');
const visualizerNicknameInput = ref('');

// 添加 Renderer 标签页 — 先弹出对话框
function addRendererTab() {
  rendererNicknameInput.value = `Renderer ${rendererStore.instanceCount + 1}`;
  showRendererDialog.value = true;
}

function confirmAddRenderer() {
  const playerId = generateRendererId();
  const nickname = rendererNicknameInput.value.trim() || `Renderer ${rendererStore.instanceCount + 1}`;

  rendererStore.addInstance(playerId, nickname);
  wsStore.createRenderer(playerId, nickname);

  showRendererDialog.value = false;
  rendererNicknameInput.value = '';
}

function cancelAddRenderer() {
  showRendererDialog.value = false;
  rendererNicknameInput.value = '';
}

// 添加 Visualizer 标签页 — 先弹出对话框
function addVisualizerTab() {
  selectedVisualizerMode.value = 'player';
  visualizerNicknameInput.value = `Visualizer ${visualizerStore.instanceCount + 1}`;
  showVisualizerDialog.value = true;
}

function confirmAddVisualizer() {
  const mode = selectedVisualizerMode.value;
  const playerId = generateVisualizerId(mode);
  const nickname = visualizerNicknameInput.value.trim() || `Visualizer ${visualizerStore.instanceCount + 1}`;

  visualizerStore.addInstance(playerId, nickname, mode);
  wsStore.connectVisualizer(playerId, nickname, mode);

  showVisualizerDialog.value = false;
  visualizerNicknameInput.value = '';
}

function cancelAddVisualizer() {
  showVisualizerDialog.value = false;
  visualizerNicknameInput.value = '';
}

// 移除 Renderer 标签页
function removeRendererTab(id: string) {
  const instance = rendererStore.getInstance(id);
  if (instance) {
    wsStore.removeRenderer(instance.playerId);
    rendererStore.removeInstance(id);
  }
}

// 移除 Visualizer 标签页
function removeVisualizerTab(id: string) {
  const instance = visualizerStore.getInstance(id);
  if (instance) {
    wsStore.disconnectVisualizer(instance.playerId);
    visualizerStore.removeInstance(id);
  }
}
</script>

<style scoped>
.left-panel-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  background-color: var(--color-bg-panel);
  position: relative;
}

/* 标签页栏 */
.tab-bar {
  display: flex;
  align-items: center;
  gap: var(--space-xs);
  padding: var(--space-sm) var(--space-md);
  background-color: var(--color-bg-base);
  border-bottom: 1px solid var(--color-border-default);
  overflow-x: auto;
  flex-shrink: 0;
}

.tab-item {
  display: flex;
  align-items: center;
  gap: var(--space-xs);
  padding: var(--space-xs) var(--space-sm);
  background-color: var(--color-bg-panel);
  border: 1px solid var(--color-border-default);
  border-radius: var(--radius-sm);
  cursor: pointer;
  font-size: var(--font-size-sm);
  color: var(--color-text-primary);
  transition: all var(--duration-fast);
  white-space: nowrap;
}

.tab-item:hover {
  background-color: var(--color-secondary-hover);
  border-color: var(--color-border-accent);
}

.tab-item.active {
  background-color: var(--color-primary);
  border-color: var(--color-primary);
}

.tab-label {
  max-width: 120px;
  overflow: hidden;
  text-overflow: ellipsis;
}

.tab-close {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 16px;
  height: 16px;
  border-radius: var(--radius-sm);
  font-size: var(--font-size-sm);
  opacity: 0.6;
  transition: all var(--duration-fast);
}

.tab-close:hover {
  background-color: var(--color-error);
  opacity: 1;
}

.tab-add {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  padding: 0;
  background-color: transparent;
  border: 1px dashed var(--color-border-accent);
  border-radius: var(--radius-sm);
  color: var(--color-text-primary);
  cursor: pointer;
  font-size: var(--font-size-md);
  transition: all var(--duration-fast);
  flex-shrink: 0;
}

.tab-add:hover {
  background-color: var(--color-secondary-hover);
  border-color: var(--color-primary);
}

/* 面板内容 */
.panel-content-wrapper {
  flex: 1;
  position: relative;
  overflow: hidden;
}

/* Renderer: 从底部滑入 */
.slide-up-enter-active,
.slide-up-leave-active {
  transition: transform var(--duration-normal) var(--ease-default),
              opacity var(--duration-normal) var(--ease-default);
}

.slide-up-enter-from {
  opacity: 0;
  transform: translateY(30px);
}

.slide-up-leave-to {
  opacity: 0;
  transform: translateY(-30px);
}

.slide-up-enter-to,
.slide-up-leave-from {
  opacity: 1;
  transform: translateY(0);
}

/* Visualizer: 从顶部滑入 */
.slide-down-enter-active,
.slide-down-leave-active {
  transition: transform var(--duration-normal) var(--ease-default),
              opacity var(--duration-normal) var(--ease-default);
}

.slide-down-enter-from {
  opacity: 0;
  transform: translateY(-30px);
}

.slide-down-leave-to {
  opacity: 0;
  transform: translateY(30px);
}

.slide-down-enter-to,
.slide-down-leave-from {
  opacity: 1;
  transform: translateY(0);
}

/* 同面板向右切换标签：新面板从右侧滑入 */
.slide-left-enter-active,
.slide-left-leave-active {
  transition: transform var(--duration-normal) var(--ease-default),
              opacity var(--duration-normal) var(--ease-default);
}

.slide-left-enter-from {
  opacity: 0;
  transform: translateX(30px);
}

.slide-left-leave-to {
  opacity: 0;
  transform: translateX(-30px);
}

.slide-left-enter-to,
.slide-left-leave-from {
  opacity: 1;
  transform: translateX(0);
}

/* 同面板向左切换标签：新面板从左侧滑入 */
.slide-right-enter-active,
.slide-right-leave-active {
  transition: transform var(--duration-normal) var(--ease-default),
              opacity var(--duration-normal) var(--ease-default);
}

.slide-right-enter-from {
  opacity: 0;
  transform: translateX(-30px);
}

.slide-right-leave-to {
  opacity: 0;
  transform: translateX(30px);
}

.slide-right-enter-to,
.slide-right-leave-from {
  opacity: 1;
  transform: translateX(0);
}

/* 标签页栏过渡动画 - 左滑 */
.tab-fade-left-enter-active,
.tab-fade-left-leave-active {
  transition: transform var(--duration-normal) var(--ease-default),
              opacity var(--duration-normal) var(--ease-default);
}

.tab-fade-left-enter-from {
  opacity: 0;
  transform: translateX(-20px);
}

.tab-fade-left-leave-to {
  opacity: 0;
  transform: translateX(20px);
}

.tab-fade-left-enter-to,
.tab-fade-left-leave-from {
  opacity: 1;
  transform: translateX(0);
}

/* 标签页栏过渡动画 - 右滑 */
.tab-fade-right-enter-active,
.tab-fade-right-leave-active {
  transition: transform var(--duration-normal) var(--ease-default),
              opacity var(--duration-normal) var(--ease-default);
}

.tab-fade-right-enter-from {
  opacity: 0;
  transform: translateX(20px);
}

.tab-fade-right-leave-to {
  opacity: 0;
  transform: translateX(-20px);
}

.tab-fade-right-enter-to,
.tab-fade-right-leave-from {
  opacity: 1;
  transform: translateX(0);
}

/* 对话框淡入淡出 */
.dialog-fade-enter-active,
.dialog-fade-leave-active {
  transition: opacity var(--duration-normal) var(--ease-default);
}

.dialog-fade-enter-from,
.dialog-fade-leave-to {
  opacity: 0;
}

/* Visualizer 模式选择对话框 */
.dialog-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100vw;
  height: 100vh;
  background-color: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.dialog-box {
  background-color: var(--color-bg-panel);
  border: 1px solid var(--color-border-default);
  border-radius: var(--radius-lg);
  width: 420px;
  max-width: 90vw;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
}

.dialog-header {
  font-size: var(--font-size-md);
  font-weight: var(--font-weight-bold);
  color: var(--color-primary);
  padding: var(--space-lg) var(--space-lg) var(--space-sm);
  border-bottom: 1px solid var(--color-border-default);
}

.dialog-body {
  padding: var(--space-lg);
}

.mode-options {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
}

.mode-option {
  display: flex;
  flex-direction: column;
  gap: var(--space-xs);
  padding: var(--space-md);
  border: 1px solid var(--color-border-default);
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: all var(--duration-fast);
  background-color: var(--color-bg-card);
}

.mode-option:hover {
  border-color: var(--color-primary-hover);
  background-color: var(--color-bg-card-hover);
}

.mode-option.active {
  border-color: var(--color-primary);
  background-color: color-mix(in srgb, var(--color-primary) 10%, transparent);
}

.mode-label {
  font-size: var(--font-size-md);
  font-weight: var(--font-weight-bold);
  color: var(--color-text-primary);
}

.mode-desc {
  font-size: var(--font-size-sm);
  color: var(--color-text-secondary);
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: var(--space-sm);
  padding: var(--space-sm) var(--space-lg) var(--space-lg);
}

.dialog-btn {
  padding: var(--space-xs) var(--space-lg);
  border-radius: var(--radius-sm);
  font-size: var(--font-size-sm);
  cursor: pointer;
  transition: all var(--duration-fast);
  border: 1px solid var(--color-border-accent);
}

.dialog-btn.cancel {
  background-color: transparent;
  color: var(--color-text-primary);
}

.dialog-btn.cancel:hover {
  background-color: var(--color-secondary);
}

.dialog-btn.confirm {
  background-color: var(--color-primary);
  color: var(--color-text-primary);
  border-color: var(--color-primary);
}

.dialog-btn.confirm:hover {
  opacity: 0.9;
}

/* 表单样式 */
.form-group {
  margin-bottom: var(--space-md);
}

.form-group:last-child {
  margin-bottom: 0;
}

.form-label {
  display: block;
  font-size: var(--font-size-sm);
  color: var(--color-text-secondary);
  margin-bottom: var(--space-sm);
}

.form-input {
  width: 100%;
  padding: var(--space-sm) var(--space-md);
  background-color: var(--color-bg-card);
  border: 1px solid var(--color-border-default);
  border-radius: var(--radius-sm);
  color: var(--color-text-primary);
  font-size: var(--font-size-md);
  transition: border-color var(--duration-fast);
  box-sizing: border-box;
}

.form-input:focus {
  outline: none;
  border-color: var(--color-primary);
}

.form-input::placeholder {
  color: var(--color-text-muted);
}
</style>
