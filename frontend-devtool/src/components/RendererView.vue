<template>
  <div class="renderer-view">
    <div class="view-content">
      <!-- 左栏 -->
      <div class="content-column left-column">
        <!-- 上部：客户端事件观察 -->
        <div class="left-top-section">
          <div class="section-header">客户端事件观察</div>
          <div class="event-filter-section">
            <div class="filter-desc">选择一个或多个事件类型标签以在列表中排除该事件</div>
            <div class="event-type-selector">
              <span v-for="type in eventTypes" :key="type" class="type-tag"
                :class="{ excluded: excludedTypes.has(type) }" @click="toggleExcludeType(type)">
                {{ type }}
              </span>
            </div>
          </div>
          <div class="event-observer">
            <div class="event-list-small">
              <div v-for="event in displayedEvents" :key="event.id" class="event-item-small"
                @click="selectedEvent = event">
                {{ event.type }}
              </div>
            </div>
            <div class="event-detail">
              <highlightjs v-if="selectedEvent" language="json" :code="JSON.stringify(selectedEvent, null, 2)" />
              <div v-else class="placeholder">选中事件的信息展示</div>
            </div>
          </div>
        </div>

        <!-- 中部：Renderer 的状态 -->
        <div class="left-middle-section">
          <div class="section-header">Renderer 的状态</div>
          <div class="state-container">
            <div class="state-left">
              <div class="state-basic">
                <div class="info-row">
                  <span class="label">PlayerID:</span>
                  <span class="value">{{ rendererState.playerId }}</span>
                </div>
                <div class="info-row">
                  <span class="label">GameID:</span>
                  <span class="value">{{ rendererState.gameId }}</span>
                </div>
                <div class="info-row">
                  <span class="label">Mode:</span>
                  <span class="value">{{ rendererState.mode }}</span>
                </div>
              </div>
              <div class="state-filtered">
                <highlightjs language="json" :code="JSON.stringify(rendererState.filteredState, null, 2)" />
              </div>
            </div>
            <div class="state-right">
              <div class="state-full">
                <highlightjs language="json" :code="JSON.stringify(rendererState, null, 2)" />
              </div>
            </div>
          </div>
        </div>

        <!-- 下部：Renderer 状态控制 -->
        <div class="left-bottom-section">
          <div class="section-header">Renderer 状态控制</div>
          <div class="control-buttons">
            <button class="control-btn" @click="disconnect">断开连接</button>
            <button class="control-btn" @click="reconnect">重新连接</button>
            <button class="control-btn danger" @click="reset">重置</button>
          </div>
        </div>
      </div>

      <!-- 右栏 -->
      <div class="content-column right-column">
        <!-- 上部：Renderer 通讯事件列表 -->
        <div class="right-top-section">
          <div class="section-header">Renderer 通讯事件列表</div>
          <div class="event-list-section">
            <div class="event-list-wrapper">
              <div class="event-list-compact">
                <div v-for="event in rendererEvents" :key="event.id" class="event-card"
                  :class="event.direction.toLowerCase()" @click="selectedRendererEvent = event">
                  <div class="event-card-header">
                    <span class="event-type">{{ event.type }}</span>
                    <span class="event-time">{{ formatTime(event.timestamp) }}</span>
                  </div>
                  <div class="event-card-preview">{{ getEventPreview(event) }}</div>
                </div>
              </div>
            </div>
            <div class="event-detail-panel" v-if="selectedRendererEvent">
              <highlightjs language="json" :code="JSON.stringify(selectedRendererEvent, null, 2)" />
            </div>
            <div class="event-detail-placeholder" v-else>单击卡片展示完整消息包体内容</div>
          </div>
        </div>

        <!-- 下部：Renderer 控制台输出 -->
        <div class="right-bottom-section">
          <div class="section-header">Renderer 控制台输出</div>
          <div class="console-output">
            <div v-for="(log, index) in rendererLogs" :key="index" class="log-line">
              <span class="log-time">{{ formatTime(log.timestamp) }}</span>
              <span class="log-level" :class="log.level">{{ log.level.toUpperCase() }}</span>
              <span class="log-message">{{ log.message }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue';
import type { DevEvent } from '@/types';

const eventTypes = ref(['join', 'action', 'state_update', 'error']);
const excludedTypes = ref<Set<string>>(new Set());
const selectedEvent = ref<DevEvent | null>(null);
const selectedRendererEvent = ref<DevEvent | null>(null);

const clientEvents = ref<DevEvent[]>([
  { id: '1', type: 'join', direction: 'C2S', timestamp: Date.now(), data: { playerId: 'p1' } },
  { id: '2', type: 'action', direction: 'C2S', timestamp: Date.now() - 1000, data: { action: 'move' } },
  { id: '3', type: 'state_update', direction: 'S2C', timestamp: Date.now() - 2000, data: { state: {} } },
]);

// 显示所有事件，但排除选中的类型
const displayedEvents = computed(() => {
  return clientEvents.value.filter((e: DevEvent) => !excludedTypes.value.has(e.type));
});

function toggleExcludeType(type: string) {
  if (excludedTypes.value.has(type)) {
    excludedTypes.value.delete(type);
  } else {
    excludedTypes.value.add(type);
  }
}

const rendererState = ref({
  playerId: 'player-000000000000001',
  gameId: 'game-001',
  mode: 'player',
  filteredState: {
    currentPlayer: 'player-001',
    board: [[0, 0, 0], [0, 0, 0], [0, 0, 0]],
    status: 'playing'
  }
});

const rendererEvents = ref<DevEvent[]>([
  { id: '1', type: 'state_update', direction: 'S2C', timestamp: Date.now(), data: { state: { turn: 1 } } },
  { id: '2', type: 'player_action', direction: 'C2S', timestamp: Date.now() - 500, data: { position: [0, 1] } },
  { id: '3', type: 'game_over', direction: 'S2C', timestamp: Date.now() - 1000, data: { winner: 'X' } },
]);

const rendererLogs = ref([
  { timestamp: Date.now(), level: 'info', message: 'Renderer initialized' },
  { timestamp: Date.now() - 1000, level: 'info', message: 'State updated' },
  { timestamp: Date.now() - 2000, level: 'warn', message: 'Waiting for state...' },
  { timestamp: Date.now() - 3000, level: 'error', message: 'Connection failed' },
]);

function formatTime(timestamp: number): string {
  return new Date(timestamp).toLocaleTimeString();
}

function getEventPreview(event: DevEvent): string {
  if (event.data && Object.keys(event.data).length > 0) {
    const preview = JSON.stringify(event.data).slice(0, 50);
    return preview.length >= 50 ? preview + '...' : preview;
  }
  return '{}';
}

function disconnect() {
  console.log('Disconnecting...');
}

function reconnect() {
  console.log('Reconnecting...');
}

function reset() {
  console.log('Resetting...');
}
</script>

<style scoped>
.renderer-view {
  width: 66.67vw;
  height: 100%;
  overflow: hidden;
}

.view-content {
  display: flex;
  width: 100%;
  height: 100%;
  overflow: hidden;
}

.content-column {
  width: 50%;
  display: flex;
  flex-direction: column;
  padding: var(--space-md);
  gap: var(--space-md);
  overflow: hidden;
}

.content-column:first-child {
  border-right: 1px solid var(--color-border-default);
}

.section-header {
  font-size: var(--font-size-md);
  font-weight: var(--font-weight-bold);
  color: var(--color-primary);
  margin-bottom: var(--space-sm);
  padding-bottom: var(--space-xs);
  border-bottom: 1px solid var(--color-border-default);
  flex-shrink: 0;
}

/* 左栏布局 */
.left-column {
  display: flex;
  flex-direction: column;
}

.left-top-section {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  min-height: 0;
}

.left-middle-section {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  min-height: 0;
}

.left-bottom-section {
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  margin-left: 64px;
}

/* 客户端事件观察 */
.event-filter-section {
  background-color: var(--color-bg-card);
  padding: var(--space-md);
  margin-bottom: var(--space-sm);
}

.filter-desc {
  font-size: var(--font-size-xs);
  color: var(--color-text-secondary);
  margin-bottom: var(--space-sm);
}

.event-type-selector {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-sm);
}

