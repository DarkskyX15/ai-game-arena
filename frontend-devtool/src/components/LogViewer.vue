<template>
  <div ref="consoleOutput" class="console-output" @scroll="onScroll">
    <div v-if="logs.length === 0" class="log-empty">
      <span class="empty-text">暂无日志</span>
    </div>
    <div v-for="(log, index) in logs" :key="index" class="log-line">
      <span class="log-time">{{ formatTime(log.timestamp) }}</span>
      <span class="log-level" :class="logLevelClass(log.level)">{{ logLevelText(log.level) }}</span>
      <span class="log-message">{{ log.message }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onActivated, nextTick } from 'vue';

defineProps<{
  logs: Array<{ timestamp: number; level: string; message: string }>;
}>();

const consoleOutput = ref<HTMLDivElement | null>(null);
const savedScrollTop = ref(0);

// 滚动事件处理 - 实时记录 scrollTop 值
function onScroll() {
  if (consoleOutput.value) {
    savedScrollTop.value = consoleOutput.value.scrollTop;
  }
}

// 组件激活时恢复滚动位置
onActivated(() => {
  nextTick(() => {
    if (consoleOutput.value && savedScrollTop.value > 0) {
      consoleOutput.value.scrollTop = savedScrollTop.value;
    }
  });
});

// 等级到CSS类的映射
const logLevelClassMap: Record<string, string> = {
  debug: 'debug',
  info: 'info',
  warning: 'warning',
  error: 'error',
};

// 等级到显示文本的映射（短格式）
const logLevelTextMap: Record<string, string> = {
  debug: 'DEBUG',
  info: 'INFO',
  warning: 'WARN',
  error: 'ERR',
};

function formatTime(timestamp: number): string {
  return new Date(timestamp).toLocaleTimeString();
}

function logLevelClass(level: string): string {
  return logLevelClassMap[level?.toLowerCase()] || 'info';
}

function logLevelText(level: string): string {
  return logLevelTextMap[level?.toLowerCase()] || level?.toUpperCase() || 'UNK';
}
</script>

<style scoped>
.console-output {
  flex: 1;
  overflow-y: auto;
  font-family: var(--font-family-mono);
  font-size: var(--font-size-xs);
  padding: var(--space-xs) var(--space-sm);
}

.log-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  min-height: 60px;
}

.empty-text {
  color: var(--color-text-tertiary);
  font-size: var(--font-size-sm);
}

.log-line {
  display: flex;
  align-items: flex-start;
  gap: var(--space-sm);
  padding: 2px var(--space-xs);
  margin-bottom: 1px;
  border-radius: var(--radius-sm);
  background-color: var(--color-bg-panel);
}

.log-line:nth-child(odd) {
  background-color: var(--color-bg-container);
}

.log-time {
  color: var(--color-text-secondary);
  font-size: var(--font-size-xs);
  flex-shrink: 0;
}

.log-level {
  font-weight: var(--font-weight-bold);
  font-size: var(--font-size-xs);
  width: 40px;
  text-align: center;
  flex-shrink: 0;
  padding: 0 2px;
  border-radius: 2px;
}

.log-level.debug {
  color: var(--color-text-tertiary);
  background-color: rgba(128, 128, 128, 0.2);
}

.log-level.info {
  color: var(--color-info);
  background-color: rgba(64, 128, 255, 0.15);
}

.log-level.warning {
  color: var(--color-warning);
  background-color: rgba(255, 165, 0, 0.15);
}

.log-level.error {
  color: var(--color-error);
  background-color: rgba(255, 64, 64, 0.15);
}

.log-message {
  color: var(--color-text-primary);
  flex: 1;
  word-break: break-word;
  line-height: 1.4;
}
</style>
