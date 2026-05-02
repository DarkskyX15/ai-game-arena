/**
 * DevTools 类型定义
 */

// 面板类型
export type PanelType = 'renderer' | 'visualizer';

// 事件类型
export interface DevEvent {
  id: string;
  type: string;
  source: string;
  direction: 'C2S' | 'S2C' | 'Error';
  timestamp: number;
  data: any;
}

// ============================================
// WebSocket 消息类型定义
// ============================================

// WebSocket 连接状态
export type WSConnectionStatus = 'disconnected' | 'connecting' | 'connected' | 'error';

// C2S 消息类型 (Client to Server)
export type C2SMessageType =
  // Renderer 管理
  | 'create_renderer'
  | 'remove_renderer'
  | 'control_renderer'
  | 'request_renderer'
  // Visualizer 管理
  | 'connect_visualizer'
  | 'disconnect_visualizer'
  // 游戏逻辑管理
  | 'game_event'
  | 'request_state'
  | 'control_game'
  // DevServer 管理
  | 'ping'
  | 'reload';

// S2C 消息类型 (Server to Client)
export type S2CMessageType =
  // 游戏类
  | 'state_sync'
  | 'game_event'
  // Renderer
  | 'renderer_client'
  | 'renderer_comm'
  | 'renderer_log'
  | 'renderer_response'
  // 游戏逻辑
  | 'state_response'
  | 'game_comm'
  | 'visualizer_comm'
  | 'game_log'
  // 通用
  | 'pong'
  | 'error'
  | 'reloaded';

// 基础消息结构
export interface WSMessage {
  type: C2SMessageType | S2CMessageType;
  payload: any;
}

// 玩家信息
export interface PlayerInfo {
  player_id: string;
  nickname: string;
  player_type: 'human' | 'agent' | 'viewer';
  is_connected: boolean;
}

// 游戏状态（完整）
export interface GameFullState {
  game_id: string;
  status: string;
  version: number;
  players: PlayerInfo[];
  state: any;
}

// ============================================
// 标签页类型定义
// ============================================

/** Renderer 实例 */
export interface RendererInstance {
  id: string;
  playerId: string;
  nickname: string;
  // 本地状态
  clientEvents: DevEvent[];
  rendererEvents: DevEvent[];
  rendererLogs: Array<{ timestamp: number; level: string; message: string }>;
  filteredState: any;
}

/** Visualizer 实例 */
export interface VisualizerInstance {
  id: string;
  playerId: string;
  nickname: string;
  mode: 'player' | 'viewer';
  gameId: string;
  // 本地状态
  events: DevEvent[];
}

// ============================================
// 调试标记 (Markers)
// ============================================

export interface MarkersPayload {
  event_descriptor: Record<string, string[]>;
  server_descriptor: [string, string][];
  renderer_descriptor: [string, string][];
  visualizer_descriptor: [string, string][];
  client_actions: Record<string, { group: string; default_data: Record<string, any> }>;
  game_actions: Record<string, Record<string, any>>;
}

// ============================================
// 服务器运行配置 (GET /api/config)
// ============================================

export interface ServerConfig {
  load_js: boolean;
  game_type: string;
  game_id: string;
  host: string;
  port: number;
  api_prefix: string;
}
