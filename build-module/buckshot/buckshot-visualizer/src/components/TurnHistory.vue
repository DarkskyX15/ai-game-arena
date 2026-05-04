<template>
  <div class="turn-history" v-if="actions.length > 0">
    <div class="th-label">🔧 本回合已使用</div>
    <div v-for="(a, idx) in actions" :key="idx" class="th-row">
      <template v-if="a.type === 'item_used'">
        <span class="th-emoji">{{ a.itemEmoji }}</span>
        <span class="th-name">{{ a.itemName }}</span>
        <span class="th-arrow">→</span>
        <span class="th-effect">{{ a.effectMessage }}</span>
      </template>
      <template v-else>
        <span class="th-emoji">🔫</span>
        <span class="th-name">{{ a.target === 'self' ? '射击自己' : '射击对手' }}</span>
        <span class="th-arrow">→</span>
        <span class="th-effect">
          {{ a.shellType === 'live' ? '🔴实弹' : '⚪️空包弹' }}
          <template v-if="a.damage"> {{ a.damage }}点伤害</template>
        </span>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { TurnAction } from '../types'

defineProps<{
  actions: TurnAction[]
}>()
</script>

<style scoped>
.turn-history {
  background: rgba(255, 255, 255, 0.03);
  border-radius: 8px;
  padding: 8px 12px;
  margin-bottom: 10px;
}

.th-label {
  font-size: 0.75em;
  color: #888;
  margin-bottom: 6px;
}

.th-row {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 0.85em;
  padding: 2px 0;
  color: #ccc;
}

.th-emoji {
  font-size: 1.1em;
}

.th-name {
  font-weight: 500;
  min-width: 60px;
  color: #ddd;
}

.th-arrow {
  color: #666;
  font-size: 0.8em;
}

.th-effect {
  color: #999;
}
</style>
