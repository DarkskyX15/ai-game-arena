<template>
  <div class="game-board">
    <!-- 当前范围显示 -->
    <div class="range-display">
      <div class="range-label">当前猜测范围</div>
      <div class="range-values">
        <span class="range-min">{{ validRange[0] }}</span>
        <span class="range-separator">~</span>
        <span class="range-max">{{ validRange[1] }}</span>
      </div>
    </div>

    <!-- 状态消息 -->
    <div class="status-message" :class="statusClass">
      {{ statusMessage }}
    </div>

    <!-- 猜测输入 - 仅玩家模式且轮到当前玩家时显示 -->
    <div v-if="mode === 'player' && gameStatus === 'playing'" class="guess-section">
      <div v-if="isMyTurn" class="guess-input-wrapper">
        <input
          v-model.number="guessInput"
          type="number"
          :min="validRange[0]"
          :max="validRange[1]"
          :placeholder="`输入 ${validRange[0]}-${validRange[1]} 之间的数字`"
          class="guess-input"
          @keyup.enter="submitGuess"
        />
        <button 
          class="guess-button"
          :disabled="!isValidGuess"
          @click="submitGuess"
        >
          猜测
        </button>
      </div>
      <div v-else class="waiting-message">
        等待对手猜测...
      </div>
    </div>

    <!-- 猜测历史 -->
    <div class="guess-history">
      <h3>猜测历史</h3>
      <div v-if="guessHistory.length === 0" class="no-history">
        暂无猜测记录
      </div>
      <div v-else class="history-list">
        <div
          v-for="(guess, index) in guessHistory"
          :key="index"
          class="history-item"
          :class="guess.result"
        >
          <span class="history-player">{{ getPlayerNickname(guess.player_id) }}</span>
          <span class="history-number">{{ guess.guess_number }}</span>
          <span class="history-result">
            {{ getResultText(guess.result) }}
          </span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue';
import type { Round, Config, Guess } from '../visualizer';

interface Props {
  mode: 'player' | 'viewer';
  playerId: string | null;
  currentRound: Round | null;
  config: Config;
  isMyTurn: boolean;
  gameStatus: string;
}

const props = defineProps<Props>();
const emit = defineEmits<{
  (e: 'guess', value: number): void;
}>();

const guessInput = ref<number | null>(null);

// 计算有效范围
const validRange = computed<[number, number]>(() => {
  if (!props.currentRound) return [1, 100];
  
  let min = props.currentRound.min_number;
  let max = props.currentRound.max_number;
  
  // 根据猜测历史缩小范围
  for (const guess of props.currentRound.guess_history) {
    if (guess.result === 'too_low' && guess.guess_number >= min) {
      min = guess.guess_number + 1;
    } else if (guess.result === 'too_high' && guess.guess_number <= max) {
      max = guess.guess_number - 1;
    }
  }
  
  return [min, max];
});

// 猜测历史
const guessHistory = computed<Guess[]>(() => {
  return props.currentRound?.guess_history || [];
});

// 状态消息
const statusMessage = computed(() => {
  if (props.gameStatus === 'waiting') {
    return '等待游戏开始...';
  }
  
  if (props.gameStatus === 'finished') {
    return '游戏已结束';
  }
  
  if (props.isMyTurn) {
    return `轮到你了！请输入 ${validRange.value[0]} 到 ${validRange.value[1]} 之间的数字`;
  } else {
    return '等待对手猜测...';
  }
});

// 状态样式
const statusClass = computed(() => {
  if (props.gameStatus === 'finished') return 'status-finished';
  if (props.isMyTurn) return 'status-my-turn';
  return 'status-waiting';
});

// 验证猜测是否有效
const isValidGuess = computed(() => {
  if (guessInput.value === null) return false;
  return (
    Number.isInteger(guessInput.value) &&
    guessInput.value >= validRange.value[0] &&
    guessInput.value <= validRange.value[1]
  );
});

