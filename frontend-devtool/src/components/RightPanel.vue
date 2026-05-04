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
              <EventInspector
                title="服务端事件列表"
                :events="inspectorEvents"
              />
            </div>

            <!-- 下部：控制台输出（标签页切换） -->
            <div class="left-bottom-section">
              <div class="log-tabs-header">
                <LogTab
                  v-for="tab in logTabs"
                  :key="tab.key"
                  :label="tab.label"
                  :is-active="activeLogTab === tab.key"
                  :log-count="getLogCount(tab.key)"
                  @click="activeLogTab = tab.key"
                />
              </div>
              <div class="log-viewer-container">
                <KeepAlive>
                  <LogViewer v-if="activeLogTab === 'game'" :logs="wsStore.gameLogs" key="game" />
                  <LogViewer v-else-if="activeLogTab === 'server'" :logs="wsStore.serverLogs" key="server" />
                  <LogViewer v-else-if="activeLogTab === 'renderer'" :logs="wsStore.rendererLogs" key="renderer" />
                  <LogViewer v-else-if="activeLogTab === 'devserver'" :logs="wsStore.devServerLogs" key="devserver" />
                </KeepAlive>
              </div>
            </div>
          </div>

          <!-- 右栏 -->
          <div class="content-column right-column">
            <!-- 上部：管理 API 模拟 -->
            <div class="right-top-section">
              <div class="section-header">事件模拟</div>
              <div class="api-simulator-content">
                <div class="api-left">
                  <GroupedList
                    v-model="selectedEventType"
                    :items="eventTypes"
                    @update:model-value="updateSelectedGroup"
                  />
                </div>
                <div class="api-right">
                  <div class="api-editor">
                    <CodeMirrorEditor v-model="eventData" language="json" />
                  </div>
                  <div class="api-actions">
                    <button class="action-btn" @click="sendEvent">发送</button>
                  </div>
                </div>
              </div>
            </div>

            <!-- 下部：Server 状态可视化 -->
            <div class="right-bottom-section">
              <StateInspector
                title="服务端游戏状态"
                refreshable
                @refresh="wsStore.requestState()"
                :info-data="serverStateInfoData"
                :state-data="wsStore.gameState?.state"
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, computed } from 'vue';
import { useWebSocketStore } from '@/stores/websocket';
import CodeMirrorEditor from './CodeMirrorEditor.vue';
import LogViewer from './LogViewer.vue';
import LogTab from './LogTab.vue';
import GroupedList from './GroupedList.vue';
import EventInspector, { type InspectorEvent } from './EventInspector.vue';
import StateInspector from './StateInspector.vue';
import { DevEvent } from '@/types';

// 事件类型定义
interface EventTypeItem {
  key: string;
  label: string;
  group: 'system' | 'game' | 'custom';
}

const wsStore = useWebSocketStore();

const selectedEventType = ref('start_game');
const selectedEventGroup = ref<'system' | 'game' | 'custom'>('system');
const eventData = ref('{}');

// server_descriptor 驱动的状态速查数据
const serverStateInfoData = computed(() => {
  const baseData: Record<string, string | number> = {
    GameID: wsStore.gameState?.game_id || '-',
    Status: wsStore.gameState?.status || '-',
    Version: wsStore.gameState?.version ?? 0,
    Players: wsStore.gameState?.players?.length || 0,
  };
  const desc = wsStore.markers?.server_descriptor;
  if (desc) {
    const state = wsStore.gameState?.state ?? {};
    for (const [key, label] of desc) {
      const val = state[key];
      if (val !== undefined && val !== null) {
        baseData[label] = typeof val === 'object' ? JSON.stringify(val) : String(val);
      } else {
        baseData[label] = '-';
      }
    }
  }
  return baseData;
});

// 将 gameCommEvents 转换为 InspectorEvent 格式
const inspectorEvents = computed<InspectorEvent[]>(() => {
  return wsStore.gameCommEvents.map(event => ({
    id: event.id,
    title: event.type,
    subtitle: getSubtitle(event),
    timestamp: event.timestamp,
    direction: event.direction,
    data: event.data,
  }));
});

function getSubtitle(event: DevEvent): string {
  if (!event.source) return '-';
  else {
    let prefix = 'Err ';
    if (event.direction === 'S2C') prefix = 'to ';
    else if (event.direction === 'C2S') prefix = 'from ';
    return prefix + event.source;
  }
}

// 日志标签页
const activeLogTab = ref<'game' | 'server' | 'renderer' | 'devserver'>('game');
const logTabs = [
  { key: 'game' as const, label: 'GameLogic' },
  { key: 'server' as const, label: 'ServerRunner' },
  { key: 'renderer' as const, label: 'RendererRunner' },
  { key: 'devserver' as const, label: 'DevServer' },
];

