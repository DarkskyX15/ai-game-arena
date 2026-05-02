import type { VisualizerInstance, VisualizerContext } from './types';
import { createApp, App } from 'vue';
import AppComponent from './App.vue';

/**
 * 游戏状态类型定义
 * 根据实际游戏需求修改
 */
interface PlayerInfo {
  id: string;
  nickname: string;
  isReady: boolean;
  [key: string]: any;
}

interface GameState {
  players: PlayerInfo[];
  status: 'waiting' | 'playing' | 'paused' | 'ended';
  currentRound: number;
  [key: string]: any;
}

class {{className}}Visualizer implements VisualizerInstance {
  private _container: HTMLElement | null = null;
  private _context: VisualizerContext | null = null;
  private app: App | null = null;

  initialize(container: HTMLElement, context: VisualizerContext): void {
    this._container = container;
    this._context = context;

    this.app = createApp(AppComponent, {
      gameType: context.gameType,
      mode: context.mode,
      playerId: context.playerId,
      getState: context.getState,
      sendGameEvent: context.sendGameEvent,
      getBlob: context.getBlob
    });

    this.app.mount(container);
  }

  cleanup(): void {
    if (this.app) {
      this.app.unmount();
      this.app = null;
    }
    this._container = null;
    this._context = null;
  }

  onStateUpdate(isFull: boolean, state: GameState, version: number): void {
    window.dispatchEvent(new CustomEvent('game-state-update', {
      detail: { state, version, isFull }
    }));
  }

  onGameEvent(eventType: string, data: any): void {
    window.dispatchEvent(new CustomEvent('game-event', {
      detail: { eventType, data }
    }));
  }
}

function createVisualizer(): VisualizerInstance {
  return new {{className}}Visualizer();
}

(window as any).createVisualizer = createVisualizer;
