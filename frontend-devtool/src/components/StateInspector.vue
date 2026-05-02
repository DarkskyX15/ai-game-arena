<template>
  <div class="state-inspector">
    <div v-if="title" class="inspector-title">
      <span class="inspector-title-text">{{ title }}</span>
      <div class="inspector-title-right">
        <Transition name="hint-fade">
          <span v-if="showRefreshHint" class="refresh-hint">已刷新</span>
        </Transition>
        <button v-if="refreshable" class="refresh-btn" @click="handleRefresh" title="手动刷新状态">
          ⟳
        </button>
      </div>
    </div>
    <div class="inspector-content">
      <!-- 左侧：信息列表 -->
      <div ref="infoPanelRef" class="info-panel" @scroll="onInfoPanelScroll">
        <div v-for="(value, key) in infoData" :key="key" class="info-row">
          <span class="info-key">{{ key }}:</span>
          <span class="info-value">{{ value }}</span>
        </div>
      </div>

      <!-- 右侧：JSON 状态展示 -->
      <div ref="jsonPanelRef" class="json-panel" @scroll="onJsonPanelScroll">
        <highlightjs language="json" :code="formattedJson" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, onActivated, nextTick } from 'vue';

const props = defineProps<{
  title?: string;
  infoData: Record<string, string | number>;
  stateData: any;
  refreshable?: boolean;
}>();

const emit = defineEmits<{
  refresh: [];
}>();

let _refreshHintTimer: ReturnType<typeof setTimeout> | null = null;

const showRefreshHint = ref(false);

function handleRefresh(): void {
  emit('refresh');
  showRefreshHint.value = true;
  if (_refreshHintTimer) clearTimeout(_refreshHintTimer);
  _refreshHintTimer = setTimeout(() => {
    showRefreshHint.value = false;
  }, 2000);
}

const formattedJson = computed(() => {
  if (props.stateData === undefined || props.stateData === null) {
    return '{}';
  }
  return JSON.stringify(props.stateData, null, 2);
});

// ========== 滚动位置记录与恢复 ==========

const infoPanelRef = ref<HTMLDivElement | null>(null);
const jsonPanelRef = ref<HTMLDivElement | null>(null);

const savedInfoPanelTop = ref(0);
const savedJsonPanelTop = ref(0);

function onInfoPanelScroll(): void {
  if (infoPanelRef.value) {
    savedInfoPanelTop.value = infoPanelRef.value.scrollTop;
  }
}

function onJsonPanelScroll(): void {
  if (jsonPanelRef.value) {
    savedJsonPanelTop.value = jsonPanelRef.value.scrollTop;
  }
}

onActivated(() => {
  nextTick(() => {
    if (infoPanelRef.value && savedInfoPanelTop.value > 0) {
      infoPanelRef.value.scrollTop = savedInfoPanelTop.value;
    }
    if (jsonPanelRef.value && savedJsonPanelTop.value > 0) {
      jsonPanelRef.value.scrollTop = savedJsonPanelTop.value;
    }
  });
});
</script>

<style scoped>
.state-inspector {
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
}

.inspector-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: var(--font-size-md);
  font-weight: var(--font-weight-bold);
  color: var(--color-primary);
  padding-bottom: var(--space-xs);
  border-bottom: 1px solid var(--color-border-default);
  flex-shrink: 0;
  margin-bottom: var(--space-sm);
}

.inspector-title-text {
  flex-shrink: 0;
}

.inspector-title-right {
  display: flex;
  align-items: center;
  gap: var(--space-xs);
  flex-shrink: 0;
}

.refresh-hint {
  font-size: var(--font-size-xs);
  color: var(--color-text-secondary);
  font-weight: var(--font-weight-normal);
  margin-right: var(--space-sm);
  white-space: nowrap;
}

.refresh-btn {
  background: none;
  border: 1px solid var(--color-border-default);
  color: var(--color-text-secondary);
  cursor: pointer;
  font-size: var(--font-size-lg);
  line-height: 1;
  padding: var(--space-xs) var(--space-sm);
  border-radius: var(--radius-sm);
  transition: color var(--duration-fast), border-color var(--duration-fast);
}

.refresh-btn:hover {
  color: var(--color-text-primary);
  border-color: var(--color-primary);
  background-color: var(--color-bg-input);
}

.inspector-content {
  display: flex;
  flex: 1;
  gap: var(--space-sm);
  overflow: hidden;
}

/* 左侧信息面板 */
.info-panel {
  width: 30%;
  display: flex;
  flex-direction: column;
  overflow-y: auto;
}

.info-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: var(--space-sm) 0;
  border-bottom: 1px solid var(--color-border-default);
}

.info-row:last-child {
  border-bottom: none;
}

.info-key {
  color: var(--color-text-secondary);
  font-size: var(--font-size-sm);
}

.info-value {
  color: var(--color-text-primary);
  font-weight: var(--font-weight-bold);
  font-size: var(--font-size-sm);
}

/* 右侧 JSON 面板 */
.json-panel {
  flex: 1;
  overflow: auto;
  background-color: var(--color-bg-card);
  border-radius: var(--radius-sm);
  padding: var(--space-sm);
}

.json-panel :deep(pre) {
  margin: 0;
  background-color: transparent;
}

.hint-fade-enter-active,
.hint-fade-leave-active {
  transition: opacity var(--duration-fast) var(--ease-default);
}

.hint-fade-enter-from,
.hint-fade-leave-to {
  opacity: 0;
}
</style>
