<template>
  <div class="game-visualizer">
    <h1>{{ gameType }} - {{ mode === 'player' ? 'Player' : 'Viewer' }} Mode</h1>
    
    <!-- 游戏状态展示 -->
    <div v-if="gameState" class="game-state">
      <p>Status: {{ gameState.status }}</p>
      <p>Round: {{ gameState.currentRound }}</p>
      
      <!-- 玩家列表 -->
      <div class="players">
        <h3>Players</h3>
        <div 
          v-for="player in gameState.players" 
          :key="player.id"
          class="player"
          :class="{ 'is-me': player.id === playerId }"
        >
          <span>{{ player.nickname }}</span>
          <span v-if="player.isReady" class="ready">Ready</span>
        </div>
      </div>
    </div>
    
    <!-- 游戏特定 UI -->
    <GameBoard 
      :gameState="gameState"
      :isPlayer="mode === 'player'"
      @action="handleAction"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue';
import GameBoard from './components/GameBoard.vue';

// Props 从 Visualizer 注入
const props = defineProps<{
  gameType: string;
  mode: 'player' | 'viewer';
  playerId: string | null;
  getState: () => any;
  sendGameEvent: (eventType: string, data: any) => Promise<void>;
}>();

// 游戏状态
const gameState = ref<any>(null);
const stateVersion = ref(0);

// 监听状态更新
const handleStateUpdate = (e: CustomEvent) => {
  gameState.value = e.detail.state;
  stateVersion.value = e.detail.version;
};

// 监听游戏事件
const handleGameEvent = (e: CustomEvent) => {
  const { eventType, data } = e.detail;
  console.log('Game event:', eventType, data);
  // 处理特定事件
};

// 发送游戏动作
const handleAction = async (actionData: any) => {
  if (props.mode !== 'player') return;
  
  try {
    await props.sendGameEvent('game_action', actionData);
  } catch (error) {
    console.error('Failed to send action:', error);
  }
};

onMounted(() => {
  // 获取初始状态
  gameState.value = props.getState();
  
  // 监听事件
  window.addEventListener('game-state-update', handleStateUpdate as EventListener);
  window.addEventListener('game-event', handleGameEvent as EventListener);
});

onUnmounted(() => {
  window.removeEventListener('game-state-update', handleStateUpdate as EventListener);
  window.removeEventListener('game-event', handleGameEvent as EventListener);
});
</script>

<style scoped>
.game-visualizer {
  padding: 20px;
  font-family: system-ui, -apple-system, sans-serif;
}

.game-state {
  margin: 20px 0;
  padding: 15px;
  background: #f5f5f5;
  border-radius: 8px;
}

.players {
  margin-top: 15px;
}

.player {
  display: flex;
  justify-content: space-between;
  padding: 8px 12px;
  margin: 5px 0;
  background: white;
  border-radius: 4px;
}

.player.is-me {
  background: #e3f2fd;
  font-weight: bold;
}

.ready {
  color: #4caf50;
  font-size: 12px;
}
</style>
