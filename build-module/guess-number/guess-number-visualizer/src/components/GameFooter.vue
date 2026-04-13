<template>
  <div class="game-footer">
    <div class="footer-item">
      <span class="label">剩余次数</span>
      <span class="value" :class="{ 'warning': remainingGuesses <= 5 }">
        {{ remainingGuesses }}
      </span>
    </div>
    
    <div class="footer-divider"></div>
    
    <div class="footer-item">
      <span class="label">当前玩家</span>
      <span class="value" :class="{ 'current': isCurrentPlayer }">
        {{ currentPlayerNickname || '-' }}
      </span>
    </div>
    
    <div class="footer-divider"></div>
    
    <div class="footer-item">
      <span class="label">游戏状态</span>
      <span class="value status" :class="status">
        {{ statusText }}
      </span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';

interface Props {
  remainingGuesses: number;
  currentPlayer: string;
  currentPlayerNickname: string;
  status: string;
}

const props = defineProps<Props>();

const isCurrentPlayer = computed(() => {
  // 这里简化处理，实际应该比较 playerId
  return false;
});

const statusText = computed(() => {
  switch (props.status) {
    case 'waiting': return '等待中';
    case 'playing': return '进行中';
    case 'finished': return '已结束';
    default: return props.status;
  }
});
</script>

<style scoped>
.game-footer {
  background: white;
  border-radius: 12px;
  padding: 16px 20px;
  display: flex;
  justify-content: space-around;
  align-items: center;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.footer-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}

.label {
  font-size: 12px;
  color: #999;
}

.value {
  font-size: 18px;
  font-weight: bold;
  color: #333;
}

.value.warning {
  color: #f44336;
}

.value.current {
  color: #4CAF50;
}

.value.status {
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 14px;
}

.value.status.waiting {
  background: #fff3e0;
  color: #ef6c00;
}

.value.status.playing {
  background: #e8f5e9;
  color: #2e7d32;
}

.value.status.finished {
  background: #f5f5f5;
  color: #666;
}

.footer-divider {
  width: 1px;
  height: 40px;
  background: #eee;
}
</style>
