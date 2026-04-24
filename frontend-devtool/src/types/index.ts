/**
 * DevTools 类型定义
 */

// 面板类型
export type PanelType = 'renderer' | 'visualizer';

// 面板展开状态
export interface PanelState {
  leftExpanded: boolean;
  rightExpanded: boolean;
}

// 事件类型
export interface DevEvent {
  id: string;
  type: string;
  direction: 'C2S' | 'S2C' | 'Error';
  timestamp: number;
  data: any;
}

// 游戏状态
export interface GameState {
  gameId: string;
  status: string;
  players: any[];
  config: any;
}

// ============================================
// WebSocket 消息类型定义
// ============================================

// WebSocket 连接状态
export type WSConnectionStatus = 'disconnected' | 'connecting' | 'connected' | 'error';

// C2S 消息类型 (Client to Server)
export type C2SMessageType = 
  | 'game_start'
  | 'game_stop'
  | 'add_player'
  | 'remove_player'
  | 'disconnect_player'
  | 'game_event'
  | 'get_state'
  | 'ping'
  | 'reload';

// S2C 消息类型 (Server to Client)
export type S2CMessageType =
  | 'state_full'
  | 'state_delta'
  | 'system_event'
  | 'game_event'
  | 'pong'
  | 'error';

// 基础消息结构
export interface WSMessage {
  type: C2SMessageType | S2CMessageType;
  payload: any;
}

// C2S: 游戏控制
export interface GameStartMessage {
  type: 'game_start';
  payload: {};
}

export interface GameStopMessage {
  type: 'game_stop';
  payload: {};
}

// C2S: 玩家管理
export interface AddPlayerMessage {
  type: 'add_player';
  payload: {
    nickname: string;
    player_type?: 'human' | 'agent' | 'viewer';
  };
}

export interface RemovePlayerMessage {
  type: 'remove_player';
  payload: {
    player_id: string;
  };
}

export interface DisconnectPlayerMessage {
  type: 'disconnect_player';
  payload: {
    player_id: string;
  };
}

// C2S: 游戏事件
export interface GameEventC2SMessage {
  type: 'game_event';
  payload: {
    player_id: string;
    action: string;
    data: any;
  };
}

// C2S: 其他
export interface PingMessage {
  type: 'ping';
  payload: {};
}

export interface GetStateMessage {
  type: 'get_state';
  payload: {};
}

export interface ReloadMessage {
  type: 'reload';
  payload: {};
}

// S2C: 状态同步
export interface StateFullMessage {
  type: 'state_full';
  payload: {
    game_id: string;
    state: any;
    version: number;
  };
}

export interface StateDeltaMessage {
  type: 'state_delta';
  payload: {
    game_id: string;
    patch: any[]; // JSON Patch
    version: number;
  };
}

// S2C: 事件
export interface SystemEventMessage {
  type: 'system_event';
  payload: {
    event: string;
    data: any;
  };
}

export interface GameEventS2CMessage {
  type: 'game_event';
  payload: {
    player_id: string;
    action: string;
    data: any;
  };
}

// S2C: 其他
export interface PongMessage {
  type: 'pong';
  payload: {};
}

export interface ErrorMessage {
  type: 'error';
  payload: {
    code: string;
    message: string;
  };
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
  status: 'waiting' | 'playing' | 'paused' | 'ended';
  players: PlayerInfo[];
  config: any;
  game_state: any;
  version: number;
}

// ============================================
// 标签页类型定义
// ============================================

/** 标签页项 */
export interface TabItem {
  id: string;
  label: string;
  instanceId: string;
}

/** Renderer 实例 */
export interface RendererInstance {
  id: string;
  playerId: string;
  nickname: string;
  mode: 'player' | 'viewer';
  gameId: string;
  // 本地状态
  clientEvents: DevEvent[];
  rendererEvents: DevEvent[];
  rendererLogs: Array<{ timestamp: number; level: string; message: string }>;
  rendererState: any;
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
  state: any;
  board: any;
}

/** 日志项 */
export interface LogEntry {
  timestamp: number;
  level: 'debug' | 'info' | 'warn' | 'error';
  message: string;
}
