<template>
  <div class="dev-tools-layout">
    <!-- 左侧面板 -->
    <div 
      class="panel left-panel"
      :class="{ expanded: uiStore.leftExpanded, collapsed: !uiStore.leftExpanded }"
      :style="{ width: uiStore.leftPanelWidth }"
    >
      <LeftPanel />
    </div>
    
    <!-- 右侧面板 -->
    <div 
      class="panel right-panel"
      :class="{ expanded: uiStore.rightExpanded, collapsed: !uiStore.rightExpanded }"
      :style="{ width: uiStore.rightPanelWidth }"
    >
      <RightPanel />
    </div>
  </div>
</template>

<script setup lang="ts">
import { useUIStore } from '@/stores/ui';
import LeftPanel from './LeftPanel.vue';
import RightPanel from './RightPanel.vue';

const uiStore = useUIStore();
</script>

<style scoped>
.dev-tools-layout {
  display: flex;
  width: 100vw;
  height: 100vh;
  overflow: hidden;
  background-color: var(--color-bg-base);
}

.panel {
  height: 100%;
  transition: width var(--duration-slow) var(--ease-default);
  overflow: hidden;
  position: relative;
}

.left-panel {
  border-right: 2px solid var(--color-border-default);
}

.right-panel {
  border-left: 2px solid var(--color-border-default);
}
</style>
