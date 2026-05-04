<template>
  <div class="player-panel" :class="{ 'is-you': isYou, 'is-cuffed': player.is_cuffed }">
    <div class="player-header">
      <span class="role-icon">{{ player.role === 'dealer' ? '🎩' : '🎭' }}</span>
      <span class="nickname">{{ player.nickname || player.role }}</span>
      <span v-if="isYou" class="you-tag">你</span>
    </div>

    <!-- HP 条 -->
    <div class="hp-bar" :title="`${player.hp}/${player.max_hp} HP`">
      <span
        v-for="i in player.max_hp"
        :key="i"
        class="hp-heart"
        :class="{ empty: i > player.hp }"
      >{{ i <= player.hp ? '❤️' : '🖤' }}</span>
      <span class="hp-text">{{ player.hp }}/{{ player.max_hp }}</span>
    </div>

    <!-- 机会次数 -->
    <div class="chances">
      <span v-for="i in player.chances" :key="'c'+i" class="chance-dot">⭐</span>
      <span v-if="player.chances === 0" class="no-chances">💀</span>
    </div>

    <!-- 铐住标记 -->
    <div v-if="player.is_cuffed" class="cuffed-badge">🔒 铐住</div>

    <!-- 道具列表 -->
    <div class="items-row">
      <span
        v-for="(item, idx) in displayItems"
        :key="idx"
        class="item-emoji"
        :title="getItemName(item)"
      >{{ getItemEmoji(item) }}</span>
      <span v-if="displayItems.length === 0" class="no-items">—</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { ITEM_EMOJI, ITEM_NAMES } from '../types'
import type { PlayerState } from '../types'

const props = defineProps<{
  player: PlayerState
  isYou: boolean
  itemsHidden: boolean
}>()

const displayItems = computed(() => {
  if (props.itemsHidden && !props.isYou) return []
  return props.player.items
})

function getItemEmoji(item: string): string {
  return ITEM_EMOJI[item] || '❓'
}

function getItemName(item: string): string {
  return ITEM_NAMES[item] || item
}
</script>

<style scoped>
.player-panel {
  flex: 1;
  background: rgba(255, 255, 255, 0.05);
  border-radius: 10px;
  padding: 12px;
  border: 2px solid transparent;
  transition: border-color 0.3s;
}

.player-panel.is-you {
  border-color: #3b82f6;
}

.player-panel.is-cuffed {
  border-color: #f59e0b;
}

.player-header {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 8px;
}

.role-icon {
  font-size: 1.2em;
}

.nickname {
  font-weight: 600;
  font-size: 0.95em;
}

.you-tag {
  background: #3b82f6;
  color: white;
  padding: 1px 6px;
  border-radius: 4px;
  font-size: 0.75em;
}

.hp-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 2px;
  margin-bottom: 6px;
}

.hp-heart {
  font-size: 1em;
  transition: opacity 0.3s;
}

.hp-heart.empty {
  opacity: 0.35;
}

.hp-text {
  margin-left: 6px;
  font-size: 0.8em;
  color: #999;
}

.chances {
  margin-bottom: 6px;
}

.chance-dot {
  font-size: 0.9em;
  margin-right: 2px;
}

.no-chances {
  font-size: 1em;
}

.cuffed-badge {
  background: #f59e0b;
  color: #1a1a2e;
  display: inline-block;
  padding: 1px 8px;
  border-radius: 4px;
  font-size: 0.75em;
  margin-bottom: 6px;
  font-weight: 600;
}

.items-row {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  min-height: 20px;
}

.item-emoji {
  font-size: 1.3em;
  cursor: default;
}

.no-items {
  color: #555;
  font-size: 0.85em;
}
</style>
