import { ref, computed } from 'vue'
import { useWebSocketStore } from '@/stores/websocket'
import { useGameStateStore } from '@/stores/gameState'
import type { ServerMessage, GameEventMessage, SystemEventMessage } from '@/types'

export type GameClientStatus = 'idle' | 'connecting' | 'connected' | 'error'

/**
 * Visualizer 回调接口
 * 用于将 Visualizer 的事件处理函数注册到 GameClientCore
 */
export interface VisualizerCallbacks {
  onStateUpdate?: (isFull: boolean, state: any, version: number) => void
  onGameEvent?: (eventType: string, data: any) => void
}

/**
 * GameClientCore - 游戏客户端核心
 * 
 * 职责：
 * - WebSocket 连接管理（建立、断开、状态维护）
 * - 服务器消息接收与分发
 * - 通过回调机制将消息转发给 Visualizer
 * 
 * 注意：此 composable 不直接持有 Visualizer 实例，
 * 而是通过 registerVisualizerCallbacks 注册回调函数来实现通信
 */
export function useGameClientCore() {
  const wsStore = useWebSocketStore()
  const gameStateStore = useGameStateStore()

  // State
  const status = ref<GameClientStatus>('idle')
  const error = ref<string | null>(null)

  // 当前游戏信息
  const currentGameId = ref<string>('')
  const currentGameType = ref<string>('')
  const currentMode = ref<'player' | 'viewer'>('viewer')

  // Visualizer 回调（通过 registerVisualizerCallbacks 注册）
  const callbacks = ref<VisualizerCallbacks>({})

  // Getters
  const isConnected = computed(() => status.value === 'connected')
  const isConnecting = computed(() => status.value === 'connecting')
  const hasError = computed(() => status.value === 'error')
  const playerId = computed(() => gameStateStore.playerId)

  // 消息监听器取消函数
  let unsubscribeMessageListener: (() => void) | null = null

  /**
   * 连接到游戏服务器
   * @param gameId - 游戏房间ID
   * @param mode - 连接模式：'player' 玩家 或 'viewer' 观察者
   */
  async function connect(gameId: string, mode: 'player' | 'viewer' = 'viewer'): Promise<void> {
    if (status.value === 'connecting') {
      return
    }

    status.value = 'connecting'
    error.value = null
    currentGameId.value = gameId
    currentMode.value = mode

    try {
      // 建立 WebSocket 连接
      await wsStore.connect(gameId, mode)

      // 订阅服务器消息（唯一的消息监听器）
      unsubscribeMessageListener = wsStore.addMessageListener(handleServerMessage)

      // 等待 authenticated 事件，确保 playerId 已设置
      if (mode === 'player') {
        await waitForAuthentication()
      }

      status.value = 'connected'
    } catch (err: any) {
      console.error('[GameClientCore] Failed to connect:', err)
      status.value = 'error'
      error.value = err.message || 'Failed to connect to game server'
      throw err
    }
  }

  /**
   * 等待认证完成（playerId 被设置）
   */
  async function waitForAuthentication(timeoutMs: number = 5000): Promise<void> {
    const startTime = Date.now()
    while (!gameStateStore.playerId && Date.now() - startTime < timeoutMs) {
      await new Promise(resolve => setTimeout(resolve, 50))
    }
    if (!gameStateStore.playerId) {
      console.warn('[GameClientCore] Authentication timeout, playerId not received')
    }
  }

  /**
   * 断开连接
   * 清理所有资源和监听器
   */
  function disconnect(): void {
    // 取消消息监听
    if (unsubscribeMessageListener) {
      unsubscribeMessageListener()
      unsubscribeMessageListener = null
    }

    // 断开 WebSocket
    wsStore.disconnect()

    // 重置状态
    status.value = 'idle'
    error.value = null
    currentGameId.value = ''
    currentGameType.value = ''
    
    // 清理回调（可选，取决于是否需要保留回调以便重连后继续使用）
    callbacks.value = {}
  }

  /**
   * 处理服务器消息
   * 根据消息类型分发到对应的处理函数
   * 注意：这是唯一的消息监听器，所有消息都通过这里处理
   */
  async function handleServerMessage(message: ServerMessage): Promise<void> {
    switch (message.type) {
      case 'state_full':
        await handleStateFull(message)
        break
      case 'state_delta':
        await handleStateDelta(message)
        break
      case 'game_event':
        handleGameEvent(message as GameEventMessage)
        break
      case 'system_event':
        gameStateStore.handleSystemEvent(message as SystemEventMessage)
        break
      case 'validation_request':
        await handleValidationRequest(message.payload)
        break
      case 'error':
        console.error('[GameClientCore] Server error:', message.payload)
        break
    }
  }

  /**
   * 处理全量状态更新
   * 应用状态到 gameStateStore，失败时请求全量状态
   */
  async function handleStateFull(message: ServerMessage): Promise<void> {
    const payload = message.payload as { state: Record<string, any>; version: number }
    const success = gameStateStore.applyFullState(payload)

    if (!success) {
      console.warn('[GameClientCore] Failed to apply full state, requesting fresh state')
      wsStore.requestState()
      return
    }

    // 转发给 Visualizer
    if (callbacks.value.onStateUpdate) {
      const state = gameStateStore.currentState
      const version = gameStateStore.stateVersion
      if (state !== null) {
        try {
          callbacks.value.onStateUpdate(true, state, version)
        } catch (err) {
          console.error('[GameClientCore] Error in onStateUpdate callback:', err)
        }
      }
    }
  }

  /**
   * 处理增量状态更新
   * 应用 patch 到 gameStateStore，失败时请求全量状态
   */
  async function handleStateDelta(message: ServerMessage): Promise<void> {
    const payload = message.payload as { patch: any[]; version: number }
    const success = gameStateStore.applyDeltaState(payload)

    if (!success) {
      console.warn('[GameClientCore] Failed to apply delta state, requesting full state')
      wsStore.requestState()
      return
    }

    // 转发给 Visualizer
    if (callbacks.value.onStateUpdate) {
      const state = gameStateStore.currentState
      const version = gameStateStore.stateVersion
      if (state !== null) {
        try {
          callbacks.value.onStateUpdate(false, state, version)
        } catch (err) {
          console.error('[GameClientCore] Error in onStateUpdate callback:', err)
        }
      }
    }
  }

  /**
   * 处理状态校验请求
   * 校验失败时请求全量状态
   */
  async function handleValidationRequest(payload: { state_hash: string; sync_count: number }): Promise<void> {
    const success = await gameStateStore.handleValidationRequest(payload)

    if (!success) {
      console.warn('[GameClientCore] State validation failed, requesting full state')
      wsStore.requestState()
    }
  }

  /**
   * 处理游戏事件
   * 将事件转发给已注册的 Visualizer 回调
   */
  function handleGameEvent(message: GameEventMessage): void {
    // 注意：gameStateStore 已经通过自己订阅的监听器处理了事件
    // 这里只需要通过回调转发给 Visualizer
    if (callbacks.value.onGameEvent) {
      const { event_type, data } = message.payload
      try {
        callbacks.value.onGameEvent(event_type, data)
      } catch (err) {
        console.error('[GameClientCore] Error in onGameEvent callback:', err)
      }
    }
  }

  /**
   * 注册 Visualizer 回调
   * 允许外部（如 VisualizerLoader）注册回调函数，用于接收状态更新和游戏事件
   * 
   * @param cbs - 回调函数对象
   * @param cbs.onStateUpdate - 状态更新回调
   * @param cbs.onGameEvent - 游戏事件回调
   */
  function registerVisualizerCallbacks(cbs: VisualizerCallbacks): void {
    callbacks.value = {
      ...callbacks.value,
      ...cbs
    }
  }

  /**
   * 发送游戏事件到服务器
   * @param eventType - 事件类型
   * @param data - 事件数据
   */
  async function sendGameEvent(eventType: string, data: any): Promise<void> {
    if (!wsStore.isConnected) {
      throw new Error('Not connected to game server')
    }

    wsStore.sendGameEvent(eventType, data)
  }

  /**
   * 更新游戏类型
   * @param gameType - 游戏类型标识
   */
  function setGameType(gameType: string): void {
    currentGameType.value = gameType
  }

  return {
    // State
    status,
    error,
    currentGameId,
    currentGameType,
    currentMode,
    playerId,

    // Getters
    isConnected,
    isConnecting,
    hasError,

    // Actions
    connect,
    disconnect,
    registerVisualizerCallbacks,
    sendGameEvent,
    setGameType
  }
}
