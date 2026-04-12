<template>
  <div class="game-board">
    <h2>Game Board</h2>
    
    <!-- 游戏特定 UI 在这里实现 -->
    <div class="placeholder">
      <p>Implement your game UI here</p>
      <p>Game State: {{ JSON.stringify(gameState, null, 2) }}</p>
    </div>
    
    <!-- 示例：玩家操作按钮 -->
    <div v-if="isPlayer" class="controls">
      <button @click="sendTestAction">Send Test Action</button>
    </div>
  </div>
</template>

<script setup lang="ts">
// Props
const props = defineProps<{
  gameState: any;
  isPlayer: boolean;
}>();

// Emits
const emit = defineEmits<{
  (e: 'action', data: any): void;
}>();

// 发送测试动作
const sendTestAction = () => {
  emit('action', {
    type: 'test_action',
    timestamp: Date.now()
  });
};
</script>

<style scoped>
.game-board {
  margin-top: 20px;
  padding: 20px;
  border: 1px solid #ddd;
  border-radius: 8px;
}

.placeholder {
  padding: 40px;
  background: #fafafa;
  border-radius: 4px;
  text-align: center;
  color: #666;
}

.placeholder pre {
  text-align: left;
  background: #f0f0f0;
  padding: 10px;
  border-radius: 4px;
  overflow-x: auto;
}

.controls {
  margin-top: 20px;
  text-align: center;
}

button {
  padding: 10px 20px;
  background: #1976d2;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}

button:hover {
  background: #1565c0;
}
</style>
