<template>
  <div class="game-header">
    <div class="game-title">
      <h1>🎯 猜数字 Pro Plus</h1>
      <div class="round-info">
        第 {{ currentRound }}/{{ totalRounds }} 轮
      </div>
    </div>
    
    <div class="scores">
      <div 
        v-for="player in players" 
        :key="player.id"
        class="player-score"
        :class="{ 'current-winner': player.wins > 0 }"
      >
        <span class="player-name">{{ player.nickname }}</span>
        <span class="win-count">{{ player.wins }} 胜</span>
      </div>
    </div>
    
    <div class="target-info">
      目标：先赢得 {{ targetWins }} 轮
    </div>
  </div>
</template>

<script setup lang="ts">
import type { Player } from '../visualizer';

interface Props {
  currentRound: number;
  totalRounds: number;
  players: Player[];
  targetWins: number;
}

defineProps<Props>();
</script>

<style scoped>
.game-header {
  background: white;
  border-radius: 12px;
  padding: 20px;
  margin-bottom: 16px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.game-title {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.game-title h1 {
  margin: 0;
  font-size: 24px;
  color: #333;
}

.round-info {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 8px 16px;
  border-radius: 20px;
  font-weight: bold;
  font-size: 14px;
}

.scores {
  display: flex;
  justify-content: space-around;
  margin-bottom: 12px;
}

.player-score {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 12px 24px;
  background: #f5f5f5;
  border-radius: 8px;
  min-width: 100px;
}

.player-score.current-winner {
  background: linear-gradient(135deg, #4CAF50 0%, #45a049 100%);
  color: white;
}

.player-name {
  font-size: 14px;
  font-weight: 600;
  margin-bottom: 4px;
}

.win-count {
  font-size: 20px;
  font-weight: bold;
}

.target-info {
  text-align: center;
  color: #666;
  font-size: 14px;
  padding-top: 12px;
  border-top: 1px solid #eee;
}
</style>