.type-tag {
  padding: var(--space-sm) var(--space-md);
  background-color: var(--color-bg-panel);
  border: 1px solid var(--color-border-default);
  cursor: pointer;
  transition: background-color var(--duration-fast), color var(--duration-fast), border-color var(--duration-fast);
  font-size: var(--font-size-sm);
}

.type-tag:hover {
  background-color: var(--color-secondary);
}

.type-tag.excluded {
  background-color: var(--color-bg-container);
  border-color: var(--color-error);
  color: var(--color-text-muted);
  text-decoration: line-through;
}

.event-observer {
  display: flex;
  gap: var(--space-sm);
  flex: 1;
  overflow: hidden;
  min-height: 0;
}

.event-list-small {
  width: 110px;
  overflow-y: auto;
  background-color: var(--color-bg-card);
  padding: var(--space-sm);
}

.event-item-small {
  padding: var(--space-sm) var(--space-md);
  cursor: pointer;
  font-size: var(--font-size-sm);
}

.event-item-small:hover {
  background-color: var(--color-secondary);
}

.event-detail {
  flex: 1;
  background-color: var(--color-bg-card);
  padding: var(--space-md);
  overflow: auto;
}

.event-detail pre {
  font-size: var(--font-size-sm);
  color: var(--color-text-primary);
  margin: 0;
}

