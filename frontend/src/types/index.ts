// ==================== 基础类型 ====================

/**
 * 用户角色
 */
export type UserRole = 'user' | 'trusted' | 'admin'

/**
 * 用户类型
 * 与后端 UserResponse 保持一致
 */
export interface User {
  user_id: string
  username: string
  email: string
  role: UserRole
  created_at: string
}

/**
 * 分页数据类型
 */
export interface PaginatedData<T> {
  items: T[]
  total: number
  page: number
  pageSize: number
}

// ==================== 游戏相关类型 ====================

/**
 * 游戏状态
 * 与后端保持一致: waiting/playing/finished
 */
export type GameStatus = 'waiting' | 'playing' | 'finished'

/**
 * 玩家角色
 */
export type PlayerRole = 'host' | 'player'

/**
 * 玩家信息
 * 与后端 PlayerInfo 保持一致
 */
export interface PlayerInfo {
  user_id: string
  username: string
  role: PlayerRole
  is_connected: boolean
}

/**
 * 游戏信息
 * 与后端 GameResponse 保持一致
 */
export interface Game {
  game_id: string
  session_name: string
  game_type: string
  host_user_id: string
  host_user: string
  status: GameStatus
  players: PlayerInfo[]
  config: Record<string, any>
  created_at: string
  started_at?: string
}

/**
 * 创建游戏请求
 * 与后端 GameCreate 保持一致
 * 注意：max_players 已合并到 config 中
 */
export interface CreateGameRequest {
  game_type: string
  config: Record<string, any>
  session_name?: string
}

// ==================== WebSocket 类型 ====================

/**
 * 客户端发送的消息类型
 * 与后端 ClientMessage 保持一致: ping, game_event
 */
export type ClientMessageType = 'ping' | 'game_event' | 'state_request'

/**
 * 客户端消息基础接口
 */
export interface ClientMessage {
  type: ClientMessageType
  payload?: any
}

/**
 * Ping 消息
 * 客户端发送心跳
 */
export interface PingMessage extends ClientMessage {
  type: 'ping'
  payload: {
    timestamp: number
  }
}

/**
 * 游戏事件消息（客户端发送）
 * 用于提交玩家动作
 */
export interface ClientGameEventMessage extends ClientMessage {
  type: 'game_event'
  payload: {
    event_type: string
    data?: Record<string, any>
  }
}

/**
 * 状态请求消息
 * 客户端请求全量状态
 */
export interface StateRequestMessage extends ClientMessage {
  type: 'state_request'
}

/**
 * 服务器消息类型
 * 与后端 ServerMessage 保持一致
 */
export type ServerMessageType =
  | 'state_full'
  | 'state_delta'
  | 'validation_request'
  | 'game_event'
  | 'system_event'
  | 'pong'
  | 'error'

/**
 * 服务器消息基础接口
 */
export interface ServerMessage {
  type: ServerMessageType
  payload?: any
  timestamp: number
}

/**
 * 全量状态消息
 */
export interface StateFullMessage extends ServerMessage {
  type: 'state_full'
  payload: {
    state: any
    version: number
  }
}

/**
 * 增量状态消息
 */
export interface StateDeltaMessage extends ServerMessage {
  type: 'state_delta'
  payload: {
    game_id: string
    patch: any[]
    version: number
  }
}

/**
 * 状态校验请求消息
 * 服务端要求客户端校验状态一致性
 */
export interface ValidationRequestMessage extends ServerMessage {
  type: 'validation_request'
  payload: {
    game_id: string
    state_hash: string
    sync_count: number
  }
}

/**
 * 游戏事件消息（服务端发送）
 */
export interface GameEventMessage extends ServerMessage {
  type: 'game_event'
  payload: {
    game_id: string
    event_type: string
    data: any
    target_player_id?: string
    timestamp: string
  }
}

/**
 * Pong 消息
 * 服务端心跳响应
 */
export interface PongMessage extends ServerMessage {
  type: 'pong'
  payload: {
    ping_timestamp: number
    server_timestamp: number
  }
}

/**
 * 系统事件类型
 */
export type SystemEventType =
  | 'authenticated'
  | 'player_joined'
  | 'player_left'
  | 'game_started'
  | 'game_ended'
  | 'game_paused'
  | 'game_resumed'

/**
 * 系统事件消息
 */
export interface SystemEventMessage extends ServerMessage {
  type: 'system_event'
  payload: {
    event_type: SystemEventType
    data: any
    timestamp: string
  }
}

/**
 * 错误消息
 */
export interface ErrorMessage extends ServerMessage {
  type: 'error'
  payload: {
    code: string
    message: string
  }
}

/**
 * 服务端发送的消息联合类型
 */
