# 状态管理系统

> 基于 Pinia 的全局状态管理

---

## 系统概述

状态管理系统基于 Pinia 实现，采用 Vue 3 Composition API 风格。它将应用状态划分为多个 Store，每个 Store 负责特定领域的状态管理。

### Store 划分

| Store | 职责 | 文件 |
|-------|------|------|
| **Auth Store** | 用户认证状态 | `stores/auth.ts` |
| **Lobby Store** | 游戏大厅状态 | `stores/lobby.ts` |
| **WebSocket Store** | WebSocket 连接状态 | `stores/websocket.ts` |
| **GameState Store** | 游戏状态管理 | `stores/gameState.ts` |

---

## Store 设计

### 通用结构

每个 Store 遵循以下结构：

```typescript
export const useXxxStore = defineStore('xxx', () => {
  // ========== State ==========
  const state = ref(...)
  
  // ========== Getters ==========
  const computedValue = computed(() => ...)
  
  // ========== Actions ==========
  async function action() { ... }
  
  // ========== Return ==========
  return {
    // State
    state,
    // Getters
    computedValue,
    // Actions
    action,
  }
})
```

---

## Auth Store

### 职责

管理用户认证相关的所有状态，包括登录状态、用户信息、API Key 管理。

### State

| 状态 | 类型 | 说明 |
|------|------|------|
| `token` | `string \| null` | JWT Token，从 localStorage 读取 |
| `user` | `User \| null` | 用户信息 |
| `apiKeys` | `ApiKey[]` | API Key 列表 |
| `loading` | `boolean` | 加载状态 |
| `error` | `string \| null` | 错误信息 |

### Getters

| Getter | 类型 | 说明 |
|--------|------|------|
| `isLoggedIn` | `boolean` | 是否已登录（有 Token） |
| `isAdmin` | `boolean` | 是否管理员 |
| `isTrusted` | `boolean` | 是否受信任用户（trusted 或 admin） |

### Actions

| Action | 参数 | 返回值 | 说明 |
|--------|------|--------|------|
| `login` | `username, password` | `boolean` | 用户登录 |
| `register` | `username, email, password` | `boolean` | 用户注册 |
| `fetchProfile` | - | `boolean` | 获取用户信息 |
| `updateProfile` | `{username?, email?}` | `boolean` | 更新用户信息 |
| `changePassword` | `currentPassword, newPassword` | `boolean` | 修改密码 |
| `fetchApiKeys` | - | `boolean` | 获取 API Key 列表 |
| `createApiKey` | `name` | `string \| null` | 创建 API Key |
| `deleteApiKey` | `apiKeyId` | `boolean` | 删除 API Key |
| `logout` | - | `void` | 用户登出 |
| `clearError` | - | `void` | 清除错误信息 |

### 使用示例

```typescript
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()

// 登录
const success = await authStore.login('username', 'password')

// 检查登录状态
if (authStore.isLoggedIn) {
  console.log('当前用户:', authStore.user?.username)
}

// 登出
authStore.logout()
```

---

## Lobby Store

### 职责

管理游戏大厅的状态，包括游戏列表、筛选条件、分页加载。

### State

| 状态 | 类型 | 说明 |
|------|------|------|
| `games` | `Game[]` | 游戏列表 |
| `skip` | `number` | 分页偏移量 |
| `limit` | `number` | 每页数量（默认20） |
| `loading` | `boolean` | 加载状态 |
| `error` | `string \| null` | 错误信息 |
| `selectedStatus` | `GameStatus \| ''` | 状态筛选条件 |
| `selectedGameType` | `string` | 游戏类型筛选条件 |
| `hasMore` | `boolean` | 是否还有更多数据 |

### Getters

| Getter | 类型 | 说明 |
|--------|------|------|
| `filteredGames` | `Game[]` | 根据筛选条件过滤后的游戏列表 |

### Actions