.placeholder {
  color: var(--color-text-muted);
  font-size: var(--font-size-sm);
}

/* Renderer 状态 */
.state-container {
  display: flex;
  flex: 1;
  gap: var(--space-sm);
  overflow: hidden;
}

.state-left {
  width: 50%;
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
  overflow: hidden;
}

.state-basic {
  background-color: var(--color-bg-card);
  padding: var(--space-md);
}

.info-row {
  display: flex;
  justify-content: space-between;
  padding: var(--space-sm) 0;
  border-bottom: 1px solid var(--color-border-default);
  font-size: var(--font-size-sm);
}

.info-row .label {
  color: var(--color-text-secondary);
}

.info-row .value {
  color: var(--color-text-primary);
  font-weight: var(--font-weight-normal);
}

.state-filtered {
  flex: 1;
  background-color: var(--color-bg-card);
  padding: var(--space-md);
  overflow: auto;
}

.state-filtered :deep(pre) {
  margin: 0;
  white-space: pre;
  min-width: max-content;
}

.state-right {
  width: 50%;
  overflow: hidden;
}

.state-full {
  background-color: var(--color-bg-card);
  height: 100%;
  padding: var(--space-md);
  overflow: auto;
}

.state-full :deep(pre) {
  margin: 0;
  white-space: pre;
  min-width: max-content;
}

/* 状态控制 */
.control-buttons {
  display: flex;
  gap: var(--space-sm);
}

.control-btn {
  padding: var(--space-sm) var(--space-lg);
  background-color: var(--color-bg-panel);
  border: 1px solid var(--color-border-accent);
  color: var(--color-text-primary);
  cursor: pointer;
  border-radius: var(--radius-sm);
  transition: background-color var(--duration-fast), border-color var(--duration-fast), color var(--duration-fast);
  font-size: var(--font-size-sm);
  flex: 1;
}

.control-btn:hover {
  background-color: var(--color-secondary);
}

.control-btn.danger {
  background-color: var(--color-primary);
  border-color: var(--color-primary);
}

/* 右栏布局 */
.right-column {
  display: flex;
  flex-direction: column;
}

.right-top-section {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  min-height: 0;
}

.right-bottom-section {
  height: 30%;
  max-height: 200px;
  min-height: 120px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  flex-shrink: 0;
}

/* 事件列表区域 */
.event-list-section {
  display: flex;
  flex: 1;
  gap: var(--space-sm);
  overflow: hidden;
}

.event-list-wrapper {
  width: 40%;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.event-list-compact {
  display: flex;
  flex-direction: column;
  gap: var(--space-xs);
  overflow-y: auto;
  flex: 1;
}

.event-card {
  padding: var(--space-md);
  background-color: var(--color-bg-card);
  cursor: pointer;
  transition: background-color var(--duration-fast), color var(--duration-fast);
  border-left: 3px solid transparent;
}

.event-card:hover {
  background-color: var(--color-secondary);
}

.event-card.s2c {
  border-left-color: var(--color-success);
}

.event-card.c2s {
  border-left-color: var(--color-info);
}

.event-card.error {
  border-left-color: var(--color-error);
}

.event-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--space-xs);
}

.event-type {
  color: var(--color-text-primary);
  font-weight: var(--font-weight-bold);
  font-size: var(--font-size-sm);
}

.event-time {
  color: var(--color-text-secondary);
  font-size: var(--font-size-xs);
}

.event-card-preview {
  color: var(--color-text-muted);
  font-size: var(--font-size-xs);
  font-family: monospace;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.event-detail-panel {
  width: 60%;
  background-color: var(--color-bg-card);
  overflow: auto;
  padding: var(--space-md);
}

.event-detail-panel :deep(pre) {
  margin: 0;
  white-space: pre;
  min-width: max-content;
}

.event-detail-placeholder {
  width: 60%;
  background-color: var(--color-bg-card);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--color-text-muted);
  font-size: var(--font-size-sm);
}

/* 控制台输出 */
.console-output {
  flex: 1;
  overflow-y: auto;
  font-family: monospace;
  font-size: var(--font-size-sm);
  background-color: var(--color-bg-card);
  padding: var(--space-md);
}

.log-line {
  display: flex;
  gap: var(--space-sm);
  padding: var(--space-xs) 0;
  border-bottom: 1px solid var(--color-border-default);
}

.log-time {
  color: var(--color-text-secondary);
  font-size: var(--font-size-xs);
  flex-shrink: 0;
}

.log-level {
  font-weight: var(--font-weight-bold);
  font-size: var(--font-size-xs);
  flex-shrink: 0;
  width: 50px;
}

.log-level.info {
  color: var(--color-info);
}

.log-level.warn {
  color: var(--color-warning);
}

.log-level.error {
  color: var(--color-error);
}

.log-message {
  color: var(--color-text-primary);
}
</style>
