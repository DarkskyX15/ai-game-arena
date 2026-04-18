<template>
  <div class="left-panel-container">
    <!-- 面板内容 - 固定宽度容器 -->
    <div class="panel-content-wrapper">
      <div class="panel-content">
        <Transition name="panel-slide" mode="out-in">
          <RendererView v-if="uiStore.activePanel === 'renderer'" key="renderer" />
          <VisualizerView v-else key="visualizer" />
        </Transition>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useUIStore } from '@/stores/ui';
import RendererView from './RendererView.vue';
import VisualizerView from './VisualizerView.vue';

const uiStore = useUIStore();
</script>

<style scoped>
.left-panel-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  background-color: var(--color-bg-panel);
  position: relative;
}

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

/* 面板切换动画 */
.panel-slide-enter-active,
.panel-slide-leave-active {
  transition: transform var(--duration-normal) var(--ease-default), 
              opacity var(--duration-normal) var(--ease-default);
}

.panel-slide-enter-from {
  opacity: 0;
  transform: translateX(-20px);
}

.panel-slide-leave-to {
  opacity: 0;
  transform: translateX(20px);
}

.panel-slide-enter-to,
.panel-slide-leave-from {
  opacity: 1;
  transform: translateX(0);
}
</style>
