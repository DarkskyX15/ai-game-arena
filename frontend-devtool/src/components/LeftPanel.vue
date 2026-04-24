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

    <!-- 面板内容 - 使用 Transition + KeepAlive 保持组件状态和动画 -->
    <div class="panel-content-wrapper">
      <Transition :name="transitionName" mode="out-in">
        <div class="panel-content" :key="uiStore.activePanel">
          <!-- Renderer 面板 -->
          <template v-if="uiStore.activePanel === 'renderer'">
            <KeepAlive v-if="rendererStore.activeInstance">
              <RendererView
                :key="rendererStore.activeInstanceId"
                :instance-id="rendererStore.activeInstanceId"
              />
            </KeepAlive>
            <!-- 无实例时显示占位 -->
            <div v-else class="empty-placeholder">
              点击 + 添加 Renderer 实例
            </div>
          </template>

          <!-- Visualizer 面板 -->
          <template v-else>
            <KeepAlive v-if="visualizerStore.activeInstance">
              <VisualizerView
                :key="visualizerStore.activeInstanceId"
                :instance-id="visualizerStore.activeInstanceId"
              />
            </KeepAlive>
            <!-- 无实例时显示占位 -->
            <div v-else class="empty-placeholder">
              点击 + 添加 Visualizer 实例
            </div>
          </template>
        </div>
      </Transition>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, computed } from 'vue';
import { useUIStore } from '@/stores/ui';
import { useRendererTabsStore } from '@/stores/rendererTabs';
import { useVisualizerTabsStore } from '@/stores/visualizerTabs';
import RendererView from './RendererView.vue';
import VisualizerView from './VisualizerView.vue';

const uiStore = useUIStore();
const rendererStore = useRendererTabsStore();
const visualizerStore = useVisualizerTabsStore();

// 计算面板内容过渡动画类名
const transitionName = computed(() => {
  return uiStore.activePanel === 'renderer' ? 'slide-up' : 'slide-down';
});

// 计算标签页栏过渡动画类名（使用淡入淡出效果）
const tabTransitionName = computed(() => {
  return uiStore.activePanel === 'renderer' ? 'tab-fade-left' : 'tab-fade-right';
});

// 添加 Renderer 标签页
function addRendererTab() {
  const index = rendererStore.instanceCount + 1;
  rendererStore.addInstance(
    `player-${Date.now()}`,
    `Renderer ${index}`,
    'player'
  );
}

// 添加 Visualizer 标签页
function addVisualizerTab() {
  const index = visualizerStore.instanceCount + 1;
  visualizerStore.addInstance(
    `player-${Date.now()}`,
    `Visualizer ${index}`,
    'player'
  );
}

// 移除 Renderer 标签页（切换到相邻标签）
function removeRendererTab(id: string) {
  rendererStore.removeInstance(id);
}

// 移除 Visualizer 标签页
function removeVisualizerTab(id: string) {
  visualizerStore.removeInstance(id);
}

// 初始化默认实例
onMounted(() => {
  rendererStore.initDefaultIfEmpty();
  visualizerStore.initDefaultIfEmpty();
});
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

.panel-content {
  position: absolute;
  top: 0;
  left: 0;
  width: 66.67vw;
  height: 100%;
  overflow: hidden;
}

/* 空状态占位 */
.empty-placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 100%;
  color: var(--color-text-tertiary);
  font-size: var(--font-size-md);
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
</style>
