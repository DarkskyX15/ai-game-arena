<template>
  <div class="empty-placeholder">暂无 {{ label }} 实例，点击 + 添加</div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  panel: 'renderer' | 'visualizer'
}>()

const label = computed(() => props.panel === 'renderer' ? 'Renderer' : 'Visualizer')
</script>

<style scoped>
.empty-placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: var(--color-text-muted);
  font-size: var(--font-size-md);
}
</style>
