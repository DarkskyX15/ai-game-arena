<template>
  <div class="grouped-list">
    <template v-for="group in groupedItems" :key="group.name">
      <div class="group">
        <div class="group-header">{{ group.name }}</div>
        <div class="group-items">
          <div
            v-for="item in group.items"
            :key="item.key"
            class="group-item"
            :class="{ active: modelValue === item.key }"
            @click="$emit('update:modelValue', item.key)"
          >
            {{ item.label }}
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts" generic="T extends { key: string; label: string; group: string }">
import { computed } from 'vue';

const props = defineProps<{
  items: T[];
  modelValue: string;
}>();

defineEmits<{
  'update:modelValue': [key: string];
}>();

// 按 group 分组，保持原始顺序
const groupedItems = computed(() => {
  const groups: { name: string; items: T[] }[] = [];
  const groupMap = new Map<string, number>();

  props.items.forEach(item => {
    if (!groupMap.has(item.group)) {
      groupMap.set(item.group, groups.length);
      groups.push({ name: item.group, items: [] });
    }
    const index = groupMap.get(item.group)!;
    groups[index].items.push(item);
  });

  return groups;
});
</script>

<style scoped>
.grouped-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.group {
  display: flex;
  flex-direction: column;
  gap: var(--space-xs);
}

.group-header {
  font-size: var(--font-size-xs);
  color: var(--color-text-secondary);
  padding: var(--space-xs) var(--space-sm);
  text-transform: uppercase;
  letter-spacing: 1px;
  border-bottom: 1px solid var(--color-border-default);
  font-weight: var(--font-weight-bold);
}

.group-items {
  display: flex;
  flex-direction: column;
  gap: var(--space-xs);
  padding: var(--space-xs) var(--space-sm);
}

.group-item {
  padding: var(--space-sm) var(--space-md);
  font-size: var(--font-size-sm);
  color: var(--color-text-primary);
  background-color: var(--color-bg-card);
  border: 1px solid var(--color-border-default);
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: all var(--duration-fast);
  user-select: none;
}

.group-item:hover {
  color: var(--color-text-primary);
  background-color: var(--color-bg-input);
}

.group-item.active {
  color: var(--color-primary);
  border-color: var(--color-border-accent);
}
</style>
