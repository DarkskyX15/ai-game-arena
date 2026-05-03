# WebSocket 系统

> 实时游戏通信与状态同步

---

## 系统概述

WebSocket 系统负责与后端建立实时通信连接，支持游戏状态同步、事件收发和断线重连。它是实现实时游戏体验的核心组件。

### 核心功能

1. **连接管理**: 建立、维护和断开 WebSocket 连接
2. **消息处理**: 接收和发送 WebSocket 消息
3. **状态同步**: 处理全量状态和增量状态（JSON Patch）
4. **心跳机制**: 保持连接活跃，检测断线
5. **重连机制**: 自动重连，限制重连次数

---

## 连接管理

### 连接生命周期

```
┌─────────┐    connect()     ┌───────────┐
│  初始   │ ────────────────► │ 连接中    │
│         │                   │ connecting│
└─────────┘                   └─────┬─────┘
                                    │ onopen
                                    ▼
                              ┌───────────┐
         ┌─────────────────── │  已连接   │
         │                    │ connected │
         │ disconnect()       └─────┬─────┘
         ▼                          │
   ┌───────────┐              ┌─────┴─────┐
   │ 已断开    │              │  重连中   │
   │disconnected│             │reconnecting│
   └───────────┘              └─────┬─────┘
         ▲                          │
         │ onclose                  │ attemptReconnect()
         └──────────────────────────┘
```

### 建立连接

```typescript
function connect(gameId: string, type: ConnectionType = 'viewer'): Promise<void>
```

**参数**:
- `gameId`: 游戏房间 ID
- `type`: 连接类型，`'player'` 或 `'viewer'`

**WebSocket URL 格式**:
```
ws://host/ws/{type}/{gameId}?token={jwt_token}
```

**连接流程**:
1. 检查是否已有连接
2. 验证 Token 存在
3. 构建 WebSocket URL
4. 创建 WebSocket 实例
5. 设置事件处理器（onopen, onmessage, onclose, onerror）

### 断开连接

```typescript
function disconnect(): void
```

**流程**:
1. 停止心跳定时器
2. 发送关闭帧（code 1000）
3. 清理 WebSocket 实例
4. 重置状态

---

## 消息处理

### 消息类型

#### 客户端消息（发送）

| 类型 | 说明 | 格式 |
|------|------|------|
| `ping` | 心跳请求 | `{ type: 'ping', payload: { timestamp } }` |
| `game_event` | 游戏事件 | `{ type: 'game_event', payload: { game_id, event_type, data } }` |
| `state_request` | 请求全量状态 | `{ type: 'state_request', payload: {} }` |

#### 服务器消息（接收）

| 类型 | 说明 | 处理者 |
|------|------|--------|
| `pong` | 心跳响应 | WebSocket Store |
| `state_full` | 全量状态 | GameState Store |
| `state_delta` | 增量状态（JSON Patch） | GameState Store |
| `game_event` | 游戏事件 | GameState Store |
| `system_event` | 系统事件 | GameState Store |
| `error` | 错误消息 | GameState Store |
| `validation_request` | 状态验证请求 | GameState Store |

### 消息监听

使用发布-订阅模式处理消息：

```typescript
// 添加监听器
const unsubscribe = wsStore.addMessageListener((message: ServerMessage) => {
  console.log('收到消息:', message)
})

// 取消监听
unsubscribe()
```

---

## 心跳机制

### 心跳流程

```
客户端                    服务器
   │                        │
   │────── ping ───────────►│
   │                        │
   │◄───── pong ────────────│
   │                        │
   │    (30秒后)            │
   │                        │
   │────── ping ───────────►│
   │                        │
   │◄───── pong ────────────│
```

### 心跳配置

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `heartbeatInterval` | 30000ms | 心跳发送间隔 |
| `heartbeatTimeout` | 10000ms | pong 超时时间 |

### 超时处理

如果在 `heartbeatTimeout` 时间内未收到 pong 响应：
1. 认为连接已断开
2. 关闭当前 WebSocket
3. 触发重连机制

---

## 重连机制

