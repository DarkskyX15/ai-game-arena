import { createApp } from 'vue';
import App from './App.vue';

// 开发模式入口
// 生产构建时，visualizer.ts 是入口文件

const app = createApp(App, {
  gameType: '{{gameType}}',
  mode: 'player',
  playerId: 'player-1',
  getState: () => ({
    players: [
      { id: 'player-1', nickname: 'Player 1', isReady: true },
      { id: 'player-2', nickname: 'Player 2', isReady: true }
    ],
    status: 'playing',
    currentRound: 1
  }),
  sendGameEvent: async (type: string, data: any) => {
    console.log('Send event:', type, data);
  }
});

app.mount('#app');
