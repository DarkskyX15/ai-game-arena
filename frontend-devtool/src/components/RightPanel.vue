<template>
  <div class="right-panel-container">
    <!-- 面板内容 - 固定宽度容器 -->
    <div class="panel-content-wrapper">
      <div class="panel-content">
        <!-- 左右两栏布局 -->
        <div class="content-row">
          <!-- 左栏 -->
          <div class="content-column left-column">
            <!-- 上部：服务端通讯事件列表 -->
            <div class="left-top-section">
              <div class="section-header">服务端通讯事件列表</div>
              <div class="event-list-section">
                <div class="event-list-wrapper">
                  <div class="event-list-compact">
                    <div v-for="event in serverEvents" :key="event.id" class="event-card"
                      :class="event.direction.toLowerCase()" @click="selectedEvent = event">
                      <div class="event-card-header">
                        <span class="event-type">{{ event.type }}</span>
                        <span class="event-time">{{ formatTime(event.timestamp) }}</span>
                      </div>
                      <div class="event-card-preview">{{ getEventPreview(event) }}</div>
                    </div>
                  </div>
                </div>
                <div class="event-detail-panel" v-if="selectedEvent">
                  <highlightjs language="json" :code="JSON.stringify(selectedEvent, null, 2)" />
                </div>
                <div class="event-detail-placeholder" v-else>单击卡片展示完整消息包体内容</div>
              </div>
            </div>

            <!-- 下部：Server 控制台输出 -->
            <div class="left-bottom-section">
              <div class="section-header">Server 控制台输出</div>
              <div class="console-output">
                <div v-for="(log, index) in consoleLogs" :key="index" class="log-line">
                  <span class="log-time">{{ formatTime(log.timestamp) }}</span>
                  <span class="log-level" :class="log.level">{{ log.level.toUpperCase() }}</span>
                  <span class="log-message">{{ log.message }}</span>
                </div>
              </div>
            </div>
          </div>

          <!-- 右栏 -->
          <div class="content-column right-column">
            <!-- 上部：管理 API 模拟 -->
            <div class="right-top-section">
              <div class="section-header">管理 API 模拟 (SystemEvent)</div>
              <div class="api-simulator-content">
                <div class="api-left">
                  <div class="api-type-list">
                    <div v-for="type in eventTypes" :key="type" class="api-type-item"
                      :class="{ active: selectedEventType === type }" @click="selectedEventType = type">
                      {{ type }}
                    </div>
                  </div>
                </div>
                <div class="api-right">
                  <div class="api-editor">
                    <textarea v-model="eventData" class="event-data" placeholder="消息体 JSON"></textarea>
                  </div>
                  <div class="api-actions">
                    <button class="action-btn" @click="sendEvent">发送</button>
                  </div>
                  <div class="api-shortcuts">
                    <div class="shortcuts-title">快捷操作</div>
                    <div class="shortcuts-list">
                      <button class="shortcut-btn" @click="loadPreset('default')">默认</button>
                      <button class="shortcut-btn" @click="loadPreset('empty')">清空</button>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <!-- 下部：Server 状态可视化 -->
            <div class="right-bottom-section">
              <div class="section-header">Server 状态可视化</div>
              <div class="state-visualization">
                <div class="state-left">
                  <div class="state-info">
                    <div class="info-row">
                      <span class="label">GameID:</span>
                      <span class="value">{{ gameState.gameId }}</span>
                    </div>
                    <div class="info-row">
                      <span class="label">Status:</span>
                      <span class="value">{{ gameState.status }}</span>
                    </div>
                    <div class="info-row">
                      <span class="label">Players:</span>
                      <span class="value">{{ gameState.players.length }}</span>
                    </div>
                  </div>
                </div>
                <div class="state-right">
                  <div class="state-json-panel">
                    <highlightjs language="json" :code="JSON.stringify(gameState, null, 2)" />
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue';
import type { DevEvent, GameState } from '@/types';

const selectedEvent = ref<DevEvent | null>(null);
const selectedEventType = ref('add_player');
const eventData = ref('{}');

const eventTypes = ['add_player', 'start_game', 'kick_player', 'pause_game', 'resume_game'];

const serverEvents = ref<DevEvent[]>([
  { id: '1', type: 'player_joined', direction: 'S2C', timestamp: Date.now(), data: { playerId: 'p1' } },
  { id: '2', type: 'game_started', direction: 'S2C', timestamp: Date.now() - 1000, data: {} },
  { id: '3', type: 'player_action', direction: 'C2S', timestamp: Date.now() - 2000, data: { action: 'move' } },
  { id: '4', type: 'error', direction: 'Error', timestamp: Date.now() - 3000, data: { message: 'Invalid move' } },
]);

const gameState = ref<GameState>({
  gameId: 'game-001',
  status: 'playing',
  players: [
    { id: 'p1', nickname: 'Player 1' },
    { id: 'p2', nickname: 'Player 2' }
  ],
  config: {}
});