export type ServerMessageUnion =
  | StateFullMessage
  | StateDeltaMessage
  | ValidationRequestMessage
  | GameEventMessage
  | SystemEventMessage
  | PongMessage
  | ErrorMessage

/**
 * 客户端发送的消息联合类型
 */
export type ClientMessageUnion =
  | PingMessage
  | ClientGameEventMessage
  | StateRequestMessage

/**
 * WebSocket 连接类型
 */
export type ConnectionType = 'player' | 'viewer'

// ==================== Visualizer 类型 ====================

/**
 * Visualizer 文件信息
 * 与后端 FileManifestEntry 保持一致
 */
export interface VisualizerFile {
  type: string
  hash_name: string
  real_path: string
  hash: string
  size: number
}

/**
 * Visualizer 清单
 * 与后端 ImportManifest 保持一致
 */
export interface VisualizerManifest {
  game_type: string
  version: string
  files: VisualizerFile[]
}

/**
 * Visualizer 初始化选项
 */
export interface VisualizerOptions {
  /**
   * 获取当前游戏状态
   */
  getState: () => { state: any; version: number }

  /**
   * 发送游戏事件到服务器
   */
  sendGameEvent: (eventType: string, data: any) => void
}

/**
 * Visualizer 上下文
 * 与 Python RendererBase 的 core 属性对应
 */
export interface VisualizerContext {
  /**
   * 游戏 ID
   */
  gameId: string

  /**
   * 游戏类型
   */
  gameType: string

  /**
   * 玩家 ID
   */
  playerId: string | null

  /**
   * 模式：玩家或观战者
   */
  mode: 'player' | 'viewer'

  /**
   * 获取当前游戏状态
   */
  getState: () => { state: any; version: number }

  /**
   * 发送游戏事件到服务器
   */
  sendGameEvent: (eventType: string, data: any) => Promise<void>

  /**
   * 异步获取资源文件的 Blob URL
   * @param filename - 文件名（使用 manifest 中的 real_path）
   * @returns Promise<Blob URL>，如果文件不存在则返回 null
   */
  getBlob: (filename: string) => Promise<string | null>

  /**
   * 获取当前 Visualizer 实例的唯一 ID
   *
   * 由前端平台分配的正整数，每个 Visualizer 实例唯一。
   * 游戏模块可用此 ID 隔离 window 事件、DOM 节点等。
   */
  getVID: () => number
}

/**
 * Visualizer 实例接口
 * 与 Python RendererBase 保持一致
 */
export interface VisualizerInstance {
  /**
   * 初始化 Visualizer
   * 对应 Python: initialize()
   */
  initialize(container: HTMLElement, context: VisualizerContext): void

  /**
   * 清理 Visualizer
   * 对应 Python: cleanup()
   */
  cleanup(): void

  /**
   * 状态更新回调
   * 对应 Python: on_state_update()
   */
  onStateUpdate(isFull: boolean, state: any, version: number): void

  /**
   * 游戏事件回调
   * 对应 Python: on_game_event()
   */
  onGameEvent(eventType: string, data: any): void
}

// ==================== API Key 类型 ====================

/**
 * API Key 信息
 * 与后端 APIKeyResponse / APIKeyResponseWithoutKey 保持一致
 */
export interface ApiKey {
  api_key_id: string
  name: string
  key?: string // 只在创建时返回
  created_at: string
  last_used_at?: string
  is_active: boolean
}

// ==================== 认证相关类型 ====================

/**
 * 登录请求
 * 与后端 OAuth2PasswordRequestForm 保持一致
 */
export interface LoginRequest {
  username: string // 可以是用户名或邮箱
  password: string
}

/**
 * 注册请求
 * 与后端 UserCreate 保持一致
 */
export interface RegisterRequest {
  username: string
  email: string
  password: string
}

/**
 * 登录响应
 * 与后端 TokenResponse 保持一致
 */
export interface LoginResponse {
  access_token: string
  token_type: string
  expires_in: number
}

// ==================== 系统事件类型 ====================

/**
 * 系统事件请求
 * 与后端 SystemEventRequest 保持一致
 */
export interface SystemEventRequest {
  event_type: string
  data?: Record<string, any>
}

// ==================== 健康检查类型 ====================

/**
 * 健康检查响应
 * 与后端 HealthCheckResponse 保持一致
 */
export interface HealthCheckResponse {
  status: string
  timestamp: string
  version: string
}

/**
 * 就绪检查响应
 * 与后端 ReadinessCheckResponse 保持一致
 */
export interface ReadinessCheckResponse {
  ready: boolean
  checks: Record<string, string>
}

/**
 * 游戏数量统计响应
 * 与后端 GameCountResponse 保持一致
 */
export interface GameCountResponse {
  total: number
}

/**
 * 用户数量统计响应
 * 与后端 UserCountResponse 保持一致
 */
export interface UserCountResponse {
  total: number
}
