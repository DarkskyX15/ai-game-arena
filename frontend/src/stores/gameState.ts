import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { GameEventMessage, SystemEventMessage } from '@/types'
import * as jsonpatch from 'fast-json-patch'

export const useGameStateStore = defineStore('gameState', () => {
  // State
  const gameState = ref<Record<string, any> | null>(null)
  const stateVersion = ref<number>(0)
  const stateHash = ref<string>('')
  const syncCount = ref<number>(0)
  const isStateValid = ref<boolean>(true)

  // 玩家信息
  const playerId = ref<string>('')
  const gameType = ref<string>('')

  // 事件历史
  const eventHistory = ref<Array<{ type: string; data: any; timestamp: number }>>([])
  const maxEventHistory = 100

  // 系统事件
  const systemEvents = ref<Array<SystemEventMessage['payload']>>([])

  // Getters
  const currentState = computed(() => gameState.value)
  const hasState = computed(() => gameState.value !== null)

  // Actions

  /**
   * 应用全量状态
   * @returns 是否成功应用
   */
  function applyFullState(payload: { state: Record<string, any>; version: number }): boolean {
    try {
      gameState.value = JSON.parse(JSON.stringify(payload.state))
      stateVersion.value = payload.version
      syncCount.value++
      isStateValid.value = true

      console.log(`[gameState] Applied full state, version=${payload.version}`)
      return true
    } catch (error) {
      console.error('[gameState] Failed to apply full state:', error)
      return false
    }
  }

  /**
   * 应用增量状态（JSON Patch）
   * @returns 是否成功应用，失败时调用方应请求全量状态
   */
  function applyDeltaState(payload: { patch: jsonpatch.Operation[]; version: number }): boolean {
    if (!gameState.value) {
      console.warn('[gameState] Cannot apply patch: no state initialized')
      return false
    }

    // 版本检查
    if (payload.version !== stateVersion.value + 1) {
      console.warn(`[gameState] Version mismatch: current=${stateVersion.value}, received=${payload.version}`)
      return false
    }

    try {
      // 使用 fast-json-patch 应用 JSON Patch
      const result = jsonpatch.applyPatch(gameState.value, payload.patch, true, false)
      // 更新 gameState 引用以触发响应式更新
      gameState.value = result.newDocument
      stateVersion.value = payload.version
      syncCount.value++

      console.log(`[gameState] Applied patch, version=${payload.version}`)
      return true
    } catch (error) {
      console.error('[gameState] Failed to apply patch:', error)
      isStateValid.value = false
      return false
    }
  }

  /**
   * 处理游戏事件
   */
  function handleGameEvent(message: GameEventMessage): void {
    const { event_type, data, timestamp } = message.payload

    // 添加到事件历史
    addToEventHistory({
      type: event_type,
      data,
      timestamp: new Date(timestamp).getTime()
    })

    console.log(`Game event: ${event_type}`, data)
  }

  /**
   * 处理系统事件
   */
  function handleSystemEvent(message: SystemEventMessage): void {
    const payload = message.payload

    // 添加到系统事件列表
    systemEvents.value.push(payload)

    // 限制历史数量
    if (systemEvents.value.length > maxEventHistory) {
      systemEvents.value.shift()
    }

    // 处理特定事件
    switch (payload.event_type) {
      case 'authenticated':
        playerId.value = payload.data.player_id || ''
        gameType.value = payload.data.game_type || ''
        console.log(`Authenticated as ${playerId.value}, game type: ${gameType.value}`)
        break
      case 'player_joined':
        console.log('Player joined:', payload.data)
        break
      case 'player_left':
        console.log('Player left:', payload.data)
        break
      case 'game_started':
        console.log('Game started')
        break
      case 'game_ended':
        console.log('Game ended:', payload.data)
        break
      case 'game_paused':
        console.log('Game paused')
        break
      case 'game_resumed':
        console.log('Game resumed')
        break
    }
  }

  /**
   * 处理状态校验请求
   * @returns 是否校验通过，false 表示需要请求全量状态
   */
  async function handleValidationRequest(payload: { state_hash: string; sync_count: number }): Promise<boolean> {
    const currentHash = await calculateStateHash(gameState.value)

    if (currentHash !== payload.state_hash) {
      console.warn(`[gameState] State hash mismatch: local=${currentHash}, server=${payload.state_hash}`)
      isStateValid.value = false
      return false
    } else {
      console.log('[gameState] State validation passed')
      isStateValid.value = true
      return true
    }
  }

  /**
   * 添加事件到历史
   */
  function addToEventHistory(event: { type: string; data: any; timestamp: number }): void {
    eventHistory.value.push(event)

    // 限制历史数量
    if (eventHistory.value.length > maxEventHistory) {
      eventHistory.value.shift()
    }
  }

  /**
   * 计算状态哈希 (SHA256)
   * 与后端 StateManager 保持一致
   */
  async function calculateStateHash(state: Record<string, any> | null): Promise<string> {
    if (!state) return ''

    // 使用 SHA256 哈希，与后端保持一致
    const stateJson = JSON.stringify(state, Object.keys(state).sort())
    const encoder = new TextEncoder()
    const data = encoder.encode(stateJson)
    const hashBuffer = await crypto.subtle.digest('SHA-256', data)
    const hashArray = Array.from(new Uint8Array(hashBuffer))
    return hashArray.map(b => b.toString(16).padStart(2, '0')).join('')
  }

  /**
   * 重置状态
   */
  function reset(): void {
    gameState.value = null
    stateVersion.value = 0
    stateHash.value = ''
    syncCount.value = 0
    isStateValid.value = true
    playerId.value = ''
    gameType.value = ''
    eventHistory.value = []
    systemEvents.value = []
  }

  return {
    // State
    gameState,
    stateVersion,
    stateHash,
    syncCount,
    isStateValid,
    playerId,
    gameType,
    eventHistory,
    systemEvents,

    // Getters
    currentState,
    hasState,

    // Actions
    handleGameEvent,
    handleSystemEvent,
    handleValidationRequest,
    applyFullState,
    applyDeltaState,
    reset,
  }
})
