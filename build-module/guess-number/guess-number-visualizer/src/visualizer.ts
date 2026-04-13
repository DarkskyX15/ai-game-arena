import type { VisualizerInstance, VisualizerContext } from '@aiga/types';
import { createApp, App } from 'vue';
import AppComponent from './App.vue';

/**
 * 游戏状态类型定义
 */
export interface Player {
  id: string;
  nickname: string;
  wins: number;
}

export interface Config {
  min_number: number;
  max_number: number;
  total_rounds: number;
  target_wins: number;
  max_guesses: number;
  guess_timeout: number;
  enable_decay: boolean;
  decay_value: number;
}

export interface Guess {
  player_id: string;
  guess_number: number;
  result: 'too_low' | 'too_high' | 'correct';
  timestamp: number;
}

export interface Round {
  round_number: number;
  min_number: number;
  max_number: number;
  target_number: number | null;
  current_player: string;
  guess_count: number;
  guess_history: Guess[];
  winner: string | null;
  status: 'playing' | 'finished';
}

export interface GameState {
  game_id: string;
  status: 'waiting' | 'playing' | 'finished';
  players: Player[];
  config: Config;
  current_round: number;
  target_wins: number;
  rounds: Round[];
  winner: string | null;
}

/**
 * GuessNumber Visualizer 实现
 */
class GuessNumberVisualizer implements VisualizerInstance {
  // @ts-ignore - 存储供未来扩展使用
  private _container: HTMLElement | null = null;
  // @ts-ignore - 存储供未来扩展使用
  private _context: VisualizerContext | null = null;
  private app: App | null = null;

  /**
   * 初始化 Visualizer
   */
  initialize(container: HTMLElement, context: VisualizerContext): void {
    this._container = container;
    this._context = context;

    // 创建 Vue 应用
    this.app = createApp(AppComponent, {
      gameType: context.gameType,
      mode: context.mode,
      playerId: context.playerId,
      getState: context.getState,
      sendGameEvent: context.sendGameEvent
    });

    // 挂载到容器
    this.app.mount(container);
  }

  /**
   * 清理资源
   */
  cleanup(): void {
    if (this.app) {
      this.app.unmount();
      this.app = null;
    }
    this._container = null;
    this._context = null;
  }

  /**
   * 状态更新回调
   */
  onStateUpdate(isFull: boolean, state: GameState, version: number): void {
    // 触发全局事件通知组件更新
    window.dispatchEvent(new CustomEvent('game-state-update', {
      detail: { state, version, isFull }
    }));
  }

  /**
   * 游戏事件回调
   */
  onGameEvent(eventType: string, data: any): void {
    // 触发全局事件通知组件
    window.dispatchEvent(new CustomEvent('game-event', {
      detail: { eventType, data }
    }));
  }
}

/**
 * 创建 Visualizer 实例
 * 此函数被暴露到 window 对象，供 AIGA 前端加载调用
 */
function createVisualizer(): VisualizerInstance {
  return new GuessNumberVisualizer();
}

// 将 createVisualizer 暴露到全局 window 对象
(window as any).createVisualizer = createVisualizer;

export default GuessNumberVisualizer;
export { createVisualizer };
