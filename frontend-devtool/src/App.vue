<template>
  <DevToolsLayout />
  <FloatingToolbar />
  <PieMenu />
  <ConfirmDialog
    :visible="showReloadConfirm"
    title="重载 DevServer"
    message="确定要重载 DevServer 服务器吗？"
    @confirm="onReloadConfirm"
    @cancel="onReloadCancel"
  />
  <ReloadingOverlay
    :visible="wsStore.isReloading"
    text="DevServer 重载中..."
    @after-enter="onReloadOverlayEntered"
  />
</template>

<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue';
import DevToolsLayout from './components/DevToolsLayout.vue';
import FloatingToolbar from './components/FloatingToolbar.vue';
import PieMenu from './components/PieMenu.vue';
import ConfirmDialog from './components/ConfirmDialog.vue';
import ReloadingOverlay from './components/ReloadingOverlay.vue';
import { useWebSocketStore } from './stores/websocket';
import { useRendererTabsStore } from './stores/rendererTabs';
import * as Vue from 'vue';

const wsStore = useWebSocketStore();

const showReloadConfirm = ref(false);

function onKeyDown(e: KeyboardEvent) {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'r') {
    if (e.shiftKey) return;

    e.preventDefault();
    showReloadConfirm.value = true;
  }
}

function onReloadConfirm() {
  wsStore.reload();
  showReloadConfirm.value = false;
}

function onReloadCancel() {
  showReloadConfirm.value = false;
}

function onReloadOverlayEntered() {
  wsStore.executeReload();
}

onMounted(() => {
  (window as any).Vue = Vue;
  window.addEventListener('keydown', onKeyDown);

  const rendererStore = useRendererTabsStore();

  wsStore.setOnRendererLogCallback((playerId, log) => {
    rendererStore.addLogByPlayerId(playerId, log.level, log.message, log.timestamp);
  });
});

onUnmounted(() => {
  window.removeEventListener('keydown', onKeyDown);
});
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  background-color: var(--color-bg-base);
  color: var(--color-text-primary);
}
</style>