| Action | 参数 | 说明 |
|--------|------|------|
| `fetchGames` | `append = false` | 获取游戏列表，`append` 为 true 时追加数据 |
| `refreshGames` | - | 刷新游戏列表（重置分页） |
| `loadMore` | - | 加载更多游戏 |
| `setStatusFilter` | `status` | 设置状态筛选条件 |
| `setGameTypeFilter` | `gameType` | 设置游戏类型筛选条件 |
| `clearFilters` | - | 清除所有筛选条件 |

### 使用示例

```typescript
import { useLobbyStore } from '@/stores/lobby'

const lobbyStore = useLobbyStore()

// 初始加载
await lobbyStore.fetchGames()

// 加载更多
await lobbyStore.loadMore()

// 筛选等待中的游戏
lobbyStore.setStatusFilter('waiting')

// 获取过滤后的列表
const games = lobbyStore.filteredGames
```

---

## WebSocket Store

### 职责

管理 WebSocket 连接的生命周期，包括连接建立、消息收发、心跳维护和断线重连。

### State

| 状态 | 类型 | 说明 |
|------|------|------|
| `ws` | `WebSocket \| null` | WebSocket 实例 |
| `status` | `ConnectionStatus` | 连接状态 |
| `lastError` | `string \| null` | 最后错误信息 |
| `reconnectAttempts` | `number` | 重连尝试次数 |
| `maxReconnectAttempts` | `number` | 最大重连次数（默认5） |
| `lastPongTime` | `number` | 最后收到 pong 的时间 |
| `currentGameId` | `string` | 当前连接的游戏ID |
| `currentConnectionType` | `ConnectionType` | 连接类型（player/viewer） |

### ConnectionStatus 类型

```typescript
type ConnectionStatus = 
  | 'disconnected'   // 已断开
  | 'connecting'     // 连接中
  | 'connected'      // 已连接
  | 'reconnecting'   // 重连中
  | 'error'          // 错误
```

### Getters

| Getter | 类型 | 说明 |
|--------|------|------|
| `isConnected` | `boolean` | 是否已连接 |
| `isConnecting` | `boolean` | 是否连接中 |
| `canReconnect` | `boolean` | 是否还可以重连 |

### Actions

| Action | 参数 | 返回值 | 说明 |
|--------|------|--------|------|
| `connect` | `gameId, type` | `Promise<void>` | 建立 WebSocket 连接 |
| `disconnect` | - | `void` | 断开连接 |
| `send` | `message` | `boolean` | 发送消息 |
| `sendGameEvent` | `eventType, data` | `void` | 发送游戏事件 |
| `requestState` | - | `void` | 请求全量状态 |
| `addMessageListener` | `callback` | `() => void` | 添加消息监听器，返回取消订阅函数 |

### 使用示例

```typescript
import { useWebSocketStore } from '@/stores/websocket'

const wsStore = useWebSocketStore()

// 连接游戏房间
await wsStore.connect(gameId, 'player')

// 发送游戏事件
wsStore.sendGameEvent('move', { x: 1, y: 2 })

// 监听消息
const unsubscribe = wsStore.addMessageListener((message) => {
  console.log('收到消息:', message)
})

// 断开连接
wsStore.disconnect()

// 取消监听
unsubscribe()
```

---

## GameState Store

### 职责

管理游戏状态，包括状态同步（全量/增量）、事件处理和状态验证。

### State

| 状态 | 类型 | 说明 |
|------|------|------|
| `gameState` | `Record<string, any> \| null` | 当前游戏状态 |
| `stateVersion` | `number` | 状态版本号 |
| `stateHash` | `string` | 状态哈希（用于验证） |
| `syncCount` | `number` | 同步次数 |
| `isStateValid` | `boolean` | 状态是否有效 |
| `playerId` | `string` | 当前玩家ID |
| `gameType` | `string` | 游戏类型 |
| `eventHistory` | `Array<{type, data, timestamp}>` | 事件历史 |
| `systemEvents` | `SystemEventMessage['payload'][]` | 系统事件列表 |

### Getters

| Getter | 类型 | 说明 |
|--------|------|------|
| `currentState` | `Record<string, any> \| null` | 当前状态 |
| `hasState` | `boolean` | 是否有状态 |

### Actions

