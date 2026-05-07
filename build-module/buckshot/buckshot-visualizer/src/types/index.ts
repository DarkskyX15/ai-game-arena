/**
 * 恶魔轮盘 — 游戏状态类型定义
 */
export interface PlayerState {
  id: string
  nickname: string
  role: 'dealer' | 'challenger'
  hp: number
  max_hp: number
  chances: number
  items: string[]
  is_cuffed: boolean
  cuffed_turns_remaining: number
}

export interface ChamberState {
  shells: Array<'live' | 'blank'>
  current_index: number
  total_shells: number
  remaining: number
}

export interface ShellSelectionState {
  half_shells: number
  phase: 'waiting' | 'first_selecting' | 'second_selecting' | 'done'
  choices: Record<string, { live: number; blank: number }>
  first_selector: string
  second_selector: string
}

export interface RoundInfo {
  round_number: number
  sub_round_number: number
}

export interface GameConfig {
  initial_chances: number
  hp_min: number
  hp_max: number
  half_min_shells: number
  half_max_shells: number
  live_constraints: Record<string, [number, number]>
  blank_constraints: Record<string, [number, number]>
  items_per_refill: number
  max_items: number
  enable_extended_items: boolean
  first_player: string
}

export interface GameState {
  game_id: string
  status: 'waiting' | 'playing' | 'finished'
  phase: 'waiting' | 'shell_selection' | 'playing' | 'finished'
  players: PlayerState[]
  config: GameConfig
  round: RoundInfo | null
  chamber: ChamberState | null
  shell_selection: ShellSelectionState | null
  current_turn: string | null
  turn_phase: 'item_phase' | 'shooting_phase'
  handsaw_active: boolean
  winner: string | null
  game_over_reason: string | null
  last_sub_round_loser: string | null
}

export const ITEM_EMOJI: Record<string, string> = {
  magnifier: '🔍',
  cigarette: '🚬',
  beer: '🍺',
  handcuffs: '🔒',
  handsaw: '🪚',
  burner_phone: '📱',
  expired_medicine: '💊',
  inverter: '🔄',
  adrenaline: '💉',
}

export const ITEM_NAMES: Record<string, string> = {
  magnifier: '放大镜',
  cigarette: '香烟',
  beer: '啤酒',
  handcuffs: '手铐',
  handsaw: '手锯',
  burner_phone: '一次性手机',
  expired_medicine: '过期药物',
  inverter: '逆变器',
  adrenaline: '肾上腺素',
}

/** 回合动作记录 */
export interface TurnAction {
  type: 'item_used' | 'shot'
  playerId: string
  item?: string
  itemName?: string
  itemEmoji?: string
  effectMessage?: string
  target?: string
  shellType?: string
  damage?: number
}

/** 聊天消息 */
export interface ChatMessage {
  senderId: string
  senderName: string
  text: string
  timestamp: number
  type?: 'chat' | 'round' | 'item' | 'shot' | 'llm'
}

/**
 * Visualizer 上下文（由 AIGA 前端注入）
 */
export interface VisualizerContext {
  gameId: string
  gameType: string
  playerId: string | null
  mode: 'player' | 'viewer'
  getState: () => { state: any; version: number }
  sendGameEvent: (eventType: string, data: any) => Promise<void>
  getBlob: (filename: string) => Promise<string | null>
  getVID: () => number
}

/**
 * Visualizer 实例接口
 */
export interface VisualizerInstance {
  initialize(container: HTMLElement, context: VisualizerContext): void
  cleanup(): void
  onStateUpdate(isFull: boolean, state: any, version: number): void
  onGameEvent(eventType: string, data: any): void
}
