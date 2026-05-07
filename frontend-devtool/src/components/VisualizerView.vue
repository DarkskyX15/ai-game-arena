<template>
  <div class="visualizer-view">
    <div class="view-content">
      <!-- 上栏 - Visualizer 预览独占 -->
      <div class="top-section">
        <div class="preview-container">
          <div v-if="bridgeStatus === 'loading'" class="loading-hint">加载 Visualizer...</div>
          <div v-else-if="bridgeStatus === 'error'" class="error-hint">
            加载失败: {{ bridgeError }}
            <button class="action-btn" @click="reloadVisualizer">重试</button>
          </div>
          <Transition name="overlay-fade">
            <div v-if="isDisconnected" class="disconnected-overlay">
              <span class="disconnected-icon">⚡</span>
              <span class="disconnected-text">已断开连接</span>
            </div>
          </Transition>
          <div ref="containerRef" class="visualizer-container" />
        </div>
      </div>

      <!-- 下栏 -->
      <div class="bottom-section">
        <!-- 左栏 - 状态控制 -->
        <div class="bottom-column control-column">
          <div class="section-header">状态信息</div>
          <div class="control-content">
            <div class="control-left">
              <div class="control-info">
                <div v-for="(value, key) in visualizerStateInfoData" :key="key" class="info-row">
                  <span class="info-key">{{ key }}:</span>
                  <span class="info-value">{{ value }}</span>
                </div>
              </div>
            </div>
            <div class="control-right">
              <div class="connection-actions">
                <button
                  class="connection-btn disconnect-btn"
                  :disabled="isDisconnected"
                  @click="handleDisconnect"
                >
                  断开连接
                </button>
                <button
                  class="connection-btn connect-btn"
                  :disabled="!isDisconnected"
                  @click="handleConnect"
                >
                  重新连接
                </button>
              </div>
              <div v-if="wsStore.fileList.length === 0" class="file-list-empty">暂无文件</div>
              <div v-else class="file-list-body">
                <div v-for="(entry, index) in wsStore.fileList" :key="index" class="file-row">
                  <a class="file-path" :href="FILES_URL + entry.path" target="_blank">{{ entry.path }}</a>
                  <span class="file-type-tag" :class="'tag-' + entry.type.replace('visualizer_', '')">{{ entry.type }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- 右栏 - 通讯事件列表 -->
        <div class="bottom-column events-column">
          <EventInspector
            title="通讯事件列表"
            :events="formattedEvents"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useVisualizerTabsStore } from '@/stores/visualizerTabs'
import { useWebSocketStore } from '@/stores/websocket'
import { useVisualizerBridge } from '@/composables/useVisualizerBridge'
import type { DevEvent } from '@/types'
import type { InspectorEvent } from './EventInspector.vue'
import type { VisualizerContext } from '@/composables/visualizerTypes'
import EventInspector from './EventInspector.vue'
import { FILES_URL } from '@/config/api'

const props = defineProps<{
  instanceId: string;
}>()

const visualizerStore = useVisualizerTabsStore()
const wsStore = useWebSocketStore()
const { status: bridgeStatus, error: bridgeError, load, cleanup: cleanupBridge, nextVid } = useVisualizerBridge()

const containerRef = ref<HTMLDivElement | null>(null)

const instanceData = computed(() => visualizerStore.getInstance(props.instanceId))

const isDisconnected = ref(false)
const vid = ref(0)

function handleDisconnect() {
  const inst = instanceData.value
  if (!inst) return
  wsStore.disconnectVisualizer(inst.playerId)
  isDisconnected.value = true
}

function handleConnect() {
  const inst = instanceData.value
  if (!inst) return
  wsStore.connectVisualizer(inst.playerId, inst.nickname, inst.mode)
  isDisconnected.value = false
}

const visualizerContext = computed<VisualizerContext>(() => ({
  gameId: instanceData.value?.gameId || '',
  gameType: wsStore.gameState?.game_id?.replace('dev-', '') || '',
  playerId: instanceData.value?.playerId || null,
  mode: instanceData.value?.mode || 'viewer',
  getState: () => ({
    state: visualizerStore.gameState,
    version: wsStore.gameState?.version || 0,
  }),
  sendGameEvent: async (eventType: string, data: any) => {
    wsStore.sendGameEvent(instanceData.value?.playerId || '', eventType, data)
  },
  getBlob: async (filename: string) => {
    const resp = await fetch(`${FILES_URL}${filename}`)
    if (!resp.ok) return null
    const blob = await resp.blob()
    return URL.createObjectURL(blob)
  },
  getVID: () => vid.value,
}))

