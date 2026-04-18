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
