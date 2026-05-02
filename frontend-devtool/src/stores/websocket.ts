import { defineStore } from 'pinia';
import { ref, computed } from 'vue';
import type {
  WSConnectionStatus,
  C2SMessageType,
  WSMessage,
  GameFullState,
  PlayerInfo,
  DevEvent,
  MarkersPayload,
  ServerConfig,
} from '@/types';
import {
  WS_URL,
  RECONNECT_INTERVAL,
  MAX_RECONNECT_ATTEMPTS,
  HEARTBEAT_INTERVAL,
  STATE_POLL_INTERVAL,
  API_BASE_URL,
  FILES_URL,
} from '@/config/api';
import { useVisualizerTabsStore } from '@/stores/visualizerTabs';
import { useRendererTabsStore } from '@/stores/rendererTabs';

// 消息处理器类型
export type MessageHandler = (message: WSMessage) => void;

// 文件条目类型
interface FileEntry {
  type: string;
  path: string;
}

export const useWebSocketStore = defineStore('websocket', () => {
  const visualizerStore = useVisualizerTabsStore();
  const rendererStore = useRendererTabsStore();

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

  /** 状态轮询定时器 */
  const statePollTimer = ref<number | null>(null);

  /** 消息处理器列表 */
  const messageHandlers = ref<Map<string, MessageHandler[]>>(new Map());

  /** 当前游戏状态 */
  const gameState = ref<GameFullState | null>(null);

  /** 玩家列表 */
  const players = ref<PlayerInfo[]>([]);

  /** 最后错误信息 */
  const lastError = ref<string>('');

  /** Renderer 客户端事件记录（按 player_id 索引） */
  const rendererClientEvents = ref<Map<string, DevEvent[]>>(new Map());

  /** Renderer 通讯事件记录（按 player_id 索引） */
  const rendererCommEvents = ref<Map<string, DevEvent[]>>(new Map());

  /** 游戏逻辑通讯事件记录 */
  const gameCommEvents = ref<DevEvent[]>([]);

  /** 游戏逻辑日志 */
  const gameLogs = ref<Array<{ timestamp: number; level: string; message: string }>>([]);

  /** ServerRunner 日志 */
  const serverLogs = ref<Array<{ timestamp: number; level: string; message: string }>>([]);

  /** Renderer 日志（全局） */
  const rendererLogs = ref<Array<{ timestamp: number; level: string; message: string }>>([]);

  /** DevServer 日志 */
  const devServerLogs = ref<Array<{ timestamp: number; level: string; message: string }>>([]);

  /** 调试标记 */
  const markers = ref<MarkersPayload | null>(null);

  /** Visualizer 文件列表 */
  const fileList = ref<FileEntry[]>([]);

  /** 服务器运行配置 */
  const serverConfig = ref<ServerConfig | null>(null);

  /** 是否正在重载 */
  const isReloading = ref(false);

  /** 重载开始时间戳（用于最小显示时长） */
  let _reloadStartTime = 0;

  /** Renderer 日志回调（用于更新 rendererTabs store） */
  let onRendererLogCallback: ((playerId: string, log: { timestamp: number; level: string; message: string }) => void) | null = null;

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

    return () => {
      const handlers = messageHandlers.value.get(eventType) || [];
      const index = handlers.indexOf(handler);
      if (index > -1) {
        handlers.splice(index, 1);
      }
    };
  }

  // ========== Renderer 管理 ==========

  function createRenderer(playerId: string, nickname: string): boolean {
    return send('create_renderer', { player_id: playerId, nickname });
  }

  function removeRenderer(playerId: string): boolean {
    return send('remove_renderer', { player_id: playerId });
  }

  function controlRenderer(playerId: string, action: 'connect' | 'disconnect' | 'act', data: any = {}): boolean {
    return send('control_renderer', { player_id: playerId, action, data });
  }

  function requestRendererState(playerId: string): boolean {
    return send('request_renderer', { player_id: playerId });
  }

  // ========== Visualizer 管理 ==========

  function connectVisualizer(playerId: string, nickname: string, mode: 'player' | 'viewer' = 'player'): boolean {
    return send('connect_visualizer', { player_id: playerId, nickname, mode });
  }

  function disconnectVisualizer(playerId: string): boolean {
    return send('disconnect_visualizer', { player_id: playerId });
  }

  // ========== 游戏逻辑管理 ==========

  function sendGameEvent(playerId: string, eventType: string, data: any): boolean {
    return send('game_event', { player_id: playerId, event_type: eventType, data });
  }

  function requestState(): boolean {
    return send('request_state');
  }

  function controlGame(action: 'game_event' | 'system_event', data: any): boolean {
    return send('control_game', { action, data });
  }

  function clearAllData(): void {
    gameState.value = null;
    players.value = [];
    rendererClientEvents.value = new Map();
    rendererCommEvents.value = new Map();
    gameCommEvents.value = [];
    gameLogs.value = [];
    serverLogs.value = [];
    rendererLogs.value = [];
    devServerLogs.value = [];
    markers.value = null;
    fileList.value = [];
  }

  function reload(): void {
    for (const inst of rendererStore.instances) {
      controlRenderer(inst.playerId, 'disconnect');
    }
    rendererStore.clearAll();
    for (const inst of visualizerStore.instances) {
      disconnectVisualizer(inst.playerId);
    }
    visualizerStore.clearAll();

    isReloading.value = true;
  }

  function executeReload(): void {
    send('reload');
    _reloadStartTime = Date.now();
  }

  /**
   * 拉取调试标记 (GET /api/markers)
   */
  async function fetchMarkers(): Promise<void> {
    try {
      const resp = await fetch(`${API_BASE_URL}/markers`);
      if (resp.ok) {
        markers.value = await resp.json();
      }
    } catch (e) {
      console.error('[WS] Failed to fetch markers:', e);
    }
  }

  /**
   * 拉取 Visualizer 文件列表 (GET /api/files/index)
   */
  async function fetchFileList(): Promise<void> {
    try {
      const resp = await fetch(`${FILES_URL}index`);
      if (resp.ok) {
        const data = await resp.json();
        fileList.value = data.files || [];
      }
    } catch (e) {
      console.error('[WS] Failed to fetch file list:', e);
    }
  }

  /**
   * 拉取服务器运行配置 (GET /api/config)
   */
  async function fetchServerConfig(): Promise<void> {
    try {
      const resp = await fetch(`${API_BASE_URL}/config`);
      if (resp.ok) {
        serverConfig.value = await resp.json();
      }
    } catch (e) {
      console.error('[WS] Failed to fetch server config:', e);
    }
  }

  // ============================================
  // Event Handlers
  // ============================================

  function handleOpen(): void {
    console.log('[WS] 连接成功');
    status.value = 'connected';
    reconnectAttempts.value = 0;
    startHeartbeat();
    startStatePoll();
    fetchMarkers();
    fetchFileList();
    fetchServerConfig();
  }

  function handleClose(event: CloseEvent): void {
    console.log('[WS] 连接关闭:', event.code, event.reason);
    ws.value = null;
    clearHeartbeatTimer();
    clearStatePollTimer();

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

  let eventIdCounter = 0;

  function nextEventId(): string {
    return `evt-${Date.now()}-${++eventIdCounter}`;
  }

  function handleMessage(event: MessageEvent): void {
    try {
      const message: WSMessage = JSON.parse(event.data);
      console.log('[WS] 接收:', message);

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
      case 'state_sync':
        gameState.value = message.payload;
        players.value = message.payload.players || [];
        visualizerStore.updateGameState(message.payload);
        visualizerStore.forEachVisualizerObject((_id, _playerId, obj) => {
          obj.onStateUpdate(true, message.payload.state, message.payload.version);
        });
        visualizerStore.addEventByPlayerId(null, {
          id: nextEventId(),
          type: 'state_sync',
          source: 'server',
          direction: 'S2C',
          timestamp: Date.now(),
          data: message.payload,
        });
        break;
      case 'state_response':
        gameState.value = message.payload;
        players.value = message.payload.players || [];
        visualizerStore.updateGameState(message.payload);
        break;
      case 'game_event': {
        const { event_type, data, target_player_id } = message.payload;
        visualizerStore.forEachVisualizerObject((_id, playerId, obj) => {
          if (target_player_id === null || playerId === target_player_id) {
            obj.onGameEvent(event_type, data);
          }
        });
        const event: DevEvent = {
          id: nextEventId(),
          type: event_type,
          source: 'server',
          direction: 'S2C',
          timestamp: Date.now(),
          data,
        };
        visualizerStore.addEventByPlayerId(target_player_id, event);
        break;
      }
      case 'renderer_client': {
        const { player_id, event_type, data } = message.payload;
        const event: DevEvent = {
          id: nextEventId(),
          type: event_type,
          source: player_id,
          direction: 'C2S',
          timestamp: Date.now(),
          data,
        };
        const existing = rendererClientEvents.value.get(player_id) || [];
        existing.push(event);
        rendererClientEvents.value.set(player_id, existing);
        break;
      }
      case 'renderer_comm': {
        const { player_id, direction, event_type, data } = message.payload;
        const event: DevEvent = {
          id: nextEventId(),
          type: event_type,
          source: player_id,
          direction,
          timestamp: Date.now(),
          data,
        };
        const existing = rendererCommEvents.value.get(player_id) || [];
        existing.push(event);
        rendererCommEvents.value.set(player_id, existing);
        break;
      }
      case 'game_comm': {
        const { direction, event_type, data, source } = message.payload;
        const event: DevEvent = {
          id: nextEventId(),
          type: event_type,
          source,
          direction,
          timestamp: Date.now(),
          data,
        };
        gameCommEvents.value.push(event);
        if (gameCommEvents.value.length > 500) {
          gameCommEvents.value.shift();
        }
        break;
      }
      case 'visualizer_comm': {
        const { player_id, event_type, data } = message.payload;
        const event: DevEvent = {
          id: nextEventId(),
          type: event_type,
          source: 'self',
          direction: 'C2S',
          timestamp: Date.now(),
          data,
        };
        visualizerStore.addEventByPlayerId(player_id, event);
        break;
      }
      case 'reloaded':
        clearAllData();
        {
          const elapsed = Date.now() - _reloadStartTime;
          const remaining = Math.max(0, 1000 - elapsed);
          setTimeout(() => {
            isReloading.value = false;
            fetchMarkers();
            fetchFileList();
            fetchServerConfig();
          }, remaining);
        }
        break;
      case 'game_log': {
        const { source_type, level, message: logMessage, timestamp } = message.payload;
        const logEntry = {
          timestamp: timestamp * 1000,
          level,
          message: logMessage,
        };
        if (source_type === 'runner') {
          serverLogs.value.push(logEntry);
          if (serverLogs.value.length > 500) serverLogs.value.shift();
        } else {
          gameLogs.value.push(logEntry);
          if (gameLogs.value.length > 500) gameLogs.value.shift();
        }
        break;
      }
      case 'renderer_log': {
        const { source_type, level, message: logMessage, timestamp, renderer_id } = message.payload;
        const logEntry = {
          timestamp: timestamp * 1000,
          level,
          message: logMessage,
        };
        // 只有非 renderer 类型的日志才添加到全局 rendererLogs
        // renderer 类型的日志只发送到对应 RendererInstance
        if (source_type !== 'renderer') {
          rendererLogs.value.push(logEntry);
          if (rendererLogs.value.length > 500) rendererLogs.value.shift();
        }
        // 通过回调更新对应 RendererInstance（如果提供了 renderer_id）
        if (renderer_id && onRendererLogCallback) {
          onRendererLogCallback(renderer_id, logEntry);
        }
        break;
      }
      case 'renderer_response': {
        const { player_id, filtered_state } = message.payload;
        rendererStore.updateFilteredState(player_id, filtered_state);
        break;
      }
      case 'pong':
        break;
      case 'error': {
        const { code, message: errorMessage } = message.payload;
        const logEntry = {
          timestamp: Date.now(),
          level: 'error',
          message: `[${code}] ${errorMessage}`,
        };
        devServerLogs.value.push(logEntry);
        if (devServerLogs.value.length > 500) {
          devServerLogs.value.shift();
        }
        break;
      }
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
        send('ping', { timestamp: Date.now() / 1000 });
      }
    }, HEARTBEAT_INTERVAL);
  }

  function clearHeartbeatTimer(): void {
    if (heartbeatTimer.value) {
      clearInterval(heartbeatTimer.value);
      heartbeatTimer.value = null;
    }
  }

  function startStatePoll(): void {
    clearStatePollTimer();
    // 连接成功后立即请求一次状态
    requestState();
    statePollTimer.value = window.setInterval(() => {
      if (isConnected.value) {
        requestState();
      }
    }, STATE_POLL_INTERVAL);
  }

  function clearStatePollTimer(): void {
    if (statePollTimer.value) {
      clearInterval(statePollTimer.value);
      statePollTimer.value = null;
    }
  }

  return {
    // State
    status,
    ws,
    gameState,
    players,
    lastError,
    reconnectAttempts,
    rendererClientEvents,
    rendererCommEvents,
    gameCommEvents,
    gameLogs,
    serverLogs,
    rendererLogs,
    devServerLogs,
    markers,
    fileList,
    serverConfig,
    isReloading,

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

    // Renderer 管理
    createRenderer,
    removeRenderer,
    controlRenderer,
    requestRendererState,

    // Visualizer 管理
    connectVisualizer,
    disconnectVisualizer,

    // 游戏逻辑管理
    sendGameEvent,
    requestState,
    controlGame,

    // DevServer 管理
    reload,
    executeReload,
    fetchMarkers,
    fetchFileList,
    fetchServerConfig,
    clearAllData,

    // 回调设置
    setOnRendererLogCallback: (callback: typeof onRendererLogCallback) => {
      onRendererLogCallback = callback;
    },
  };
});