function getLogCount(tabKey: string): number {
  switch (tabKey) {
    case 'game':
      return wsStore.gameLogs.length;
    case 'server':
      return wsStore.serverLogs.length;
    case 'renderer':
      return wsStore.rendererLogs.length;
    case 'devserver':
      return wsStore.devServerLogs.length;
    default:
      return 0;
  }
}

const BUILTIN_SYSTEM_EVENTS: EventTypeItem[] = [
  { key: 'start_game', label: 'start_game', group: 'system' },
  { key: 'force_stop', label: 'force_stop', group: 'system' },
  { key: 'force_pause', label: 'force_pause', group: 'system' },
  { key: 'force_end', label: 'force_end', group: 'system' },
  { key: 'add_player', label: 'add_player', group: 'system' },
  { key: 'kick_player', label: 'kick_player', group: 'system' },
  { key: 'player_disconnect', label: 'player_disconnect', group: 'system' },
  { key: 'player_reconnect', label: 'player_reconnect', group: 'system' },
];

const CUSTOM_GAME_EVENT: EventTypeItem = { key: 'custom', label: 'custom', group: 'custom' };

// 事件类型列表（系统内置 + markers game_actions + custom）
const eventTypes = computed<EventTypeItem[]>(() => {
  const gameActions = wsStore.markers?.game_actions;
  if (gameActions) {
    const gameEvents: EventTypeItem[] = Object.keys(gameActions).map(key => ({
      key,
      label: key,
      group: 'game' as const,
    }));
    return [...BUILTIN_SYSTEM_EVENTS, ...gameEvents, CUSTOM_GAME_EVENT];
  }
  return [...BUILTIN_SYSTEM_EVENTS, CUSTOM_GAME_EVENT];
});

// 根据选中的 key 获取 group
function updateSelectedGroup(key: string) {
  const item = eventTypes.value.find(t => t.key === key);
  if (item) {
    selectedEventGroup.value = item.group;
  }
}

function sendEvent() {
  try {
    const data = JSON.parse(eventData.value);
    if (selectedEventGroup.value === 'system') {
      wsStore.controlGame('system_event', { event_type: selectedEventType.value, data });
    } else if (selectedEventGroup.value === 'game') {
      wsStore.controlGame('game_event', data);
    } else {
      wsStore.controlGame('game_event', data);
    }
  } catch (e) {
    console.error('[RightPanel] JSON parse error:', e);
  }
}

function applyEventDefault(type: string) {
  const gameActions = wsStore.markers?.game_actions;
  if (gameActions && gameActions[type]) {
    eventData.value = JSON.stringify({
      player_id: '',
      event_type: type,
      data: gameActions[type],
    }, null, 2);
    return;
  }
  if (type === 'start_game') {
    eventData.value = JSON.stringify({}, null, 2);
  } else if (type === 'force_stop') {
    eventData.value = JSON.stringify({ reason: '' }, null, 2);
  } else if (type === 'force_pause') {
    eventData.value = JSON.stringify({}, null, 2);
  } else if (type === 'force_end') {
    eventData.value = JSON.stringify({ reason: '' }, null, 2);
  } else if (type === 'add_player') {
    eventData.value = JSON.stringify({ player_id: '', nickname: '' }, null, 2);
  } else if (type === 'kick_player') {
    eventData.value = JSON.stringify({ player_id: '' }, null, 2);
  } else if (type === 'player_disconnect') {
    eventData.value = JSON.stringify({ player_id: '' }, null, 2);
  } else if (type === 'player_reconnect') {
    eventData.value = JSON.stringify({ player_id: '' }, null, 2);
  } else if (type === 'update_config') {
    eventData.value = JSON.stringify({ config: {} }, null, 2);
  } else if (type === 'custom') {
    eventData.value = JSON.stringify({ player_id: '', event_type: '', data: {} }, null, 2);
  } else {
    eventData.value = '{}';
  }
}

watch(selectedEventType, (type) => {
  applyEventDefault(type);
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
  height: 45%;
  max-height: 350px;
  min-height: 180px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  flex-shrink: 0;
}

/* 日志标签页 */
.log-tabs-header {
  display: flex;
  gap: var(--space-xs);
  padding: var(--space-xs) 0;
  border-bottom: 1px solid var(--color-border-default);
  flex-shrink: 0;
}

/* 日志查看器容器 */
.log-viewer-container {
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.log-viewer-container :deep(.console-output) {
  height: 100%;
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

/* 事件检查器 */
.left-top-section :deep(.event-inspector) {
  height: 100%;
}

/* 控制台输出 */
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

.api-left :deep(.grouped-list) {
  flex: 1;
  overflow-y: auto;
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
  border: 1px solid var(--color-border-accent);
  border-radius: var(--radius-sm);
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

/* 状态检查器 */
.right-bottom-section :deep(.state-inspector) {
  height: 100%;
}
</style>