const consoleLogs = ref([
  { timestamp: Date.now(), level: 'info', message: 'Server started' },
  { timestamp: Date.now() - 1000, level: 'info', message: 'Player 1 joined' },
  { timestamp: Date.now() - 2000, level: 'warn', message: 'Waiting for players...' },
  { timestamp: Date.now() - 3000, level: 'error', message: 'Connection timeout' },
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

function sendEvent() {
  console.log('Sending event:', selectedEventType.value, eventData.value);
}

function loadPreset(preset: string) {
  if (preset === 'default') {
    eventData.value = JSON.stringify({ playerId: 'p1', nickname: 'Player' }, null, 2);
  } else if (preset === 'empty') {
    eventData.value = '{}';
  }
}

// 初始化默认数据
watch(selectedEventType, (type) => {
  if (type === 'add_player') {
    eventData.value = JSON.stringify({ playerId: '', nickname: '' }, null, 2);
  } else if (type === 'kick_player') {
    eventData.value = JSON.stringify({ playerId: '' }, null, 2);
  } else {
    eventData.value = '{}';
  }
}, { immediate: true });
</script>

<style scoped>
.right-panel-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  background-color: var(--color-bg-panel);
  position: relative;
}

.panel-content-wrapper {
  flex: 1;
  position: relative;
  overflow: hidden;
}

.panel-content {
  position: absolute;
  top: 0;
  right: 0;
  width: 66.67vw;
  height: 100%;
  overflow: hidden;
}

.content-row {
  display: flex;
  width: 100%;
  height: 100%;
}

.content-column {
  flex: 1;
  display: flex;
  flex-direction: column;
  padding: var(--space-md);
  gap: var(--space-md);
  overflow: hidden;
}

.content-column:first-child {
  border-right: 1px solid var(--color-border-default);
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

.left-bottom-section {
  height: 30%;
  max-height: 200px;
  min-height: 120px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  flex-shrink: 0;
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
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  min-height: 0;
}

/* 区块标题 */
.section-header {
  font-size: var(--font-size-md);
  font-weight: var(--font-weight-bold);
  color: var(--color-primary);
  padding-bottom: var(--space-xs);
  border-bottom: 1px solid var(--color-border-default);
  flex-shrink: 0;
  margin-bottom: var(--space-sm);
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
  border-left-color: var(--color-info);
}

.event-card.c2s {
  border-left-color: var(--color-success);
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
  margin-bottom: var(--space-xs);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* 事件详情面板 */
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
  width: 30px;
  text-align: center;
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

/* API 模拟器 */
.api-simulator-content {
  display: flex;
  flex: 1;
  gap: var(--space-sm);
  overflow: hidden;
}

.api-left {
  width: 30%;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.api-type-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-xs);
  overflow-y: auto;
  flex: 1;
}

.api-type-item {
  padding: var(--space-sm) var(--space-md);
  background-color: var(--color-bg-card);
  cursor: pointer;
  font-size: var(--font-size-sm);
  transition: background-color var(--duration-fast), color var(--duration-fast);
  border-left: 3px solid transparent;
}

.api-type-item:hover {
  background-color: var(--color-secondary);
}

.api-type-item.active {
  background-color: var(--color-primary);
  border-left-color: var(--color-border-accent);
}

.api-right {
  width: 70%;
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
  overflow: hidden;
}

.api-editor {
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.event-data {
  flex: 1;
  padding: var(--space-md);
  background-color: var(--color-bg-input);
  border: 1px solid var(--color-border-accent);
  color: var(--color-text-primary);
  font-family: monospace;
  resize: none;
  font-size: var(--font-size-sm);
  border-radius: var(--radius-sm);
  outline: none;
}

.event-data:focus {
  border-color: var(--color-primary-hover);
}

.api-actions {
  display: flex;
  gap: var(--space-sm);
}

.action-btn {
  padding: var(--space-sm) var(--space-lg);
  background-color: var(--color-primary);
  border: none;
  color: var(--color-text-primary);
  cursor: pointer;
  border-radius: var(--radius-sm);
  transition: background-color var(--duration-fast), color var(--duration-fast);
  font-size: var(--font-size-sm);
  flex: 1;
}

.action-btn:hover {
  background-color: var(--color-primary-hover);
}

.api-shortcuts {
  background-color: var(--color-bg-card);
  padding: var(--space-md);
  border-radius: var(--radius-sm);
}

.shortcuts-title {
  font-size: var(--font-size-sm);
  color: var(--color-text-secondary);
  margin-bottom: var(--space-sm);
}

.shortcuts-list {
  display: flex;
  gap: var(--space-sm);
}

.shortcut-btn {
  padding: var(--space-xs) var(--space-md);
  background-color: var(--color-bg-panel);
  border: 1px solid var(--color-border-accent);
  color: var(--color-text-primary);
  cursor: pointer;
  border-radius: var(--radius-sm);
  font-size: var(--font-size-xs);
  transition: background-color var(--duration-fast), color var(--duration-fast);
}

.shortcut-btn:hover {
  background-color: var(--color-secondary);
}

/* 状态可视化 */
.state-visualization {
  display: flex;
  flex: 1;
  gap: var(--space-sm);
  overflow: hidden;
}

.state-left {
  width: 30%;
  overflow: hidden;
}

.state-info {
  display: flex;
  flex-direction: column;
  gap: var(--space-xs);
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

.state-right {
  width: 70%;
  overflow: hidden;
}

.state-json-panel {
  background-color: var(--color-bg-card);
  height: 100%;
  overflow: auto;
  padding: var(--space-md);
}

.state-json-panel :deep(pre) {
  margin: 0;
  white-space: pre;
  min-width: max-content;
}
</style>
