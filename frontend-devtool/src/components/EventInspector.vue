<template>
  <div class="event-inspector">
    <div v-if="title" class="inspector-title">{{ title }}</div>
    <div class="inspector-content">
      <!-- 左侧：事件列表 -->
      <div ref="eventListRef" class="event-list" @scroll="onEventListScroll">
        <div v-if="events.length === 0" class="event-empty">
          <span class="empty-text">暂无事件</span>
        </div>
        <div
          v-for="event in events"
          :key="event.id"
          class="event-item"
          :class="[event.direction?.toLowerCase() || '', { active: selectedId === event.id }]"
          @click="onSelectItem(event.id)"
        >
          <div class="event-header">
            <span class="event-title">{{ event.title }}</span>
            <span v-if="event.timestamp" class="event-time">{{ formatTime(event.timestamp) }}</span>
          </div>
          <div v-if="event.subtitle" class="event-subtitle">{{ event.subtitle }}</div>
        </div>
      </div>

      <!-- 右侧：详情展示 -->
      <div ref="eventDetailRef" class="event-detail" @scroll="onEventDetailScroll">
        <div v-if="selectedEvent" class="detail-content">
          <highlightjs language="json" :code="JSON.stringify(selectedEvent.data, null, 2)" />
        </div>
        <div v-else class="detail-empty">
          <span class="empty-text">选择事件查看详情</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onActivated, nextTick } from 'vue';

export interface InspectorEvent {
  id: string;
  title: string;
  subtitle?: string;
  timestamp?: number;
  direction?: 'C2S' | 'S2C' | 'Error';
  data: any;
}

const props = defineProps<{
  events: InspectorEvent[];
  title?: string;
  initialEventListScrollTop?: number;
  initialEventDetailScrollTop?: number;
  initialSelectedId?: string | null;
}>();

const emit = defineEmits<{
  scroll: [eventListTop: number, eventDetailTop: number];
  'update:selectedId': [id: string | null];
}>();

const selectedId = ref<string | null>(null);

const selectedEvent = computed(() => {
  if (!selectedId.value) return null;
  return props.events.find(e => e.id === selectedId.value) || null;
});

function formatTime(timestamp: number): string {
  return new Date(timestamp).toLocaleTimeString();
}

function onSelectItem(id: string): void {
  selectedId.value = id;
  emit('update:selectedId', id);
}

// ========== 滚动位置记录与恢复 ==========

const eventListRef = ref<HTMLDivElement | null>(null);
const eventDetailRef = ref<HTMLDivElement | null>(null);

const savedEventListTop = ref(0);
const savedEventDetailTop = ref(0);

function emitScroll(): void {
  emit('scroll', savedEventListTop.value, savedEventDetailTop.value);
}

function onEventListScroll(): void {
  if (eventListRef.value) {
    savedEventListTop.value = eventListRef.value.scrollTop;
    emitScroll();
  }
}

function onEventDetailScroll(): void {
  if (eventDetailRef.value) {
    savedEventDetailTop.value = eventDetailRef.value.scrollTop;
    emitScroll();
  }
}

onMounted(() => {
  if (props.initialEventListScrollTop !== undefined) {
    savedEventListTop.value = props.initialEventListScrollTop;
  }
  if (props.initialEventDetailScrollTop !== undefined) {
    savedEventDetailTop.value = props.initialEventDetailScrollTop;
  }
  if (props.initialSelectedId !== undefined) {
    selectedId.value = props.initialSelectedId;
  }
  nextTick(() => {
    if (eventListRef.value && savedEventListTop.value > 0) {
      eventListRef.value.scrollTop = savedEventListTop.value;
    }
    if (eventDetailRef.value && savedEventDetailTop.value > 0) {
      eventDetailRef.value.scrollTop = savedEventDetailTop.value;
    }
  });
});

onActivated(() => {
  nextTick(() => {
    if (eventListRef.value && savedEventListTop.value > 0) {
      eventListRef.value.scrollTop = savedEventListTop.value;
    }
    if (eventDetailRef.value && savedEventDetailTop.value > 0) {
      eventDetailRef.value.scrollTop = savedEventDetailTop.value;
    }
  });
});
</script>

<style scoped>
.event-inspector {
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
}

.inspector-title {
  font-size: var(--font-size-md);
  font-weight: var(--font-weight-bold);
  color: var(--color-primary);
  padding-bottom: var(--space-xs);
  border-bottom: 1px solid var(--color-border-default);
  flex-shrink: 0;
  margin-bottom: var(--space-sm);
}

.inspector-content {
  display: flex;
  flex: 1;
  overflow: hidden;
  gap: var(--space-sm);
}

/* 左侧事件列表 */
.event-list {
  width: 40%;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: var(--space-xs);
}

.event-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: var(--color-text-tertiary);
}

.event-item {
  padding: var(--space-sm);
  background-color: var(--color-bg-card);
  border: 1px solid transparent;
  border-left: 3px solid var(--color-border-default);
  cursor: pointer;
  transition: all var(--duration-fast);
}

.event-item:hover {
  background-color: var(--color-bg-input);
}

/* 方向颜色定义 */
.event-item.s2c {
  --direction-color: var(--color-info);
}

.event-item.c2s {
  --direction-color: var(--color-success);
}

.event-item.error {
  --direction-color: var(--color-error);
}

/* 左侧边框始终显示方向颜色 */
.event-item.s2c,
.event-item.c2s,
.event-item.error {
  border-left-color: var(--direction-color);
}

/* 选中时其他三边也显示方向颜色 */
.event-item.s2c.active,
.event-item.c2s.active,
.event-item.error.active {
  background-color: var(--color-bg-container);
  border-top-color: var(--direction-color);
  border-right-color: var(--direction-color);
  border-bottom-color: var(--direction-color);
}

.event-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--space-xs);
}

.event-title {
  font-size: var(--font-size-sm);
  font-weight: var(--font-weight-bold);
  color: var(--color-text-primary);
}

.event-time {
  font-size: var(--font-size-xs);
  color: var(--color-text-secondary);
}

.event-subtitle {
  font-size: var(--font-size-xs);
  color: var(--color-text-secondary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  font-family: var(--font-family-mono);
}

/* 右侧详情 */
.event-detail {
  flex: 1;
  overflow: auto;
  background-color: var(--color-bg-card);
  border-radius: var(--radius-sm);
  padding: var(--space-sm);
}

.detail-content {
  height: 100%;
}

.detail-content :deep(pre) {
  margin: 0;
  background-color: transparent;
}

.detail-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: var(--color-text-tertiary);
}

.empty-text {
  font-size: var(--font-size-sm);
}
</style>