### 重连策略

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `maxReconnectAttempts` | 5 | 最大重连次数 |
| `reconnectDelay` | 3000ms | 重连间隔 |

### 重连流程

```
连接断开
    │
    ▼
检查重连次数 < 最大次数?
    │
    ├── 是 ──► 设置状态为 reconnecting
    │          延迟 3 秒
    │          尝试重新连接
    │          重连次数 + 1
    │
    └── 否 ──► 设置状态为 error
               停止重连
```

### 触发重连的情况

- 连接异常关闭（非主动 disconnect）
- 心跳超时
- 网络错误

---

## 状态同步

### 全量状态

当首次连接或状态不一致时，服务器发送全量状态：

```typescript
{
  type: 'state_full',
  payload: {
    state: { /* 完整游戏状态 */ },
    version: 1
  }
}
```

### 增量状态

状态变化时，服务器发送 JSON Patch 格式的增量更新：

```typescript
{
  type: 'state_delta',
  payload: {
    patch: [
      { op: 'replace', path: '/current_turn', value: 1 },
      { op: 'add', path: '/moves/-', value: { x: 3, y: 4 } }
    ],
    version: 2
  }
}
```

### 状态请求

客户端可以主动请求全量状态：

```typescript
wsStore.requestState()
```

---

## 使用示例

### 在 GameRoom.vue 中使用

```vue
<script setup lang="ts">
import { useWebSocketStore } from '@/stores/websocket'
import { useGameStateStore } from '@/stores/gameState'
import { useRoute } from 'vue-router'
import { onMounted, onUnmounted } from 'vue'

const route = useRoute()
const wsStore = useWebSocketStore()
const gameStateStore = useGameStateStore()

const gameId = route.params.id as string
const isPlayMode = route.meta.mode === 'play'

// 连接类型
const connectionType = isPlayMode ? 'player' : 'viewer'

onMounted(async () => {
  // 建立 WebSocket 连接
  await wsStore.connect(gameId, connectionType)
  
  // 初始化游戏状态监听
  const unsubscribe = gameStateStore.initialize(gameId)
  
  // 组件卸载时清理
  onUnmounted(() => {
    unsubscribe()
    gameStateStore.clearState()
    wsStore.disconnect()
  })
})

// 发送游戏事件
const handleMove = (position: number) => {
  wsStore.sendGameEvent('move', { position })
}
</script>
```

### 发送游戏事件

```typescript
// 发送简单的游戏事件
wsStore.sendGameEvent('move', { x: 1, y: 2 })

// 发送带时间戳的事件
wsStore.sendGameEvent('action', {
  action: 'attack',
  target: 'enemy_1',
  timestamp: Date.now()
})
```

---

## 连接状态

### ConnectionStatus 类型

```typescript
type ConnectionStatus = 
  | 'disconnected'   // 已断开
  | 'connecting'     // 连接中
  | 'connected'      // 已连接
  | 'reconnecting'   // 重连中
  | 'error'          // 错误
```

### 状态使用

```typescript
const wsStore = useWebSocketStore()

// 检查连接状态
if (wsStore.isConnected) {
  console.log('已连接')
}

// 监听状态变化
watch(() => wsStore.status, (newStatus) => {
  switch (newStatus) {
    case 'connected':
      console.log('连接成功')
      break
    case 'error':
      console.error('连接错误:', wsStore.lastError)
      break
  }
})
```

---

## 错误处理

### 常见错误

| 错误 | 原因 | 处理 |
|------|------|------|
| `No authentication token` | 未登录 | 跳转登录页 |
| `Connection error` | 网络错误 | 自动重连 |
| `Max reconnection attempts reached` | 重连次数用尽 | 显示错误提示 |

### 错误处理示例

```typescript
try {
  await wsStore.connect(gameId, 'player')
} catch (error) {
  console.error('连接失败:', error)
  // 显示错误提示给用户
}
```

---

## 相关文档

| 文档 | 说明 |
|------|------|
| [../README.md](../README.md) | 前端模块概览 |
| [../important-systems.md](../important-systems.md) | 重要系统说明 |
| [state-management.md](./state-management.md) | 状态管理（GameState Store） |

---

*文档版本: 2026-04-06*
