import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { ConnectionType, ServerMessage, ClientMessage } from '@/types'
import { useAuthStore } from './auth'

export type ConnectionStatus = 'disconnected' | 'connecting' | 'connected' | 'reconnecting' | 'error'

export const useWebSocketStore = defineStore('websocket', () => {
  // State
  const ws = ref<WebSocket | null>(null)
  const status = ref<ConnectionStatus>('disconnected')
  const lastError = ref<string | null>(null)
  const reconnectAttempts = ref(0)
  const maxReconnectAttempts = ref(5)
  const reconnectDelay = 3000 // 3秒

  // 心跳相关
  const lastPongTime = ref<number>(0)
  const heartbeatInterval = ref<number>(30000) // 30秒
  const heartbeatTimeout = ref<number>(10000) // 10秒
  let heartbeatTimer: ReturnType<typeof setInterval> | null = null
  let pongTimeoutTimer: ReturnType<typeof setTimeout> | null = null

  // 当前连接信息
  const currentGameId = ref<string>('')
  const currentConnectionType = ref<ConnectionType>('viewer')

  // Getters
  const isConnected = computed(() => status.value === 'connected')
  const isConnecting = computed(() => status.value === 'connecting')
  const canReconnect = computed(() => reconnectAttempts.value < maxReconnectAttempts.value)

  // Actions

  /**
   * 建立 WebSocket 连接
   */
  function connect(gameId: string, type: ConnectionType = 'viewer'): Promise<void> {
    return new Promise((resolve, reject) => {
      if (ws.value?.readyState === WebSocket.OPEN) {
        console.log('WebSocket already connected')
        resolve()
        return
      }

      const authStore = useAuthStore()
      const token = authStore.token

      if (!token) {
        const error = 'No authentication token available'
        lastError.value = error
        status.value = 'error'
        reject(new Error(error))
        return
      }

      status.value = 'connecting'
      lastError.value = null
      currentGameId.value = gameId
      currentConnectionType.value = type

      // 构建 WebSocket URL
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
      const wsUrl = `${protocol}//${window.location.host}/ws/${type}/${gameId}?token=${token}`

      console.log(`Connecting to WebSocket: ${wsUrl}`)

      try {
        ws.value = new WebSocket(wsUrl)

        ws.value.onopen = () => {
          console.log('WebSocket connected')
          status.value = 'connected'
          reconnectAttempts.value = 0
          startHeartbeat()
          resolve()
        }

        ws.value.onmessage = (event) => {
          handleMessage(event.data)
        }

        ws.value.onclose = (event) => {
          console.log(`WebSocket closed: ${event.code} ${event.reason}`)
          cleanup()

          if (!event.wasClean && canReconnect.value) {
            attemptReconnect()
          } else {
            status.value = 'disconnected'
          }
        }

        ws.value.onerror = (error) => {
          console.error('WebSocket error:', error)
          lastError.value = 'Connection error'
          status.value = 'error'
          reject(error)
        }
      } catch (error) {
        console.error('Failed to create WebSocket:', error)
        status.value = 'error'
        lastError.value = 'Failed to create connection'
        reject(error)
      }
    })
  }

  /**
   * 断开 WebSocket 连接
   */
  function disconnect(): void {
    if (ws.value) {
      // 发送关闭前的清理
      stopHeartbeat()

      if (ws.value.readyState === WebSocket.OPEN) {
        ws.value.close(1000, 'Client disconnect')
      }

      ws.value = null
    }

    status.value = 'disconnected'
    reconnectAttempts.value = 0
    lastError.value = null
  }

  /**
   * 尝试重新连接
   */
  function attemptReconnect(): void {
    if (reconnectAttempts.value >= maxReconnectAttempts.value) {
      status.value = 'error'
      lastError.value = 'Max reconnection attempts reached'
      return
    }

    status.value = 'reconnecting'
    reconnectAttempts.value++

    console.log(`Attempting to reconnect... (${reconnectAttempts.value}/${maxReconnectAttempts})`)

    setTimeout(() => {
      connect(currentGameId.value, currentConnectionType.value).catch(() => {
        // 连接失败，会在 onclose 中再次触发重连
      })
    }, reconnectDelay)
  }

  /**
   * 发送消息到服务器
   */
  function send(message: ClientMessage): boolean {
    if (!ws.value || ws.value.readyState !== WebSocket.OPEN) {
      console.error('WebSocket is not connected')
      return false
    }

    try {
      ws.value.send(JSON.stringify(message))
      return true
    } catch (error) {
      console.error('Failed to send message:', error)
      return false
    }
  }

  /**
   * 发送 ping 心跳
   */
  function sendPing(): void {
    const message: ClientMessage = {
      type: 'ping',
      payload: {
        timestamp: Date.now()
      }
    }
    send(message)

    // 设置 pong 超时检测
    if (pongTimeoutTimer) {
      clearTimeout(pongTimeoutTimer)
    }

    pongTimeoutTimer = setTimeout(() => {
      console.warn('Pong timeout, connection may be lost')
      // 如果超时没有收到 pong，尝试重连
      if (ws.value) {
        ws.value.close()
      }
    }, heartbeatTimeout.value)
  }

  /**
   * 请求全量状态
   */
  function requestState(): void {
    const message: ClientMessage = {
      type: 'state_request',
      payload: {}
    }
    send(message)
  }

  /**
   * 发送游戏事件
   */
  function sendGameEvent(eventType: string, data: Record<string, any>): void {
    const message: ClientMessage = {
      type: 'game_event',
      payload: {
        game_id: currentGameId.value,
        event_type: eventType,
        data,
        timestamp: new Date().toISOString()
      }
    }
    send(message)
  }

  /**
   * 处理收到的消息
   */
  function handleMessage(data: string): void {
    try {
      const message = JSON.parse(data) as ServerMessage

      switch (message.type) {
        case 'pong':
          handlePong(message.payload)
          break
        case 'state_full':
        case 'state_delta':
        case 'game_event':
        case 'system_event':
        case 'error':
        case 'validation_request':
          // 这些消息由游戏状态 store 处理
          // 通过事件总线或回调机制传递
          emitMessage(message)
          break
        default:
          console.warn('Unknown message type:', message.type)
      }
    } catch (error) {
      console.error('Failed to parse message:', error)
    }
  }

  /**
   * 处理 pong 响应
   */
  function handlePong(payload: any): void {
    lastPongTime.value = Date.now()

    // 清除 pong 超时定时器
    if (pongTimeoutTimer) {
      clearTimeout(pongTimeoutTimer)
      pongTimeoutTimer = null
    }

    // 可以计算延迟
    if (payload?.ping_timestamp) {
      // const latency = Date.now() - payload.ping_timestamp
      // console.log(`WebSocket latency: ${latency}ms`)
    }
  }

  /**
   * 启动心跳
   */
  function startHeartbeat(): void {
    stopHeartbeat()

    heartbeatTimer = setInterval(() => {
      if (status.value === 'connected') {
        sendPing()
      }
    }, heartbeatInterval.value)
  }

  /**
   * 停止心跳
   */
  function stopHeartbeat(): void {
    if (heartbeatTimer) {
      clearInterval(heartbeatTimer)
      heartbeatTimer = null
    }

    if (pongTimeoutTimer) {
      clearTimeout(pongTimeoutTimer)
      pongTimeoutTimer = null
    }
  }

  /**
   * 清理资源
   */
  function cleanup(): void {
    stopHeartbeat()
    ws.value = null
  }

  // 消息监听器列表
  const messageListeners: Set<(message: ServerMessage) => void> = new Set()

  /**
   * 添加消息监听器
   */
  function addMessageListener(listener: (message: ServerMessage) => void): () => void {
    messageListeners.add(listener)
    return () => {
      messageListeners.delete(listener)
    }
  }

  /**
   * 发送消息到所有监听器
   */
  function emitMessage(message: ServerMessage): void {
    messageListeners.forEach(listener => {
      try {
        listener(message)
      } catch (error) {
        console.error('Error in message listener:', error)
      }
    })
  }

  return {
    // State
    ws,
    status,
    lastError,
    reconnectAttempts,
    maxReconnectAttempts,
    currentGameId,
    currentConnectionType,

    // Getters
    isConnected,
    isConnecting,
    canReconnect,

    // Actions
    connect,
    disconnect,
    send,
    sendPing,
    requestState,
    sendGameEvent,
    addMessageListener,
  }
})
