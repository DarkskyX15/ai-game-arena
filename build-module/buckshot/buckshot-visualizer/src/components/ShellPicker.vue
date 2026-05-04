<template>
  <div class="shell-picker">
    <h3>🔧 弹药选择</h3>
    <p class="desc">总弹药 {{ totalShells }} 发（你选 {{ half }} 发）</p>

    <div class="pickers">
      <div class="picker-row">
        <label>🔴 实弹</label>
        <div class="picker-controls">
          <button class="adj" @click="adjustLive(-1)" :disabled="live <= liveMin">−</button>
          <span class="count">{{ live }}</span>
          <button class="adj" @click="adjustLive(1)" :disabled="live >= liveMaxEffective">+</button>
        </div>
      </div>

      <div class="picker-row">
        <label>⚪️ 空包弹</label>
        <div class="picker-controls">
          <button class="adj" @click="adjustBlank(-1)" :disabled="blank <= blankMin">−</button>
          <span class="count">{{ blank }}</span>
          <button class="adj" @click="adjustBlank(1)" :disabled="blank >= blankMaxEffective">+</button>
        </div>
      </div>
    </div>

    <div class="constraints">
      <span>实弹范围: [{{ liveMin }}, {{ liveMax }}]</span>
      <span>空包弹范围: [{{ blankMin }}, {{ blankMax }}]</span>
    </div>

    <button class="btn-confirm" @click="submit" :disabled="live + blank !== half">
      确认装填
    </button>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import type { GameState } from '../types'

const props = defineProps<{
  state: GameState
  playerId: string | null
}>()

const emit = defineEmits<{
  submit: [data: { live: number; blank: number }]
}>()

const ss = computed(() => props.state.shell_selection)
const config = computed(() => props.state.config)
const half = computed(() => ss.value?.half_shells || 0)
const totalShells = computed(() => half.value * 2)

const key = computed(() => String(half.value))
const liveMin = computed(() => config.value?.live_constraints?.[key.value]?.[0] ?? 0)
const liveMax = computed(() => config.value?.live_constraints?.[key.value]?.[1] ?? half.value)
const blankMin = computed(() => config.value?.blank_constraints?.[key.value]?.[0] ?? 0)
const blankMax = computed(() => config.value?.blank_constraints?.[key.value]?.[1] ?? half.value)

// 有效最大值还要考虑总和
const liveMaxEffective = computed(() => Math.min(liveMax.value, half.value - blankMin.value))
const blankMaxEffective = computed(() => Math.min(blankMax.value, half.value - liveMin.value))

const live = ref(0)
const blank = ref(0)

// 初始化默认值
watch(half, (h) => {
  if (h > 0) {
    live.value = Math.max(liveMin.value, Math.min(h, Math.floor(h / 2) + 1))
    blank.value = h - live.value
  }
}, { immediate: true })

function adjustLive(delta: number) {
  const newLive = live.value + delta
  if (newLive < liveMin.value || newLive > liveMaxEffective.value) return
  if (newLive + blank.value > half.value) {
    blank.value = half.value - newLive
  }
  live.value = newLive
  if (blank.value + live.value !== half.value) {
    blank.value = half.value - live.value
  }
}

function adjustBlank(delta: number) {
  const newBlank = blank.value + delta
  if (newBlank < blankMin.value || newBlank > blankMaxEffective.value) return
  if (newBlank + live.value > half.value) {
    live.value = half.value - newBlank
  }
  blank.value = newBlank
  if (live.value + blank.value !== half.value) {
    live.value = half.value - blank.value
  }
}

function submit() {
  if (live.value + blank.value === half.value) {
    emit('submit', { live: live.value, blank: blank.value })
  }
}
</script>

<style scoped>
.shell-picker {
  background: rgba(255, 255, 255, 0.06);
  border-radius: 10px;
  padding: 16px;
  margin-bottom: 16px;
  text-align: center;
}

.shell-picker h3 {
  margin: 0 0 8px;
  font-size: 1em;
}

.desc {
  font-size: 0.85em;
  color: #999;
  margin: 0 0 12px;
}

.pickers {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-bottom: 12px;
}

.picker-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 20px;
}

.picker-row label {
  font-size: 1em;
  min-width: 80px;
  text-align: left;
}

.picker-controls {
  display: flex;
  align-items: center;
  gap: 10px;
}

.adj {
  width: 32px;
  height: 32px;
  border: none;
  border-radius: 6px;
  background: rgba(255, 255, 255, 0.1);
  color: #e0e0e0;
  font-size: 1.1em;
  cursor: pointer;
  transition: background 0.15s;
}

.adj:hover:not(:disabled) {
  background: rgba(255, 255, 255, 0.2);
}

.adj:disabled {
  opacity: 0.3;
  cursor: default;
}

.count {
  font-size: 1.2em;
  font-weight: 700;
  min-width: 24px;
  text-align: center;
}

.constraints {
  display: flex;
  justify-content: center;
  gap: 16px;
  font-size: 0.8em;
  color: #888;
  margin-bottom: 12px;
}

.btn-confirm {
  padding: 10px 32px;
  border: none;
  border-radius: 8px;
  background: #2563eb;
  color: white;
  font-size: 1em;
  font-weight: 600;
  cursor: pointer;
  transition: transform 0.1s, opacity 0.15s;
}

.btn-confirm:hover:not(:disabled) {
  background: #1d4ed8;
  transform: scale(1.03);
}

.btn-confirm:disabled {
  opacity: 0.4;
  cursor: default;
}
</style>
