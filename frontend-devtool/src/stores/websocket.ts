import { defineStore } from 'pinia';
import { ref, computed } from 'vue';
import type {
  WSConnectionStatus,
  C2SMessageType,
  WSMessage,
  GameFullState,
  PlayerInfo,
} from '@/types';
import {
  WS_URL,
  RECONNECT_INTERVAL,
  MAX_RECONNECT_ATTEMPTS,
  HEARTBEAT_INTERVAL,
} from '@/config/api';

// 消息处理器类型
export type MessageHandler = (message: WSMessage) => void;

export const useWebSocketStore = defineStore('websocket', () => {
  // ============================================
  // State
  // ============================================

  /** WebSocket 实例 */
  const ws = ref<WebSocket | null>(null);

  /** 连接状态 */
  const status = ref<WSConnectionStatus>('disconnected');

  /** 重连次数 */
  const reconnectAttempts = ref(0);

  /** 重连定时器 */
  const reconnectTimer = ref<number | null>(null);

  /** 心跳定时器 */
  const heartbeatTimer = ref<number | null>(null);

  /** 消息处理器列表 */
  const messageHandlers = ref<Map<string, MessageHandler[]>>(new Map());

  /** 消息历史 */
  const messageHistory = ref<WSMessage[]>([]);

  /** 当前游戏状态 */
  const gameState = ref<GameFullState | null>(null);

  /** 玩家列表 */
  const players = ref<PlayerInfo[]>([]);

  /** 最后错误信息 */
  const lastError = ref<string>('');

  // ============================================
  // Getters
  // ============================================

  const isConnected = computed(() => status.value === 'connected');
  const isConnecting = computed(() => status.value === 'connecting');
  const hasError = computed(() => status.value === 'error');;

  // ============================================
  // Actions
  // ============================================

  /**
   * 建立 WebSocket 连接
   */
  function connect(): void {
    if (ws.value?.readyState === WebSocket.OPEN) {
      console.log('[WS] 已连接，跳过');
      return;
    }

    if (ws.value?.readyState === WebSocket.CONNECTING) {
      console.log('[WS] 正在连接中，跳过');
      return;
    }

    status.value = 'connecting';
    lastError.value = '';

    try {
      console.log(`[WS] 连接到 ${WS_URL}`);
      ws.value = new WebSocket(WS_URL);

      ws.value.onopen = handleOpen;
      ws.value.onclose = handleClose;
      ws.value.onerror = handleError;
      ws.value.onmessage = handleMessage;
    } catch (error) {
      console.error('[WS] 连接失败:', error);
      status.value = 'error';
      lastError.value = String(error);
      scheduleReconnect();
    }
  }

  /**
   * 断开 WebSocket 连接
   */
  function disconnect(): void {
    clearReconnectTimer();
    clearHeartbeatTimer();

    if (ws.value) {
      ws.value.close();
      ws.value = null;
    }

    status.value = 'disconnected';
    reconnectAttempts.value = 0;
    console.log('[WS] 已断开连接');
  }

  /**
   * 重新连接
   */
  function reconnect(): void {
    disconnect();
    connect();
  }

  /**
   * 发送消息到服务器
   */
  function send(type: C2SMessageType, payload: any = {}): boolean {
    if (!ws.value || ws.value.readyState !== WebSocket.OPEN) {
      console.error('[WS] 未连接，无法发送消息');
      return false;
    }

    const message: WSMessage = { type, payload };
    
    try {
      ws.value.send(JSON.stringify(message));
      console.log('[WS] 发送:', message);
      return true;
    } catch (error) {
      console.error('[WS] 发送失败:', error);
      return false;
    }
  }

  /**
   * 注册消息处理器
   */
  function onMessage(eventType: string, handler: MessageHandler): () => void {
    const handlers = messageHandlers.value.get(eventType) || [];
    handlers.push(handler);
    messageHandlers.value.set(eventType, handlers);

    // 返回取消订阅函数
    return () => {
      const handlers = messageHandlers.value.get(eventType) || [];
      const index = handlers.indexOf(handler);
      if (index > -1) {
        handlers.splice(index, 1);
      }
    };
  }

  /**
   * 游戏控制方法
   */
  function gameStart(): boolean {
    return send('game_start');
  }

  function gameStop(): boolean {
    return send('game_stop');
  }

  function addPlayer(nickname: string, playerType: 'human' | 'agent' | 'viewer' = 'human'): boolean {
    return send('add_player', { nickname, player_type: playerType });
  }

  function removePlayer(playerId: string): boolean {
    return send('remove_player', { player_id: playerId });
  }

  function disconnectPlayer(playerId: string): boolean {
    return send('disconnect_player', { player_id: playerId });
  }

  function sendGameEvent(playerId: string, action: string, data: any): boolean {
    return send('game_event', { player_id: playerId, action, data });
  }

  function getState(): boolean {
    return send('get_state');
  }

  function reload(): boolean {
    return send('reload');
  }

  // ============================================
  // Event Handlers
  // ============================================

  function handleOpen(): void {
    console.log('[WS] 连接成功');
    status.value = 'connected';
    reconnectAttempts.value = 0;
    startHeartbeat();
  }

  function handleClose(event: CloseEvent): void {
    console.log('[WS] 连接关闭:', event.code, event.reason);
    ws.value = null;
    clearHeartbeatTimer();

    if (status.value !== 'disconnected') {
      status.value = 'disconnected';
      scheduleReconnect();
    }
  }

  function handleError(event: Event): void {
    console.error('[WS] 连接错误:', event);
    status.value = 'error';
    lastError.value = '连接错误';
  }

  function handleMessage(event: MessageEvent): void {
    try {
      const message: WSMessage = JSON.parse(event.data);
      console.log('[WS] 接收:', message);

      // 保存到历史
      messageHistory.value.push(message);
      if (messageHistory.value.length > 1000) {
        messageHistory.value.shift();
      }

      // 处理特定消息类型
      handleSpecificMessage(message);

      // 触发注册的处理器
      const handlers = messageHandlers.value.get(message.type) || [];
      handlers.forEach(handler => {
        try {
          handler(message);
        } catch (error) {
          console.error(`[WS] 消息处理器错误:`, error);
        }
      });
    } catch (error) {
      console.error('[WS] 消息解析失败:', error);
    }
  }

  function handleSpecificMessage(message: WSMessage): void {
    switch (message.type) {
      case 'state_full':
        gameState.value = message.payload;
        players.value = message.payload.state?.players || [];
        break;
      case 'state_delta':
        // 应用 JSON Patch 到当前状态
        if (gameState.value) {
          applyPatch(gameState.value, message.payload.patch);
        }
        break;
      case 'pong':
        // 心跳响应，无需处理
        break;
    }
  }

  // ============================================
  // Helpers
  // ============================================

  function scheduleReconnect(): void {
    if (reconnectAttempts.value >= MAX_RECONNECT_ATTEMPTS) {
      console.error('[WS] 达到最大重连次数，停止重连');
      lastError.value = '连接失败，已达到最大重连次数';
      return;
    }

    reconnectAttempts.value++;
    console.log(`[WS] ${RECONNECT_INTERVAL}ms 后尝试第 ${reconnectAttempts.value} 次重连...`);

    clearReconnectTimer();
    reconnectTimer.value = window.setTimeout(() => {
      connect();
    }, RECONNECT_INTERVAL);
  }

  function clearReconnectTimer(): void {
    if (reconnectTimer.value) {
      clearTimeout(reconnectTimer.value);
      reconnectTimer.value = null;
    }
  }

  function startHeartbeat(): void {
    clearHeartbeatTimer();
    heartbeatTimer.value = window.setInterval(() => {
      if (isConnected.value) {
        send('ping');
      }
    }, HEARTBEAT_INTERVAL);
  }

  function clearHeartbeatTimer(): void {
    if (heartbeatTimer.value) {
      clearInterval(heartbeatTimer.value);
      heartbeatTimer.value = null;
    }
  }

  /**
   * 简单实现 JSON Patch 应用（简化版）
   * 实际项目中可以使用 fast-json-patch 库
   */
  function applyPatch(obj: any, patch: any[]): void {
    for (const operation of patch) {
      const path = operation.path.split('/').filter((p: string) => p);
      let target = obj;
      
      for (let i = 0; i < path.length - 1; i++) {
        target = target[path[i]];
      }
      
      const key = path[path.length - 1];
      
      switch (operation.op) {
        case 'replace':
          target[key] = operation.value;
          break;
        case 'add':
          if (Array.isArray(target)) {
            target.splice(parseInt(key), 0, operation.value);
          } else {
            target[key] = operation.value;
          }
          break;
        case 'remove':
          if (Array.isArray(target)) {
            target.splice(parseInt(key), 1);
          } else {
            delete target[key];
          }
          break;
      }
    }
  }

  return {
    // State
    status,
    ws,
    messageHistory,
    gameState,
    players,
    lastError,
    reconnectAttempts,
    
    // Getters
    isConnected,
    isConnecting,
    hasError,
    
    // Actions
    connect,
    disconnect,
    reconnect,
    send,
    onMessage,
    
    // Game control
    gameStart,
    gameStop,
    addPlayer,
    removePlayer,
    disconnectPlayer,
    sendGameEvent,
    getState,
    reload,
  };
});