async function loadVisualizer() {
  if (!containerRef.value) return
  vid.value = nextVid()
  visualizerStore.unregisterVisualizerObject(props.instanceId)
  cleanupBridge()
  const obj = await load(containerRef.value, visualizerContext.value)
  if (obj) {
    visualizerStore.registerVisualizerObject(props.instanceId, obj)
  }
}

function reloadVisualizer() {
  loadVisualizer()
}

watch([() => props.instanceId, containerRef], () => {
  loadVisualizer()
}, { immediate: true })

const visualizerStateInfoData = computed(() => {
  const baseData: Record<string, string | number> = {
    GameID: instanceData.value?.gameId || '-',
    PlayerID: instanceData.value?.playerId || '-',
    Mode: instanceData.value?.mode || '-',
  }
  const desc = wsStore.markers?.visualizer_descriptor
  if (desc) {
    const state = visualizerStore.gameState
    for (const [key, label] of desc) {
      const val = state[key]
      if (val !== undefined && val !== null) {
        baseData[label] = typeof val === 'object' ? JSON.stringify(val) : String(val)
      } else {
        baseData[label] = '-'
      }
    }
  }
  return baseData
})

const formattedEvents = computed<InspectorEvent[]>(() => {
  return (instanceData.value?.events || []).map((event: DevEvent) => ({
    id: event.id,
    title: event.type,
    subtitle: getEventPreview(event),
    timestamp: event.timestamp,
    direction: event.direction as 'C2S' | 'S2C' | 'Error',
    data: event.data,
  }))
})

function getEventPreview(event: DevEvent): string {
  const desc = wsStore.markers?.event_descriptor
  if (desc && desc[event.type]) {
    const fields = desc[event.type]
    const parts = fields
      .map(f => {
        if (f.startsWith('$')) {
          const key = f.slice(1)
          const val = event.data?.[key]
          return val !== undefined ? val : f
        }
        return f
      })
      .filter(v => v !== undefined && v !== null)
    if (parts.length > 0) {
      return parts.map(String).join(' ')
    }
  }
  if (event.data && Object.keys(event.data).length > 0) {
    const preview = JSON.stringify(event.data).slice(0, 50)
    return preview.length >= 50 ? preview + '...' : preview
  }
  return '-'
}
</script>

<style scoped>
.visualizer-view {
  width: 66.67vw;
  height: 100%;
  overflow: hidden;
}

.view-content {
  display: flex;
  flex-direction: column;
  width: 100%;
  height: 100%;
  overflow: hidden;
}

/* 上栏 - Visualizer 预览 */
.top-section {
  flex: 1;
  min-height: 0;
  padding: var(--space-sm);
  padding-bottom: var(--space-xs);
}

.preview-container {
  position: relative;
  width: 100%;
  height: 100%;
  background-color: var(--color-bg-container);
  border-radius: var(--radius-md);
  overflow: hidden;
}

.visualizer-container {
  position: relative;
  width: 100%;
  height: 100%;
}

.loading-hint,
.error-hint {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: var(--color-text-secondary);
  font-size: var(--font-size-md);
  gap: var(--space-md);
}

.error-hint {
  color: var(--color-error);
}

.disconnected-overlay {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background-color: var(--color-overlay-default);
  z-index: 10;
  gap: var(--space-sm);
}

.disconnected-icon {
  font-size: 32px;
}

.disconnected-text {
  color: var(--color-text-primary);
  font-size: var(--font-size-md);
  font-weight: var(--font-weight-bold);
}

.overlay-fade-enter-active,
.overlay-fade-leave-active {
  transition: opacity var(--duration-slow) var(--ease-default);
}

.overlay-fade-enter-from,
.overlay-fade-leave-to {
  opacity: 0;
}

/* 下栏 */
.bottom-section {
  height: 30%;
  min-height: 180px;
  display: flex;
  padding: var(--space-sm);
  padding-top: var(--space-xs);
}

