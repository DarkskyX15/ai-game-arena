<template>
  <div class="guess-number-game">
    <!-- 观战模式提示 -->
    <div v-if="mode === 'viewer'" class="viewer-banner">
      👁️ 观战模式
    </div>

    <!-- 游戏头部 -->
    <GameHeader
      :currentRound="currentRoundNum"
      :totalRounds="config.total_rounds"
      :players="players"
      :targetWins="config.target_wins"
    />

    <!-- 游戏主区域 -->
    <GameBoard
      :mode="mode"
      :playerId="playerId"
      :currentRound="currentRound"
      :config="config"
      :isMyTurn="isMyTurn"
      :gameStatus="gameStatus"
      @guess="handleGuess"
    />

    <!-- 游戏底部 -->
    <GameFooter
      :remainingGuesses="remainingGuesses"
      :currentPlayer="currentPlayer"
      :currentPlayerNickname="currentPlayerNickname"
      :status="gameStatus"
    />

    <!-- 游戏结束弹窗 -->
    <GameOverModal
      v-if="gameStatus === 'finished'"
      :winner="winner"
      :winnerNickname="winnerNickname"
      :finalScores="finalScores"
      :players="players"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue';
import GameHeader from './components/GameHeader.vue';
import GameBoard from './components/GameBoard.vue';
import GameFooter from './components/GameFooter.vue';
import GameOverModal from './components/GameOverModal.vue';
import type { GameState, Player, Config, Round } from './visualizer';

interface Props {
  gameType: string;
  mode: 'player' | 'viewer';
  playerId: string | null;
  getState: () => { state: GameState; version: number };
  sendGameEvent: (eventType: string, data: any) => Promise<void>;
}

const props = defineProps<Props>();

// 游戏状态
const gameState = ref<GameState | null>(null);
const stateVersion = ref(0);

// 计算属性
const players = computed<Player[]>(() => gameState.value?.players || []);
const config = computed<Config>(() => gameState.value?.config || {
  min_number: 1,
  max_number: 100,
  total_rounds: 3,
  target_wins: 2,
  max_guesses: 20,
  guess_timeout: 120,
  enable_decay: true,
  decay_value: 10
});
const gameStatus = computed(() => gameState.value?.status || 'waiting');
const currentRoundNum = computed(() => gameState.value?.current_round || 0);
const currentRound = computed<Round | null>(() => {
  const rounds = gameState.value?.rounds || [];
  const current = gameState.value?.current_round || 0;
  return current > 0 && current <= rounds.length ? rounds[current - 1] : null;
});
const currentPlayer = computed(() => currentRound.value?.current_player || '');
const currentPlayerNickname = computed(() => {
  const player = players.value.find(p => p.id === currentPlayer.value);
  return player?.nickname || currentPlayer.value;
});
const isMyTurn = computed(() => {
  // 调试信息
  console.log('isMyTurn debug:', {
    mode: props.mode,
    modeCheck: props.mode === 'player',
    currentPlayer: currentPlayer.value,
    playerId: props.playerId,
    playerIdCheck: currentPlayer.value === props.playerId,
    isMyTurn: props.mode === 'player' && currentPlayer.value === props.playerId
  });
  return props.mode === 'player' && currentPlayer.value === props.playerId;
});
const remainingGuesses = computed(() => {
  if (!currentRound.value) return 0;
  return config.value.max_guesses - currentRound.value.guess_count;
});
const winner = computed((): string | null => gameState.value?.winner ?? null);
const winnerNickname = computed(() => {
  if (!winner.value) return null;
  const player = players.value.find(p => p.id === winner.value);
  return player?.nickname || winner.value;
});
const finalScores = computed(() => {
  const scores: Record<string, number> = {};
  players.value.forEach(p => {
    scores[p.id] = p.wins;
  });
  return scores;
});

// 更新状态
const updateState = () => {
  const { state, version } = props.getState();
  gameState.value = state;
  stateVersion.value = version;
};

// 处理猜测
const handleGuess = async (guessNumber: number) => {
  if (!isMyTurn.value) return;
  
  try {
    await props.sendGameEvent('guess', { guess_number: guessNumber });
  } catch (error) {
    console.error('Failed to send guess:', error);
  }
};

// 监听状态更新事件
const handleStateUpdate = (event: CustomEvent) => {
  const { state, version } = event.detail;
  gameState.value = state;
  stateVersion.value = version;
};

// 监听游戏事件
const handleGameEvent = (event: CustomEvent) => {
  const { eventType, data } = event.detail;
  console.log('Game event:', eventType, data);
  
  // 可以在这里添加特定的事件处理，如动画效果等
  switch (eventType) {
    case 'round_started':
      // 轮次开始动画
      break;
    case 'guess_result':
      // 猜测结果动画
      break;
    case 'round_ended':
      // 轮次结束动画
      break;
    case 'game_ended':
      // 游戏结束动画
      break;
  }
};

onMounted(() => {
  // 初始获取状态
  console.log('Initiate Visualizer State');

  updateState();
  
  // 添加事件监听
  window.addEventListener('game-state-update', handleStateUpdate as EventListener);
  window.addEventListener('game-event', handleGameEvent as EventListener);
});

onUnmounted(() => {
  // 移除事件监听
  window.removeEventListener('game-state-update', handleStateUpdate as EventListener);
  window.removeEventListener('game-event', handleGameEvent as EventListener);
});
</script>

<style scoped>
.guess-number-game {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  width: 100%;
  max-width: 600px;
  margin: 0 auto;
  padding: 16px;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
  background-color: #f5f5f5;
  box-sizing: border-box;
  overflow-y: auto;
}

.viewer-banner {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 8px 16px;
  border-radius: 8px;
  text-align: center;
  font-weight: bold;
  margin-bottom: 16px;
}

@media (min-width: 768px) {
  .guess-number-game {
    padding: 24px;
  }
}
</style>
