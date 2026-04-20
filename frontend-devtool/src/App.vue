<template>
  <DevToolsLayout />
  <FloatingToolbar />
  <PieMenu />
</template>

<script setup lang="ts">
import { onMounted, onUnmounted } from 'vue';
import DevToolsLayout from './components/DevToolsLayout.vue';
import FloatingToolbar from './components/FloatingToolbar.vue';
import PieMenu from './components/PieMenu.vue';

function onKeyDown(e: KeyboardEvent) {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'r') {
    if (e.shiftKey) return;
    
    e.preventDefault();
    alert('Ctrl+R 触发！');
  }
}

onMounted(() => {
  window.addEventListener('keydown', onKeyDown);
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
