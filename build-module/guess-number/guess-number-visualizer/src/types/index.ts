/**
 * Visualizer 类型定义
 *
 * 游戏开发者实现 Visualizer 时需遵循的接口规范
 * 与前端 VisualizerObject 和 Python RendererBase 保持一致
 */

/**
 * Visualizer 上下文
 *
 * 由 DevTool 前端在创建 Visualizer 实例时注入，
 * 提供与 DevServer 通信所需的所有方法和信息。
 *
 * 与前端 VisualizerContext（devtool composables/visualizerTypes.ts）
 * 和 Python RendererBase.core 对应。
 */
export interface VisualizerContext {
  /** 游戏唯一标识 */
  gameId: string

  /** 游戏类型标识（如 "guess-number"） */
  gameType: string

  /** 当前玩家 ID，viewer 模式下为 null */
  playerId: string | null

  /** 运行模式：player 可交互，viewer 仅接收广播 */
  mode: 'player' | 'viewer'

  /**
   * 获取当前完整游戏状态
   *
   * 返回当前缓存的游戏状态及其版本号。
   * Visualizer 组件可随时调用以获取最新状态用于渲染。
   *
   * @returns 包含 state（游戏状态对象）和 version（单调递增版本号）的对象
   */
  getState: () => { state: any; version: number }

  /**
   * 向 DevServer 发送游戏事件
   *
   * Visualizer 中玩家的操作（如点击按钮、输入文本等）通过此方法
   * 发送到 DevServer，由 ServerRunner 路由到 GameInterface.on_game_event()。
   *
   * @param eventType - 事件类型，由游戏模块定义（如 "action_submit"、"guess"）
   * @param data      - 事件附带数据，结构由游戏模块定义
   */
  sendGameEvent: (eventType: string, data: any) => Promise<void>

  /**
   * 获取资源文件的 Blob URL
   *
   * 用于加载游戏模块中打包的静态资源（图片、音频、配置文件等）。
   * DevServer 通过 /api/files/{filepath} 端点提供文件服务，
   * 此方法封装了 fetch + blob + createObjectURL 流程。
   *
   * @param filename - 文件名（相对于游戏包 public/ 目录的路径）
   * @returns Promise<Blob URL 字符串>，文件不存在时返回 null
   */
  getBlob: (filename: string) => Promise<string | null>

  /**
   * 获取当前 Visualizer 实例的唯一 ID
   *
   * 由前端平台分配的正整数，每个 Visualizer 实例唯一。
   */
  getVID: () => number
}

/**
 * Visualizer 实例接口
 *
 * 游戏开发者实现的 Visualizer 类必须实现此接口的所有方法。
 * DevTool 前端通过 window.createVisualizer() 工厂函数创建实例后，
 * 按生命周期依次调用 initialize → onStateUpdate / onGameEvent → cleanup。
 *
 * 生命周期：
 *   1. initialize(container, context)  — 挂载 UI，注册事件
 *   2. onStateUpdate(...) / onGameEvent(...)  — 运行时回调，可多次触发
 *   3. cleanup()  — 卸载 UI，释放资源
 *
 * 与前端 VisualizerObject（devtool composables/visualizerTypes.ts）
 * 和 Python RendererBase 保持一致。
 */
export interface VisualizerInstance {
  /**
   * 初始化 Visualizer，挂载 UI 到指定容器
   *
   * DevTool 前端在创建实例后立即调用，传入 DOM 容器和上下文对象。
   * 实现中应在此方法内创建 Vue/React/原生 DOM 并挂载到 container。
   *
   * 对应 Python RendererBase.initialize()
   *
   * @param container - 容器 DOM 元素，Visualizer UI 挂载到此节点内
   * @param context   - Visualizer 上下文，包含通信方法和游戏信息
   */
  initialize(container: HTMLElement, context: VisualizerContext): void

  /**
   * 清理资源，卸载 UI
   *
   * 当 Visualizer 标签页关闭或 DevServer 重载时调用。
   * 实现中应在此方法内卸载框架应用、移除事件监听、释放 Blob URL 等。
   * 调用后该实例不再被使用。
   *
   * 对应 Python RendererBase.cleanup()
   */
  cleanup(): void

  /**
   * 游戏状态更新回调
   *
   * DevServer 每次状态变更后通过 WebSocket 推送 state_sync 消息，
   * DevTool 前端收到后调用所有已注册 Visualizer 实例的此方法。
   *
   * 实现中通常通过 window.dispatchEvent 将状态传递给 Vue 组件。
   *
   * 对应 Python RendererBase.on_state_update()
   *
   * @param isFull  - 是否为全量状态更新（首次连接或重连时为 true）
   * @param state   - 当前游戏状态对象，结构由游戏模块的 GameState 类型定义
   * @param version - 状态版本号，单调递增，可用于检测状态变更
   */
  onStateUpdate(isFull: boolean, state: any, version: number): void

  /**
   * 游戏事件回调
   *
   * DevServer 将游戏逻辑产生的事件（如回合开始、玩家行动、游戏结束等）
   * 通过 WebSocket 广播给所有 Visualizer 实例。
   * viewer 模式仅接收广播事件（target_player_id 为 null 的情况）。
   *
   * 实现中通常通过 window.dispatchEvent 将事件传递给 Vue 组件。
   *
   * 对应 Python RendererBase.on_game_event()
   *
   * @param eventType - 事件类型，由游戏模块定义
   * @param data      - 事件附带数据，结构由游戏模块定义
   */
  onGameEvent(eventType: string, data: any): void
}
