<template>
  <div
    class="log-tab"
    :class="{ active: isActive }"
    @click="$emit('click')"
  >
    <span class="new-indicator" :class="{ show: hasNewLogs }"></span>
    <span class="tab-label">{{ label }}</span>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue';

const props = defineProps<{
  label: string;
  isActive: boolean;
  logCount: number;
}>();

defineEmits<{
  click: [];
}>();

const hasNewLogs = ref(false);
const lastLogCount = ref(props.logCount);

watch(() => props.logCount, (newCount, oldCount) => {
  if (newCount > oldCount && !props.isActive) {
    hasNewLogs.value = true;
  }
});

watch(() => props.isActive, (isActive) => {
  if (isActive) {
    hasNewLogs.value = false;
    lastLogCount.value = props.logCount;
  }
});
</script>

<style scoped>
.log-tab {
  position: relative;
  display: flex;
  align-items: center;
  gap: var(--space-xs);
  padding: var(--space-xs) var(--space-sm);
  font-size: var(--font-size-xs);
  color: var(--color-text-secondary);
  background-color: var(--color-bg-card);
  border: 1px solid var(--color-border-default);
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: all var(--duration-fast);
  user-select: none;
  font-weight: var(--font-weight-bold);
}

.log-tab:hover {
  color: var(--color-text-primary);
  background-color: var(--color-bg-input);
}

.log-tab.active {
  color: var(--color-primary);
  border-color: var(--color-border-accent);
}

.tab-label {
  white-space: nowrap;
  overflow: hidden;
  flex: 1;
}

.new-indicator {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background-color: var(--color-border-default);
  flex: none;
  transform: scale(0.8);
  transition: background-color var(--duration-fast), transform var(--duration-fast);
}

.new-indicator.show {
  background-color: var(--color-primary);
  transform: scale(1);
}
</style>
