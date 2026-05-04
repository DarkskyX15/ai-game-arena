<template>
  <div class="chamber-bar" v-if="chamber && chamber.shells.length > 0">
    <div class="chamber-counts">
      <span class="count-live">🔴 实弹 {{ liveCount }} 发</span>
      <span class="divider">|</span>
      <span class="count-blank">⚪️ 空包弹 {{ blankCount }} 发</span>
    </div>
    <div class="chamber-label">
      📦 弹膛 <span class="remaining">({{ chamber.remaining }} 发剩余)</span>
    </div>
    <div class="chamber-shells">
      <span
        v-for="(shell, idx) in chamber.shells"
        :key="idx"
        class="shell-slot"
        :class="{ current: idx === chamber.current_index, fired: idx < chamber.current_index }"
      >
        <span class="shell-icon">{{ getShellIcon(shell, idx, chamber.current_index) }}</span>
        <span v-if="idx === chamber.current_index" class="cursor">▼</span>
      </span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { ChamberState } from '../types'

const props = defineProps<{
  chamber: ChamberState | null
}>()

const liveCount = computed(() => {
  return props.chamber?.shells?.filter(s => s === 'live').length ?? 0
})

const blankCount = computed(() => {
  return props.chamber?.shells?.filter(s => s === 'blank').length ?? 0
})

function getShellIcon(shell: string, idx: number, currentIdx: number): string {
  if (idx < currentIdx) {
    return shell === 'live' ? '🔴' : '⚪️'
  }
  return '❓'
}
</script>

<style scoped>
.chamber-bar {
  background: rgba(255, 255, 255, 0.06);
  border-radius: 10px;
  padding: 12px;
  margin-bottom: 16px;
  text-align: center;
}

.chamber-counts {
  font-size: 0.9em;
  font-weight: 600;
  margin-bottom: 6px;
}

.count-live {
  color: #ef4444;
}

.count-blank {
  color: #9ca3af;
}

.divider {
  color: #555;
  margin: 0 8px;
}

.chamber-label {
  font-size: 0.85em;
  color: #888;
  margin-bottom: 8px;
}

.remaining {
  color: #666;
}

.chamber-shells {
  display: flex;
  justify-content: center;
  gap: 6px;
  flex-wrap: wrap;
}

.shell-slot {
  display: flex;
  flex-direction: column;
  align-items: center;
  font-size: 1.6em;
  transition: transform 0.2s;
}

.shell-slot.current {
  transform: scale(1.15);
}

.shell-slot.fired {
  opacity: 0.5;
}

.shell-icon {
  min-width: 1.2em;
  text-align: center;
}

.cursor {
  font-size: 0.5em;
  color: #f59e0b;
  margin-top: -2px;
}
</style>
