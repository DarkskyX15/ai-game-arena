import type { VisualizerInstance, VisualizerContext } from '@aiga/types';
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
  // 添加游戏特定字段
  [key: string]: any;
}

interface GameState {
  players: PlayerInfo[];
  status: 'waiting' | 'playing' | 'paused' | 'ended';
  currentRound: number;
  // 添加游戏特定字段
  [key: string]: any;
}

/**
 * {{gameName}} Visualizer 实现
 * 与前端 VisualizerInstance 和 Python RendererBase 保持一致
 */
class {{gameName}}Visualizer implements VisualizerInstance {
  private container: HTMLElement | null = null;
  private context: VisualizerContext | null = null;
  private currentState: GameState | null = null;
  private app: App | null = null;
  private blobUrls: string[] = []; // 跟踪创建的 Blob URL

  /**
   * 初始化 Visualizer
   * 对应 Python: initialize()
   */
  initialize(container: HTMLElement, context: VisualizerContext): void {
    this.container = container;
    this.context = context;

    // 创建 Vue 应用
    this.app = createApp(AppComponent, {
      gameType: context.gameType,
      mode: context.mode,
      playerId: context.playerId,
      getState: context.getState,
      sendGameEvent: context.sendGameEvent,
      getBlob: context.getBlob
    });

    // 挂载到容器
    this.app.mount(container);

    // 示例：加载资源
    this.loadAssets();
  }

  /**
   * 加载游戏资源示例
   */
  private async loadAssets(): Promise<void> {
    if (!this.context) return;

    try {
      // 获取图片资源的 Blob URL
      const imageUrl = await this.context.getBlob('assets/background.png');
      if (imageUrl) {
        this.blobUrls.push(imageUrl);
        console.log('Loaded image:', imageUrl);
      }

      // 获取 JSON 配置
      const configUrl = await this.context.getBlob('config/game.json');
      if (configUrl) {
        this.blobUrls.push(configUrl);
        const response = await fetch(configUrl);
        const config = await response.json();
        console.log('Loaded config:', config);
      }
    } catch (error) {
      console.error('Failed to load assets:', error);
    }
  }

  /**
   * 状态更新回调
   * 对应 Python: on_state_update()
   */
  onStateUpdate(isFull: boolean, state: GameState, version: number): void {
    this.currentState = state;

    // 通过全局事件总线或 provide/inject 将状态传递给 Vue 组件
    if (this.app) {
      // 方式1: 使用全局属性
      this.app.config.globalProperties.$gameState = state;
      this.app.config.globalProperties.$stateVersion = version;

      // 方式2: 触发自定义事件（组件中监听）
      window.dispatchEvent(new CustomEvent('game-state-update', {
        detail: { isFull, state, version }
      }));
    }
  }

  /**
   * 游戏事件回调
   * 对应 Python: on_game_event()
   */
  onGameEvent(eventType: string, data: any): void {
    console.log(`[{{gameName}}] Event: ${eventType}`, data);

    // 将事件传递给 Vue 组件
    window.dispatchEvent(new CustomEvent('game-event', {
      detail: { eventType, data }
    }));
  }

  /**
   * 清理 Visualizer，释放资源
   * 对应 Python: cleanup()
   */
  cleanup(): void {
    // 释放 Blob URL
    this.blobUrls.forEach(url => URL.revokeObjectURL(url));
    this.blobUrls = [];

    if (this.app) {
      this.app.unmount();
      this.app = null;
    }
    this.container = null;
    this.context = null;
  }
}

// 暴露到全局，供 GameRoom 调用
(window as any).createVisualizer = (): VisualizerInstance => {
  return new {{gameName}}Visualizer();
};

export default {{gameName}}Visualizer;
