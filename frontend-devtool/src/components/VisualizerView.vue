<template>
  <div class="visualizer-view">
    <div class="view-content">
      <!-- 上栏 - Visualizer 预览独占 -->
      <div class="top-section">
        <div class="preview-container">
          <div class="preview-wrapper">
            <div class="preview-content">
              <div class="game-board">
                <div class="board-row" v-for="row in 3" :key="row">
                  <div class="board-cell" v-for="col in 3" :key="col">
                    {{ getCellContent(row, col) }}
                  </div>
                </div>
              </div>
              <div class="game-info">
                <p>当前玩家: {{ currentPlayer }}</p>
                <p>游戏状态: {{ gameStatus }}</p>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 下栏 -->
      <div class="bottom-section">
        <!-- 左栏 - 状态控制 -->
        <div class="bottom-column control-column">
          <div class="section-header">Visualizer 状态控制</div>
          <div class="control-content">
            <div class="control-left">
              <div class="control-actions-top">
                <button class="action-btn" @click="resetVisualizer">重置</button>
                <button class="action-btn" @click="pauseVisualizer">暂停</button>
                <button class="action-btn" @click="resumeVisualizer">继续</button>
              </div>
              <div class="control-info">
                <div class="info-row">
                  <span class="label">GameID:</span>
                  <span class="value">{{ instanceData?.gameId || '-' }}</span>
                </div>
                <div class="info-row">
                  <span class="label">PlayerID:</span>
                  <span class="value">{{ instanceData?.playerId || '-' }}</span>
                </div>
                <div class="info-row">
                  <span class="label">Mode:</span>
                  <span class="value">{{ instanceData?.mode || '-' }}</span>
                </div>
              </div>
            </div>
            <div class="control-right">
              <div class="state-json-panel">
                <highlightjs language="json" :code="JSON.stringify(instanceData?.state || {}, null, 2)" />
              </div>
            </div>
          </div>
        </div>

        <!-- 右栏 - 通讯事件列表 -->
        <div class="bottom-column events-column">
          <div class="section-header">Visualizer 通讯事件列表</div>
          <div class="event-content">
            <div class="event-list-wrapper">
              <div class="event-list">
                <div v-for="event in instanceData?.events || []" :key="event.id" class="event-item"
                  :class="[event.direction.toLowerCase(), { active: selectedEvent?.id === event.id }]" @click="selectedEvent = event">
                  <span class="event-name">{{ event.type }}</span>
                </div>
              </div>
            </div>
            <div class="event-detail-wrapper">
              <div class="event-detail-panel" v-if="selectedEvent">
                <highlightjs language="json" :code="JSON.stringify(selectedEvent, null, 2)" />
              </div>
              <div class="event-detail-placeholder" v-else>选择事件查看详情</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue';
import { useVisualizerTabsStore } from '@/stores/visualizerTabs';
import type { DevEvent } from '@/types';

// Props
const props = defineProps<{
  instanceId: string;
}>();

// Store
const visualizerStore = useVisualizerTabsStore();

// 获取当前实例数据
const instanceData = computed(() => visualizerStore.getInstance(props.instanceId));

// 本地状态（每个实例独立）
const selectedEvent = ref<DevEvent | null>(null);

// 当前玩家和游戏状态（从实例数据派生）
const currentPlayer = computed(() => {
  // 这里可以根据实际游戏逻辑从 instanceData 中提取
  return 'X';
});

const gameStatus = computed(() => {
  return 'playing';
});

// 游戏面板（从实例数据获取）
const board = computed(() => {
  return instanceData.value?.board || [
    ['', '', ''],
    ['', '', ''],
    ['', '', ''],
  ];
});

function getCellContent(row: number, col: number): string {
  return board.value[row - 1]?.[col - 1] || '';
}

function resetVisualizer() {
  console.log(`[Visualizer ${props.instanceId}] Resetting...`);
  visualizerStore.updateBoard(props.instanceId, [
    ['', '', ''],
    ['', '', ''],
    ['', '', ''],
  ]);
}

function pauseVisualizer() {
  console.log(`[Visualizer ${props.instanceId}] Pausing...`);
}

function resumeVisualizer() {
  console.log(`[Visualizer ${props.instanceId}] Resuming...`);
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
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: var(--color-bg-container);
  border-radius: var(--radius-md);
  overflow: hidden;
}

.preview-wrapper {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.preview-content {
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.game-board {
  display: grid;
  grid-template-columns: repeat(3, 80px);
  grid-template-rows: repeat(3, 80px);
  gap: var(--space-xs);
  margin-bottom: var(--space-lg);
  background-color: var(--color-secondary);
  padding: var(--space-xs);
  border-radius: var(--radius-md);
}

.board-cell {
  background-color: var(--color-bg-base);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: var(--font-size-xl);
  font-weight: var(--font-weight-bold);
  color: var(--color-text-primary);
  border-radius: var(--radius-sm);
}

.game-info {
  color: var(--color-text-primary);
  font-size: var(--font-size-md);
}

.game-info p {
  margin: var(--space-xs) 0;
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

/* 事件内容区域 */
.event-content {
  display: flex;
  flex: 1;
  gap: var(--space-sm);
  overflow: hidden;
}

.event-list-wrapper {
  width: 40%;
  overflow: hidden;
}

.event-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-xs);
  overflow-y: auto;
  height: 100%;
}

.event-item {
  padding: var(--space-sm) var(--space-md);
  background-color: var(--color-bg-card);
  cursor: pointer;
  transition: background-color var(--duration-fast), color var(--duration-fast);
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: var(--font-size-sm);
  border-left: 3px solid transparent;
}

.event-item:hover {
  background-color: var(--color-secondary);
}

.event-item.active {
  background-color: var(--color-primary);
}

.event-item.c2s {
  border-left-color: var(--color-info);
}

.event-item.s2c {
  border-left-color: var(--color-success);
}

.event-name {
  font-weight: var(--font-weight-normal);
}

.event-detail-wrapper {
  width: 60%;
  overflow: hidden;
}

.event-detail-panel {
  background-color: var(--color-bg-card);
  padding: var(--space-md);
  height: 100%;
  overflow: auto;
}

.event-detail-panel pre {
  font-size: var(--font-size-sm);
  color: var(--color-text-primary);
  margin: 0;
  white-space: pre;
  min-width: max-content;
}

.event-detail-placeholder {
  background-color: var(--color-bg-card);
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--color-text-muted);
  font-size: var(--font-size-md);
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
}

.control-right {
  width: 60%;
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

.info-row .label {
  color: var(--color-text-secondary);
}

.info-row .value {
  color: var(--color-text-primary);
  font-weight: var(--font-weight-normal);
}

.control-actions-top {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-sm);
  padding-bottom: var(--space-md);
  margin-bottom: var(--space-sm);
  border-bottom: 1px solid var(--color-border-default);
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
