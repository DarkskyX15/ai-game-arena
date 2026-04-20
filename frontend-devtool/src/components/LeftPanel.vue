<template>
  <div class="left-panel-container">
    <!-- 面板内容 - 固定宽度容器 -->
    <div class="panel-content-wrapper">
      <div class="panel-content">
        <Transition :name="transitionName" mode="out-in">
          <RendererView v-if="uiStore.activePanel === 'renderer'" key="renderer" />
          <VisualizerView v-else key="visualizer" />
        </Transition>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue';
import { useUIStore } from '@/stores/ui';
import RendererView from './RendererView.vue';
import VisualizerView from './VisualizerView.vue';

const uiStore = useUIStore();
const transitionName = ref('slide-up');

watch(() => uiStore.activePanel, (newPanel) => {
  if (newPanel === 'visualizer') {
    transitionName.value = 'slide-up';
  } else {
    transitionName.value = 'slide-down';
  }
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
</style>
