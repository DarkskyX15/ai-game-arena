<template>
  <DevToolsLayout />
  <FloatingToolbar />
  <PieMenu />
</template>

<script setup lang="ts">
import DevToolsLayout from './components/DevToolsLayout.vue';
import FloatingToolbar from './components/FloatingToolbar.vue';
import PieMenu from './components/PieMenu.vue';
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
