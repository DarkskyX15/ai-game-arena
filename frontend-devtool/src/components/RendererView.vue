<template>
  <div class="renderer-view">
    <div class="view-content">
      <!-- 左栏 -->
      <div class="content-column left-column">
        <!-- 上部：客户端事件观察/模拟 -->
        <div class="left-top-section">
          <!-- 标题栏带切换按钮 -->
          <div class="section-header-with-toggle">
            <span class="section-title">客户端事件</span>
            <button class="toggle-btn" @click="toggleClientEventMode">
              {{ clientEventMode === 'observe' ? '切换到发送' : '切换到接收' }}
            </button>
          </div>

          <!-- 观察模式：使用 EventInspector -->
          <div v-if="clientEventMode === 'observe'" class="client-event-observe">
            <EventInspector
              title=""
              :events="formattedClientEvents"
              :initial-event-list-scroll-top="clientEvtListScrollTop"
              :initial-event-detail-scroll-top="clientEvtDetailScrollTop"
              :initial-selected-id="clientEvtSelectedId"
              @scroll="onClientEventInspectorScroll"
              @update:selected-id="onClientEvtSelectedId"
            />
          </div>

          <!-- 模拟模式：使用 GroupedList + CodeMirrorEditor -->
          <div v-else class="client-event-simulate">
            <div class="simulate-content">
              <div class="simulate-left">
                <GroupedList
                  v-model="selectedClientEventType"
                  :items="clientEventTypes"
                />
              </div>
              <div class="simulate-right">
                <div class="simulate-editor">
                  <CodeMirrorEditor v-model="clientEventData" language="json" />
                </div>
                <div class="simulate-actions">
                  <button class="action-btn secondary" @click="resetClientEventData">重置</button>
                  <button class="action-btn" @click="sendClientEvent">发送</button>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- 中部：Renderer 的状态 -->
        <div class="left-middle-section">
          <StateInspector
            title="Renderer 状态显示"
            :info-data="stateInfoData"
            :state-data="instanceData?.filteredState"
            refreshable
            @refresh="handleRefreshFilteredState"
          />
        </div>

        <!-- 下部：Renderer 连接控制 -->
        <div class="left-bottom-section">
          <div class="section-header">Renderer 连接控制</div>
          <div class="control-buttons">
            <button class="control-btn" @click="disconnect">断开连接</button>
            <button class="control-btn" @click="reconnect">重新连接</button>
          </div>
        </div>
      </div>

      <!-- 右栏 -->
      <div class="content-column right-column">
        <!-- 上部：Renderer 通讯事件列表 -->
        <div class="right-top-section">
          <EventInspector
            title="Renderer 通讯事件列表"
            :events="formattedRendererEvents"
          />
        </div>

        <!-- 下部：Renderer 控制台输出 -->
        <div class="right-bottom-section">
          <div class="section-header">Renderer 控制台输出</div>
          <LogViewer :logs="instanceData?.rendererLogs || []" />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue';
import { useRendererTabsStore } from '@/stores/rendererTabs';
import { useWebSocketStore } from '@/stores/websocket';
import type { DevEvent } from '@/types';
import type { InspectorEvent } from './EventInspector.vue';
import LogViewer from './LogViewer.vue';
import EventInspector from './EventInspector.vue';
import StateInspector from './StateInspector.vue';
import GroupedList from './GroupedList.vue';
import CodeMirrorEditor from './CodeMirrorEditor.vue';

// 客户端事件类型定义
interface ClientEventTypeItem {
  key: string;
  label: string;
  group: 'game' | 'system' | 'custom';
}

// Props
const props = defineProps<{
  instanceId: string;
}>();

// Store
const rendererStore = useRendererTabsStore();
const wsStore = useWebSocketStore();

// 获取当前实例数据
const instanceData = computed(() => rendererStore.getInstance(props.instanceId));
const playerId = computed(() => instanceData.value?.playerId || '');

