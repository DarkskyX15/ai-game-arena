<template>
  <div class="item-bar" v-if="items.length > 0">
    <div class="item-label">🔧 道具</div>
    <div class="item-list">
      <button
        v-for="item in items"
        :key="item"
        class="item-btn"
        :title="getItemName(item)"
        @click="$emit('use-item', item)"
      >
        <span class="item-emoji">{{ getItemEmoji(item) }}</span>
        <span class="item-name">{{ getItemName(item) }}</span>
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ITEM_EMOJI, ITEM_NAMES } from '../types'

defineProps<{
  items: string[]
}>()

defineEmits<{
  'use-item': [item: string]
}>()

function getItemEmoji(item: string): string {
  return ITEM_EMOJI[item] || '❓'
}

function getItemName(item: string): string {
  return ITEM_NAMES[item] || item
}
</script>

<style scoped>
.item-bar {
  background: rgba(255, 255, 255, 0.04);
  border-radius: 10px;
  padding: 10px 12px;
  margin-bottom: 12px;
}

.item-label {
  font-size: 0.8em;
  color: #888;
  margin-bottom: 6px;
}

.item-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.item-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 6px 10px;
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.06);
  color: #e0e0e0;
  cursor: pointer;
  transition: all 0.15s;
  font-size: 0.85em;
}

.item-btn:hover {
  background: rgba(255, 255, 255, 0.12);
  transform: scale(1.05);
}

.item-emoji {
  font-size: 1.2em;
}

.item-name {
  font-size: 0.85em;
}
</style>