// 提交猜测
const submitGuess = () => {
  if (isValidGuess.value && guessInput.value !== null) {
    emit('guess', guessInput.value);
    guessInput.value = null;
  }
};

// 获取玩家昵称
const getPlayerNickname = (playerId: string) => {
  // 这里简化处理，实际应该从 players 列表中获取
  return playerId === props.playerId ? '你' : '对手';
};

// 获取结果文本
const getResultText = (result: string) => {
  switch (result) {
    case 'too_low': return '太小了 ↑';
    case 'too_high': return '太大了 ↓';
    case 'correct': return '猜中了！🎉';
    default: return result;
  }
};
</script>

<style scoped>
.game-board {
  background: white;
  border-radius: 12px;
  padding: 20px;
  margin-bottom: 16px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.range-display {
  text-align: center;
  padding: 20px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 12px;
  margin-bottom: 16px;
}

.range-label {
  color: rgba(255, 255, 255, 0.8);
  font-size: 14px;
  margin-bottom: 8px;
}

.range-values {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 16px;
}

.range-min,
.range-max {
  font-size: 36px;
  font-weight: bold;
  color: white;
}

.range-separator {
  font-size: 24px;
  color: rgba(255, 255, 255, 0.6);
}

.status-message {
  text-align: center;
  padding: 12px;
  border-radius: 8px;
  margin-bottom: 16px;
  font-weight: 500;
}

.status-my-turn {
  background: #e8f5e9;
  color: #2e7d32;
}

.status-waiting {
  background: #fff3e0;
  color: #ef6c00;
}

.status-finished {
  background: #f5f5f5;
  color: #666;
}

.guess-section {
  margin-bottom: 20px;
}

.guess-input-wrapper {
  display: flex;
  gap: 12px;
}

.guess-input {
  flex: 1;
  padding: 12px 16px;
  border: 2px solid #ddd;
  border-radius: 8px;
  font-size: 16px;
  transition: border-color 0.3s;
}

.guess-input:focus {
  outline: none;
  border-color: #667eea;
}

.guess-button {
  padding: 12px 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 8px;
  font-size: 16px;
  font-weight: bold;
  cursor: pointer;
  transition: opacity 0.3s;
}

.guess-button:hover:not(:disabled) {
  opacity: 0.9;
}

.guess-button:disabled {
  background: #ccc;
  cursor: not-allowed;
}

.waiting-message {
  text-align: center;
  padding: 16px;
  color: #666;
  background: #f5f5f5;
  border-radius: 8px;
}

.guess-history h3 {
  margin: 0 0 12px 0;
  font-size: 16px;
  color: #333;
}

.no-history {
  text-align: center;
  padding: 20px;
  color: #999;
  font-style: italic;
}

.history-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 300px;
  overflow-y: auto;
  padding-right: 4px;
}

.history-list::-webkit-scrollbar {
  width: 6px;
}

.history-list::-webkit-scrollbar-track {
  background: #f1f1f1;
  border-radius: 3px;
}

.history-list::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 3px;
}

.history-list::-webkit-scrollbar-thumb:hover {
  background: #a1a1a1;
}

.history-item {
  display: flex;
  align-items: center;
  padding: 12px 16px;
  background: #f5f5f5;
  border-radius: 8px;
  border-left: 4px solid #ddd;
}

.history-item.too_low {
  border-left-color: #2196F3;
  background: #e3f2fd;
}

.history-item.too_high {
  border-left-color: #f44336;
  background: #ffebee;
}

.history-item.correct {
  border-left-color: #4CAF50;
  background: #e8f5e9;
}

.history-player {
  width: 60px;
  font-weight: 600;
  color: #666;
}

.history-number {
  flex: 1;
  font-size: 20px;
  font-weight: bold;
  text-align: center;
}

.history-result {
  width: 100px;
  text-align: right;
  font-size: 14px;
  color: #666;
}

.history-item.too_low .history-result {
  color: #2196F3;
}

.history-item.too_high .history-result {
  color: #f44336;
}

.history-item.correct .history-result {
  color: #4CAF50;
}
</style>