| Action | 参数 | 说明 |
|--------|------|------|
| `applyFullState` | `payload` | 应用全量状态 |
| `applyDeltaState` | `payload` | 应用增量状态（JSON Patch） |
| `handleGameEvent` | `payload` | 处理游戏事件 |
| `handleSystemEvent` | `payload` | 处理系统事件（玩家加入/离开等） |
| `handleValidationRequest` | `payload` | 处理状态校验请求 |
| `reset` | - | 重置所有状态 |

### 支持的消息类型

| 消息类型 | 处理函数 | 说明 |
|---------|---------|------|
| `state_full` | `applyFullState` | 全量状态更新 |
| `state_delta` | `applyDeltaState` | 增量状态更新（JSON Patch） |
| `game_event` | `handleGameEvent` | 游戏事件 |
| `system_event` | `handleSystemEvent` | 系统事件 |
| `validation_request` | `handleValidationRequest` | 状态验证请求 |
| `error` | - | 错误消息 |

### 状态同步机制

```
┌─────────────────────────────────────────────────────────┐
│                    状态同步流程                          │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  服务器 ──► WebSocket Store ──► GameState Store          │
│                                                          │
│  1. state_full: 全量状态更新                              │
│     - 替换整个 gameState                                 │
│     - 更新 stateVersion                                  │
│                                                          │
│  2. state_delta: 增量状态更新 (JSON Patch)                │
│     - 使用 fast-json-patch 应用补丁                      │
│     - 版本检查，不匹配时请求全量状态                       │
│                                                          │
│  3. validation_request: 状态验证                          │
│     - 计算本地状态 SHA256 哈希                           │
│     - 与服务器哈希对比                                   │
│     - 不匹配时请求全量状态                               │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

### JSON Patch 实现

使用 `fast-json-patch` 库处理增量状态更新：

```typescript
import * as jsonpatch from 'fast-json-patch'

// 应用 JSON Patch
const result = jsonpatch.applyPatch(gameState.value, payload.patch, true, false)
gameState.value = result.newDocument
```

### 状态哈希计算

仅在状态验证时计算 SHA256 哈希：

```typescript
async function calculateStateHash(state: Record<string, any> | null): Promise<string> {
  if (!state) return ''
  
  const stateJson = JSON.stringify(state, Object.keys(state).sort())
  const encoder = new TextEncoder()
  const data = encoder.encode(stateJson)
  const hashBuffer = await crypto.subtle.digest('SHA-256', data)
  const hashArray = Array.from(new Uint8Array(hashBuffer))
  return hashArray.map(b => b.toString(16).padStart(2, '0')).join('')
}
```

### 使用示例

```typescript
import { useGameStateStore } from '@/stores/gameState'

const gameStateStore = useGameStateStore()

// 初始化（通常在 GameRoom.vue 中）
const unsubscribe = gameStateStore.initialize(gameId)

// 获取当前状态
const state = gameStateStore.currentState

// 组件卸载时清理
unsubscribe()
gameStateStore.reset()
```

---

## useGameClientCore

### 职责

整合 WebSocket Store 和 GameState Store，提供统一的游戏客户端接口，并负责 Visualizer 事件转发。

### 主要功能

```typescript
export function useGameClientCore() {
  // 连接到游戏服务器
  async function connect(gameId: string, mode: 'player' | 'viewer'): Promise<void>
  
  // 断开连接
  function disconnect(): void
  
  // 加载 Visualizer
  async function loadVisualizer(visualizer: VisualizerInstance, container: HTMLElement): Promise<void>
  
  // 发送游戏事件
  async function sendGameEvent(eventType: string, data: any): Promise<void>
  
  // 设置游戏类型
  function setGameType(gameType: string): void
}
```

### 事件转发

```
┌─────────────────────────────────────────────────────────┐
│                    事件转发机制                          │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  WebSocket Message                                       │
│       │                                                  │
│       ▼                                                  │
│  useGameClientCore.handleServerMessage()                 │
│       │                                                  │
│       ├── state_full ──► gameStateStore                  │
│       │                      │                           │
│       │                      ▼                           │
│       │                 visualizer.onStateUpdate()       │
│       │                                                  │
│       ├── state_delta ──► gameStateStore                 │
│       │                      │                           │
│       │                      ▼                           │
│       │                 visualizer.onStateUpdate()       │
│       │                                                  │
│       └── game_event ──► gameStateStore                  │
│                              │                           │
│                              ▼                           │
│                           visualizer.onGameEvent()       │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

