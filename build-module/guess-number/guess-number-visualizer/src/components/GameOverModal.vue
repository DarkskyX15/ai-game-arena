<template>
  <div class="modal-overlay">
    <div class="modal-content">
      <div class="modal-header">
        <h2>🎮 游戏结束</h2>
      </div>
      
      <div class="modal-body">
        <div class="result-section">
          <div v-if="winner" class="winner-announcement">
            <div class="trophy">🏆</div>
            <div class="winner-name">{{ winnerNickname }}</div>
            <div class="winner-text">获胜！</div>
          </div>
          <div v-else class="draw-announcement">
            <div class="draw-icon">🤝</div>
            <div class="draw-text">平局！</div>
          </div>
        </div>
        
        <div class="scores-section">
          <h3>最终比分</h3>
          <div class="scores-list">
            <div
              v-for="player in players"
              :key="player.id"
              class="score-item"
              :class="{ 'winner': player.id === winner }"
            >
              <span class="player-name">{{ player.nickname }}</span>
              <span class="player-score">{{ player.wins }} 胜</span>
            </div>
          </div>
        </div>
      </div>
      
      <div class="modal-footer">
        <p>游戏已结束，感谢参与！</p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { Player } from '../visualizer';

interface Props {
  winner: string | null;
  winnerNickname: string | null;
  finalScores: Record<string, number>;
  players: Player[];
}

defineProps<Props>();
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.6);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
  padding: 20px;
}

.modal-content {
  background: white;
  border-radius: 16px;
  width: 100%;
  max-width: 400px;
  overflow: hidden;
  animation: modalAppear 0.3s ease-out;
}

@keyframes modalAppear {
  from {
    opacity: 0;
    transform: scale(0.9);
  }
  to {
    opacity: 1;
    transform: scale(1);
  }
}

.modal-header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 20px;
  text-align: center;
}

.modal-header h2 {
  margin: 0;
  font-size: 24px;
}

.modal-body {
  padding: 24px;
}

.result-section {
  text-align: center;
  margin-bottom: 24px;
}

.winner-announcement {
  animation: winnerPulse 1s ease-in-out infinite alternate;
}

@keyframes winnerPulse {
  from {
    transform: scale(1);
  }
  to {
    transform: scale(1.05);
  }
}

.trophy {
  font-size: 64px;
  margin-bottom: 12px;
}

.winner-name {
  font-size: 28px;
  font-weight: bold;
  color: #333;
  margin-bottom: 4px;
}

.winner-text {
  font-size: 18px;
  color: #4CAF50;
  font-weight: 600;
}

.draw-announcement {
  padding: 20px;
}

.draw-icon {
  font-size: 64px;
  margin-bottom: 12px;
}

.draw-text {
  font-size: 28px;
  font-weight: bold;
  color: #666;
}

.scores-section {
  background: #f5f5f5;
  border-radius: 12px;
  padding: 16px;
}

.scores-section h3 {
  margin: 0 0 12px 0;
  font-size: 16px;
  color: #666;
  text-align: center;
}

.scores-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.score-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: white;
  border-radius: 8px;
}

.score-item.winner {
  background: linear-gradient(135deg, #4CAF50 0%, #45a049 100%);
  color: white;
}

.player-name {
  font-weight: 600;
}

.player-score {
  font-weight: bold;
}

.modal-footer {
  padding: 16px 24px;
  text-align: center;
  border-top: 1px solid #eee;
}

.modal-footer p {
  margin: 0;
  color: #999;
  font-size: 14px;
}
</style>