.control-column {
  width: 50%;
  height: 100%;
  border-right: 1px solid var(--color-border-default);
  padding-right: var(--space-sm);
  display: flex;
  flex-direction: column;
}

.events-column {
  width: 50%;
  height: 100%;
  padding-left: var(--space-sm);
  display: flex;
  flex-direction: column;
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

/* 状态控制 */
.control-content {
  display: flex;
  flex: 1;
  overflow: hidden;
  gap: var(--space-sm);
}

.control-left {
  width: 40%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  padding-right: var(--space-sm);
  border-right: 1px solid var(--color-border-default);
}

.control-right {
  width: 60%;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
}

.connection-actions {
  display: flex;
  gap: var(--space-xs);
  padding-bottom: var(--space-sm);
  margin-bottom: var(--space-sm);
  border-bottom: 1px solid var(--color-border-default);
  flex-shrink: 0;
}

.connection-btn {
  flex: 1;
  padding: var(--space-xs) var(--space-sm);
  border: 1px solid var(--color-border-default);
  border-radius: var(--radius-sm);
  font-size: var(--font-size-sm);
  cursor: pointer;
  filter: grayscale(0);
  transition:
    filter var(--duration-fast) var(--ease-default),
    background-color var(--duration-fast) var(--ease-default);
}

.connection-btn:disabled {
  filter: grayscale(100%);
  cursor: not-allowed;
}

.disconnect-btn {
  background-color: var(--color-bg-card);
  color: var(--color-text-primary);
  border-color: var(--color-error);
}

.disconnect-btn:hover {
  background-color: var(--color-error);
}

.disconnect-btn:disabled {
  background-color: var(--color-error);
}

.connect-btn {
  background-color: var(--color-bg-card);
  color: var(--color-text-primary);
  border-color: var(--color-primary);
}

.connect-btn:hover {
  background-color: var(--color-primary);
}

.connect-btn:disabled {
  background-color: var(--color-primary);
}

.file-list-empty {
  padding: var(--space-lg);
  color: var(--color-text-secondary);
  text-align: center;
  font-size: var(--font-size-sm);
}

.file-list-body {
  display: flex;
  flex-direction: column;
}

.file-row {
  display: flex;
  align-items: center;
  padding: var(--space-xs) var(--space-sm);
  margin: var(--space-xs) 0;
  border-bottom: 1px solid var(--color-border-default);
  background-color: var(--color-bg-card);
}

.file-row:last-child {
  border-bottom: none;
}

.file-path {
  font-family: 'Courier New', monospace;
  font-size: var(--font-size-sm);
  color: var(--color-text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  margin-right: var(--space-md);
  text-decoration: none;
  flex: 1 0 auto;
}

.file-path:hover {
  text-decoration: underline;
}

.file-type-tag {
  font-size: var(--font-size-xs);
  padding: var(--space-xs) var(--space-sm);
  border: 1px solid var(--color-border-default);
  border-radius: var(--radius-sm);
  background-color: var(--color-bg-panel);
  color: var(--color-text-primary);
  overflow: hidden;
  flex: 0 1 100px;
  text-align: center;
}

.tag-index {
  border-color: var(--color-warning);
}

.tag-style {
  border-color: var(--color-info);
}

.tag-asset {
  border-color: var(--color-success);
}

.control-info {
  flex: 1;
  overflow: auto;
  font-size: var(--font-size-sm);
}

.info-row {
  display: flex;
  justify-content: space-between;
  padding: var(--space-sm) 0;
  border-bottom: 1px solid var(--color-border-default);
  font-size: var(--font-size-sm);
}

.info-row .info-key {
  color: var(--color-text-secondary);
}

.info-row .info-value {
  color: var(--color-text-primary);
  font-weight: var(--font-weight-bold);
}

.action-btn {
  padding: var(--space-sm) var(--space-lg);
  background-color: var(--color-bg-panel);
  border: 1px solid var(--color-border-accent);
  color: var(--color-text-primary);
  cursor: pointer;
  border-radius: var(--radius-sm);
  transition: background-color var(--duration-fast), border-color var(--duration-fast), color var(--duration-fast);
  font-size: var(--font-size-sm);
}

.action-btn:hover {
  background-color: var(--color-secondary);
}
</style>