### 使用示例

```typescript
import { useGameClientCore } from '@/composables/useGameClientCore'

const gameClient = useGameClientCore()

// 连接到游戏
await gameClient.connect('game-123', 'player')

// 加载 Visualizer
await gameClient.loadVisualizer(visualizer, containerElement)

// 发送游戏事件
await gameClient.sendGameEvent('make_move', { position: 5 })

// 断开连接
gameClient.disconnect()
```

---

## Store 间通信

### 依赖关系

```
┌─────────────────────────────────────────────────────────┐
│                    Store 依赖关系                        │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  ┌─────────────┐                                         │
│  │  Auth Store │                                         │
│  │  (基础层)    │                                         │
│  └──────┬──────┘                                         │
│         │ 提供 token/user                                 │
│         ▼                                                 │
│  ┌─────────────┐    ┌─────────────┐                     │
│  │ WebSocket   │◄───│   Lobby     │                     │
│  │   Store     │    │   Store     │                     │
│  └──────┬──────┘    └─────────────┘                     │
│         │                                                │
│         │ 消息传递                                        │
│         ▼                                                │
│  ┌─────────────┐                                         │
│  │ GameState   │                                         │
│  │   Store     │                                         │
│  └─────────────┘                                         │
│         ▲                                                │
│         │ 整合                                           │
│  ┌─────────────┐                                         │
│  │ useGameClientCore                                      │
│  │  (Composable)                                        │
│  └─────────────┘                                         │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

### 通信方式

1. **Auth Store → WebSocket Store**
   - WebSocket Store 从 Auth Store 获取 token 用于连接认证

2. **WebSocket Store → GameState Store**
   - GameState Store 订阅 WebSocket 消息
   - 通过 `addMessageListener` 实现消息传递

3. **useGameClientCore 整合**
   - 整合 WebSocket Store 和 GameState Store
   - 负责 Visualizer 事件转发

4. **独立 Store**
   - Lobby Store 相对独立，只通过 API 与后端通信

---

## 最佳实践

### 1. 在组件中使用

```vue
<script setup lang="ts">
import { useAuthStore } from '@/stores/auth'
import { storeToRefs } from 'pinia'

const authStore = useAuthStore()

// 使用 storeToRefs 保持响应性
const { user, isLoggedIn } = storeToRefs(authStore)

// 直接调用 action
const handleLogin = async () => {
  await authStore.login(username.value, password.value)
}
</script>
```

### 2. 避免在 Store 中引用其他 Store

```typescript
// ❌ 避免：在 Store 定义中直接引用其他 Store
const useBadStore = defineStore('bad', () => {
  const otherStore = useOtherStore() // 不要这样做
})

// ✅ 推荐：在 action 中动态获取
const useGoodStore = defineStore('good', () => {
  async function action() {
    const otherStore = useOtherStore() // 在需要时获取
    // ...
  }
})
```

### 3. 状态持久化

```typescript
// Auth Store 自动从 localStorage 读取 token
const token = ref<string | null>(localStorage.getItem('token'))

// 登录时保存
function loginSuccess(newToken: string) {
  token.value = newToken
  localStorage.setItem('token', newToken)
}

// 登出时清除
function logout() {
  token.value = null
  localStorage.removeItem('token')
}
```

---

## 相关文档

| 文档 | 说明 |
|------|------|
| [../README.md](../README.md) | 前端模块概览 |
| [../important-systems.md](../important-systems.md) | 重要系统说明 |
| [visualization.md](./visualization.md) | 可视化系统 |
| [websocket.md](./websocket.md) | WebSocket 通信 |

---

*文档版本: 2026-04-07*