// StateInspector 的信息数据
const stateInfoData = computed(() => {
  const baseData: Record<string, string | number> = {
    PlayerID: instanceData.value?.playerId || '-',
    Nickname: instanceData.value?.nickname || '-',
  };
  const desc = wsStore.markers?.renderer_descriptor;
  if (desc) {
    const state = instanceData.value?.filteredState ?? {};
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

// 客户端事件模式：observe(观察) / simulate(模拟)
const clientEventMode = ref<'observe' | 'simulate'>('observe');

// 切换客户端事件模式
function toggleClientEventMode() {
  clientEventMode.value = clientEventMode.value === 'observe' ? 'simulate' : 'observe';
}

// 观察模式：客户端事件数据
const formattedClientEvents = computed<InspectorEvent[]>(() => {
  return clientEvents.value.map((event: DevEvent) => ({
    id: event.id,
    title: event.type,
    subtitle: getEventPreview(event),
    timestamp: event.timestamp,
    direction: event.direction as 'C2S' | 'S2C' | 'Error',
    data: event.data
  }));
});

const CUSTOM_CLIENT_EVENT: ClientEventTypeItem = { key: 'custom', label: 'custom', group: 'custom' };

const clientEventTypes = computed<ClientEventTypeItem[]>(() => {
  const actions = wsStore.markers?.client_actions;
  if (actions) {
    const eventTypes = Object.entries(actions).map(([key, val]) => ({
      key,
      label: key,
      group: val.group as 'game' | 'system',
    }));
    return [...eventTypes, CUSTOM_CLIENT_EVENT];
  }
  return [CUSTOM_CLIENT_EVENT];
});

const selectedClientEventType = ref(clientEventTypes.value[0]?.key || 'join');
const clientEventData = ref('{}');

// 从 WS store 获取该 player 的客户端事件
const clientEvents = computed(() => {
  return wsStore.rendererClientEvents.get(playerId.value) || [];
});

// 从 WS store 获取该 player 的通讯事件
const rendererEvents = computed(() => {
  return wsStore.rendererCommEvents.get(playerId.value) || [];
});

// 将 rendererEvents 转换为 EventInspector 需要的格式
const formattedRendererEvents = computed<InspectorEvent[]>(() => {
  return rendererEvents.value.map((event: DevEvent) => ({
    id: event.id,
    title: event.type,
    subtitle: getEventPreview(event),
    timestamp: event.timestamp,
    direction: event.direction as 'C2S' | 'S2C' | 'Error',
    data: event.data
  }));
});

// 模拟模式：根据选中的事件类型更新默认数据
function applyClientEventDefault(type: string) {
  const actions = wsStore.markers?.client_actions;
  if (actions && actions[type]) {
    clientEventData.value = JSON.stringify(actions[type].default_data, null, 2);
    return;
  }
  if (type === 'custom') {
    clientEventData.value = JSON.stringify({ event_type: '', data: {} }, null, 2);
    return;
  }
  if (type === 'join') {
    clientEventData.value = JSON.stringify({ game_id: '' }, null, 2);
  } else if (type === 'action') {
    clientEventData.value = JSON.stringify({ action: '', data: {} }, null, 2);
  } else if (type === 'leave') {
    clientEventData.value = JSON.stringify({}, null, 2);
  } else if (type === 'ready') {
    clientEventData.value = JSON.stringify({}, null, 2);
  } else if (type === 'ping') {
    clientEventData.value = JSON.stringify({ timestamp: Date.now() }, null, 2);
  } else {
    clientEventData.value = '{}';
  }
}

watch(selectedClientEventType, (type) => {
  applyClientEventDefault(type);
}, { immediate: true });

function sendClientEvent() {
  try {
    const data = JSON.parse(clientEventData.value);
    if (!playerId.value) {
      console.error('[RendererView] No playerId, cannot send client event');
      return;
    }
    if (selectedClientEventType.value === 'custom') {
      wsStore.controlRenderer(playerId.value, 'act', data);
    } else {
      wsStore.controlRenderer(playerId.value, 'act', {
        event_type: selectedClientEventType.value,
        data,
      });
    }
  } catch (e) {
    console.error('[RendererView] JSON parse error:', e);
  }
}

// 重置客户端事件数据
function resetClientEventData() {
  applyClientEventDefault(selectedClientEventType.value);
}

function getEventPreview(event: DevEvent): string {
  const desc = wsStore.markers?.event_descriptor;
  if (desc && desc[event.type]) {
    const fields = desc[event.type];
    const parts = fields
      .map(f => {
        if (f.startsWith('$')) {
          const key = f.slice(1);
          const val = event.data?.[key];
          return val !== undefined ? val : f;
        } 
        return f;
      })
      .filter(v => v !== undefined && v !== null);
    if (parts.length > 0) {
      return parts.map(String).join(' ');
    }
  }
  if (event.data && Object.keys(event.data).length > 0) {
    const preview = JSON.stringify(event.data).slice(0, 50);
    return preview.length >= 50 ? preview + '...' : preview;
  }
  return '-';
}

function disconnect() {
  if (!playerId.value) return;
  wsStore.controlRenderer(playerId.value, 'disconnect');
  rendererStore.addLog(props.instanceId, 'warn', `手动断开 ${playerId.value}`);
}

function reconnect() {
  if (!playerId.value) return;
  wsStore.controlRenderer(playerId.value, 'connect');
  rendererStore.addLog(props.instanceId, 'info', `${playerId.value} 重新连接中...`);
}

function handleRefreshFilteredState() {
  if (!playerId.value) return;
  wsStore.requestRendererState(playerId.value);
}

// ========== 客户端事件 EventInspector 状态托管 ==========
// 该 EventInspector 因 v-if 切换 observe/simulate 模式会销毁重建，
// 滚动位置和选中项由 RendererView 托管

const clientEvtListScrollTop = ref(0);
const clientEvtDetailScrollTop = ref(0);

function onClientEventInspectorScroll(eventListTop: number, eventDetailTop: number): void {
  clientEvtListScrollTop.value = eventListTop;
  clientEvtDetailScrollTop.value = eventDetailTop;
}

const clientEvtSelectedId = ref<string | null>(null);

function onClientEvtSelectedId(id: string | null): void {
  clientEvtSelectedId.value = id;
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

/* 标题栏带切换按钮 */
.section-header-with-toggle {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: var(--space-sm);
  padding-bottom: var(--space-xs);
  border-bottom: 1px solid var(--color-border-default);
  flex-shrink: 0;
}

.section-title {
  font-size: var(--font-size-md);
  font-weight: var(--font-weight-bold);
  color: var(--color-primary);
}

.toggle-btn {
  padding: var(--space-xs) var(--space-md);
  background-color: var(--color-bg-card);
  border: 1px solid var(--color-border-default);
  color: var(--color-text-secondary);
  cursor: pointer;
  border-radius: var(--radius-sm);
  font-size: var(--font-size-sm);
  transition: all var(--duration-fast);
}

.toggle-btn:hover {
  background-color: var(--color-bg-input);
  color: var(--color-text-primary);
  border-color: var(--color-primary);
}

/* 客户端事件观察 */
.client-event-observe {
  flex: 1;
  overflow: hidden;
  min-height: 0;
}

/* 客户端事件模拟 */
.client-event-simulate {
  flex: 1;
  overflow: hidden;
  min-height: 0;
}

.simulate-content {
  display: flex;
  gap: var(--space-sm);
  height: 100%;
  overflow: hidden;
}

.simulate-left {
  width: 35%;
  overflow: hidden;
}

.simulate-right {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
  overflow: hidden;
}

.simulate-editor {
  flex: 1;
  overflow: hidden;
  background-color: var(--color-bg-card);
  border-radius: var(--radius-sm);
}

.simulate-actions {
  display: flex;
  justify-content: flex-end;
  flex-shrink: 0;
  gap: var(--space-sm);
}

.action-btn {
  padding: var(--space-xs) var(--space-lg);
  background-color: var(--color-primary);
  border: 1px solid var(--color-primary);
  color: var(--color-text-primary);
  cursor: pointer;
  border-radius: var(--radius-sm);
  font-size: var(--font-size-sm);
}

.action-btn:hover {
  background-color: var(--color-primary-hover);
}

.action-btn.secondary {
  background-color: var(--color-bg-panel);
  border-color: var(--color-border-default);
  color: var(--color-text-secondary);
}

.action-btn.secondary:hover {
  background-color: var(--color-bg-input);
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
  height: 45%;
  max-height: 350px;
  min-height: 180px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  flex-shrink: 0;
}

</style>
