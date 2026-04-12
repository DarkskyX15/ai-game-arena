/**
 * Visualizer 类型定义
 *
 * 游戏开发者实现 Visualizer 时需遵循的接口规范
 * 与前端 VisualizerInstance 和 Python RendererBase 保持一致
 */

/**
 * Visualizer 上下文
 * 与前端 VisualizerContext 和 Python RendererBase.core 对应
 */
export interface VisualizerContext {
  /** 游戏 ID */
  gameId: string;

  /** 游戏类型 */
  gameType: string;

  /** 当前玩家 ID */
  playerId: string | null;

  /** 模式：player 或 viewer */
  mode: 'player' | 'viewer';

  /**
   * 获取当前游戏状态
   * @returns 包含状态和版本的对象
   */
  getState: () => { state: any; version: number };

  /**
   * 发送游戏事件到服务器
   * @param eventType - 事件类型
   * @param data - 事件数据
   */
  sendGameEvent: (eventType: string, data: any) => Promise<void>;

  /**
   * 异步获取资源文件的 Blob URL
   * @param filename - 文件名（使用 manifest 中的 real_path）
   * @returns Promise<Blob URL>，如果文件不存在则返回 null
   */
  getBlob: (filename: string) => Promise<string | null>;
}

/**
 * Visualizer 实例接口
 * 与前端 VisualizerInstance 和 Python RendererBase 保持一致
 *
 * 职责：
 * 1. 处理 GameRoom 转发的 game_event（onGameEvent）
 * 2. 处理 GameRoom 推送的状态更新（onStateUpdate）
 * 3. 通过注入的 sendGameEvent 向服务器发送游戏事件
 * 4. 通过 getState 主动获取当前游戏状态
 */
export interface VisualizerInstance {
  /**
   * 初始化 Visualizer
   * 对应 Python: initialize()
   * @param container - 容器元素
   * @param context - Visualizer 上下文
   */
  initialize(container: HTMLElement, context: VisualizerContext): void;

  /**
   * 清理 Visualizer，释放资源
   * 对应 Python: cleanup()
   */
  cleanup(): void;

  /**
   * 状态更新回调
   * 对应 Python: on_state_update()
   * 由 GameRoom 在接收到 state_full/state_delta 后调用
   * @param isFull - 是否为全量状态更新
   * @param state - 当前游戏状态
   * @param version - 状态版本号
   */
  onStateUpdate(isFull: boolean, state: any, version: number): void;

  /**
   * 游戏事件回调
   * 对应 Python: on_game_event()
   * 由 GameRoom 在接收到 game_event 后调用
   * @param eventType - 事件类型，如 "action_request", "game_over"
   * @param data - 事件数据
   */
  onGameEvent(eventType: string, data: any): void;
}
