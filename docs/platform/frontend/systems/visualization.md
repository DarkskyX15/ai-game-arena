# 可视化系统

> 游戏可视化加载与渲染

---

## 系统概述

可视化系统负责动态加载和渲染游戏可视化组件。它支持版本检查、本地缓存、按需下载和动态执行，为不同游戏提供定制化的可视化界面。

### 核心功能

1. **版本检查**: 获取服务器可视化组件版本
2. **缓存管理**: 使用 IndexedDB 本地缓存可视化文件
3. **文件下载**: 按需下载可视化文件
4. **组件加载**: 动态加载并执行可视化代码
5. **状态渲染**: 将游戏状态传递给可视化组件渲染
6. **事件转发**: 服务器消息转发给 Visualizer
7. **错误处理**: 加载失败时的重试和降级

---

## 系统架构

```
┌─────────────────────────────────────────────────────────┐
│                    可视化系统架构                        │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  ┌─────────────────────────────────────────────────┐    │
│  │              VisualizerLoader                    │    │
│  │                 (Vue 组件)                       │    │
│  │                                                  │    │
│  │  ┌─────────────┐      ┌─────────────────────┐   │    │
│  │  │  加载状态   │      │    渲染容器         │   │    │
│  │  │  进度显示   │─────►│   (containerRef)    │   │    │
│  │  │  错误处理   │      │                     │   │    │
│  │  └─────────────┘      └─────────────────────┘   │    │
│  └────────────────────────┬────────────────────────┘    │
│                           │                             │
│           ┌───────────────┼───────────────┐             │
│           ▼               ▼               ▼             │
│  ┌─────────────┐   ┌─────────────┐   ┌─────────────┐   │
│  │useVisualizer│   │ visualizer  │   │   Backend   │   │
│  │   Loader    │   │    Cache    │   │    API      │   │
│  │             │   │             │   │             │   │
│  │ 加载逻辑     │   │ 本地缓存     │   │ 版本/文件   │   │
│  └─────────────┘   └─────────────┘   └─────────────┘   │
│           │                                            │
│           ▼                                            │
│  ┌─────────────────────────────────────────────────┐   │
│  │           useGameClientCore                      │   │
│  │              (Composable)                        │   │
│  │                                                  │   │
│  │  ┌───────────┐  ┌───────────┐  ┌─────────────┐  │   │
│  │  │ WebSocket │  │GameState  │  │ Visualizer  │  │   │
│  │  │   Store   │  │   Store   │  │  Forwarding │  │   │
│  │  └───────────┘  └───────────┘  └─────────────┘  │   │
│  └─────────────────────────────────────────────────┘   │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

### 游戏房间组件架构

```
┌─────────────────────────────────────────────────────────┐
│                    GameRoom.vue                          │
│                   (全屏游戏房间)                          │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  ┌─────────────────────────────────────────────────┐    │
│  │           SecurityConfirmOverlay                 │    │
│  │            (安全确认覆盖层)                       │    │
│  │                                                  │    │
│  │   确认从服务器加载 Visualizer                    │    │
│  │   显示来源 host                                  │    │
│  └─────────────────────────────────────────────────┘    │
│                           │                             │
│                           ▼ (确认后)                     │
│  ┌─────────────────────────────────────────────────┐    │
│  │              VisualizerLoader                    │    │
│  │            (游戏可视化渲染)                       │    │
│  │                                                  │    │
│  │   占满整个视口                                   │    │
│  │   渲染游戏状态和交互                             │    │
│  └─────────────────────────────────────────────────┘    │
│                           │                             │
│           ┌───────────────┴───────────────┐             │
│           │                               │             │
│           ▼                               ▼             │
│  ┌───────────────┐              ┌───────────────┐       │
│  │ OpenPanelButton│             │   SidePanel   │       │
│  │  (展开按钮)    │────────────►│  (侧边面板)   │       │
│  │               │   点击展开   │               │       │
│  └───────────────┘              │  ├─ PanelHeader      │
│                                 │  ├─ GameInfoSection  │
│                                 │  ├─ ActionButtons    │
│                                 │  ├─ PlayerList       │
│                                 │  └─ RefreshButton    │
│                                 └───────────────┘       │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

---

## 核心接口

### VisualizerInstance 接口

与 Python RendererBase 保持一致：

```typescript
export interface VisualizerInstance {
  /**
   * 初始化 Visualizer
   * 对应 Python: initialize()
   */
  initialize(container: HTMLElement, context: VisualizerContext): void

  /**
   * 清理 Visualizer
   * 对应 Python: cleanup()
   */
  cleanup(): void

  /**
   * 状态更新回调
   * 对应 Python: on_state_update()
   */
  onStateUpdate(isFull: boolean, state: any, version: number): void

  /**
   * 游戏事件回调
   * 对应 Python: on_game_event()
   */
  onGameEvent(eventType: string, data: any): void
}
```

### VisualizerContext 接口

```typescript
export interface VisualizerContext {
  /**
   * 游戏 ID
   */
  gameId: string

  /**
   * 游戏类型
   */
  gameType: string

  /**
   * 玩家 ID
   */
  playerId: string | null

  /**
   * 模式：玩家或观战者
   */
  mode: 'player' | 'viewer'

  /**
   * 获取当前游戏状态
   */
  getState: () => { state: any; version: number }

  /**
   * 发送游戏事件到服务器
   */
  sendGameEvent: (eventType: string, data: any) => Promise<void>

  /**
   * 异步获取资源文件的 Blob URL
   */
  getBlob: (filename: string) => Promise<string | null>
}
```

---

## 加载机制

### 加载流程

```
开始加载
    │
    ▼
获取服务器版本 ──► 版本对比 ──► 缓存有效?
    │                           │
    │                           ├── 是 ──► 使用缓存
    │                           │
    │                           └── 否 ──► 下载文件
    │                                         │
    │                                         ▼
    │                                    保存到缓存
    │                                         │
    └─────────────────────────────────────────┘
                                              │
                                              ▼
                                        执行可视化代码
                                              │
                                              ▼
                                        初始化 Visualizer
                                              │
                                              ▼
                                        渲染游戏状态
```

### 加载状态

| 状态 | 说明 |
|------|------|
| `idle` | 初始状态 |
| `checking` | 检查缓存和版本 |
| `downloading` | 下载文件 |
| `loading` | 加载执行代码 |
| `ready` | 就绪，可以渲染 |
| `error` | 加载失败 |

---

## 事件转发机制

### 服务器消息处理流程

```
WebSocket 消息
    │
    ▼
useGameClientCore
    │
    ├── state_full ──► gameStateStore.applyFullState()
    │                      │
    │                      ▼
    │                 visualizer.onStateUpdate(true, state, version)
    │
    ├── state_delta ──► gameStateStore.applyDeltaState()
    │                      │
    │                      ▼
    │                 visualizer.onStateUpdate(false, state, version)
    │
    ├── game_event ──► gameStateStore.handleGameEvent()
    │                      │
    │                      ▼
    │                 visualizer.onGameEvent(eventType, data)
    │
    └── system_event ──► gameStateStore.handleSystemEvent()
```

### 事件发送流程

```
Visualizer 用户交互
    │
    ▼
context.sendGameEvent(eventType, data)
    │
    ▼
useGameClientCore.sendGameEvent()
    │
    ▼
wsStore.sendGameEvent()
    │
    ▼
WebSocket ──► 服务器
```

---

## useGameClientCore

### 职责

整合 WebSocket 连接、状态管理和 Visualizer 通信的核心 composable。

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

### 使用示例

```typescript
import { useGameClientCore } from '@/composables/useGameClientCore'

const gameClient = useGameClientCore()

// 连接到游戏
await gameClient.connect('game-123', 'player')

// 加载 Visualizer
const visualizer = await loadVisualizer('guess_number', container, context)
await gameClient.loadVisualizer(visualizer, containerElement)

// 发送游戏事件
await gameClient.sendGameEvent('make_move', { position: 5 })

// 断开连接
gameClient.disconnect()
```

---

## 缓存策略

### 缓存结构

使用 IndexedDB 存储可视化文件：

```typescript
interface CacheEntry {
  gameType: string      // 游戏类型
  version: number       // 版本号
  manifest: object      // 文件清单
  files: Map<string, string>  // 文件内容
  cachedAt: number      // 缓存时间
}
```

### 缓存检查

```typescript
// 检查缓存是否有效
async function hasValidCache(gameType: string, serverVersion: number): Promise<boolean>
```

**有效条件**:
1. 缓存存在
2. 版本号与服务器一致

### 缓存管理

| 操作 | 方法 | 说明 |
|------|------|------|
| 获取缓存 | `cache.get(gameType)` | 从 IndexedDB 读取 |
| 保存缓存 | `cache.set(gameType, version, manifest, files)` | 保存到 IndexedDB |
| 清除缓存 | `cache.clear()` | 清除所有缓存 |

---

## 文件下载

### 下载流程

1. 获取文件清单（manifest）
2. 并行下载所有文件
3. 更新下载进度
4. 保存到缓存

### 文件结构

```typescript
interface VisualizerManifest {
  game_type: string     // 游戏类型标识符
  version: string       // 版本号（字符串类型）
  generated_at: string  // 生成时间（ISO 8601格式）
  files: VisualizerFile[]  // 文件列表
}

interface VisualizerFile {
  type: string          // 文件类型（如 'visualizer', 'renderer', 'asset'）
  hash_name: string     // 哈希文件名（用于URL访问）
  real_path: string     // 文件相对路径（支持多级目录）
  hash: string          // 文件哈希值（sha256:xxxxx）
  size: number          // 文件大小（字节）
}
```

### 下载进度

```
检查缓存:  0-10%
下载文件:  10-50%
执行代码:  50-90%
准备就绪:  90-100%
```

---

## 组件执行

### 执行上下文

为可视化代码创建安全的执行环境：

```typescript
function createExecutionContext(files: Map<string, string>): any {
  return {
    require,           // 模块导入
    exports,           // 模块导出
    module,            // 模块对象
    console,           // 控制台
    setTimeout,        // 定时器
    document,          // DOM 操作
    window: {          // 受限的 window 对象
      addEventListener,
      removeEventListener,
      innerWidth,
      innerHeight
    }
  }
}
```

### 模块接口

可视化模块必须实现的接口：

```typescript
interface VisualizerModule {
  render: (container: HTMLElement, state: any) => void
  cleanup?: () => void
  onStateUpdate?: (state: any) => void
}
```

| 方法 | 说明 |
|------|------|
| `render` | 渲染游戏状态到容器（必需） |
| `cleanup` | 清理资源（可选） |
| `onStateUpdate` | 状态更新回调（可选） |

---

## 状态传递

### 渲染流程

```typescript
// 1. 加载可视化组件
const visualizer = await loadVisualizer('guess_number', container, context)

// 2. 初始化 Visualizer
visualizer.initialize(container, context)

// 3. 状态更新时
visualizer.onStateUpdate(isFull, newState, version)

// 4. 游戏事件
visualizer.onGameEvent(eventType, data)

// 5. 清理
visualizer.cleanup()
```

### 状态格式

游戏状态由游戏模块定义，可视化组件根据游戏类型解析：

```typescript
// 示例：井字棋状态
{
  board: [
    ['X', 'O', null],
    [null, 'X', null],
    [null, null, 'O']
  ],
  current_turn: 0,
  winner: null
}
```

---

## 错误处理

### 错误类型

| 错误 | 原因 | 处理 |
|------|------|------|
| 版本获取失败 | 网络错误或游戏类型不存在 | 显示错误，提供重试 |
| 下载失败 | 网络错误或文件不存在 | 显示错误，提供重试 |
| 执行失败 | 代码错误或接口不匹配 | 显示错误，提供强制刷新 |
| 渲染失败 | 状态格式错误 | 记录错误，继续运行 |

### 错误界面

```vue
<!-- 错误状态 -->
<div v-else-if="hasError" class="error-container">
  <el-result
    icon="error"
    title="加载失败"
    :sub-title="error || '无法加载游戏渲染器'"
  >
    <template #extra>
      <el-button type="primary" @click="handleRetry">
        重试
      </el-button>
      <el-button @click="handleReload">
        强制刷新
      </el-button>
    </template>
  </el-result>
</div>
```

---

## 使用示例

### 在 GameRoom.vue 中使用

```vue
<template>
  <div class="game-room">
    <!-- 游戏可视化 -->
    <VisualizerLoader :game-type="gameType" />
    
    <!-- 游戏控制面板 -->
    <GameControls />
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useGameStateStore } from '@/stores/gameState'
import VisualizerLoader from '@/components/game/VisualizerLoader.vue'

const gameStateStore = useGameStateStore()

const gameType = computed(() => gameStateStore.gameType)
</script>
```

### 使用 Composable

```typescript
import { useVisualizerLoader } from '@/composables/useVisualizerLoader'
import { useGameClientCore } from '@/composables/useGameClientCore'

const {
  status,
  progress,
  error,
  isLoading,
  isReady,
  hasError,
  loadVisualizer,
  cleanup,
  reload
} = useVisualizerLoader()

const gameClient = useGameClientCore()

// 连接到游戏
await gameClient.connect('game-123', 'player')

// 加载可视化
const context: VisualizerContext = {
  gameId: 'game-123',
  gameType: 'guess_number',
  playerId: 'player-1',
  mode: 'player',
  getState: () => ({ state: gameState.value, version: stateVersion.value }),
  sendGameEvent: async (eventType, data) => {
    await gameClient.sendGameEvent(eventType, data)
  }
}

const visualizer = await loadVisualizer('guess_number', container, context)

// 加载到 GameClientCore
await gameClient.loadVisualizer(visualizer, containerElement)

// 清理
cleanup()
gameClient.disconnect()
```

---

## 性能优化

### 缓存优化

- 使用 IndexedDB 持久化缓存
- 内存缓存热点数据
- 版本号机制避免重复下载

### 加载优化

- 并行下载多个文件
- 按需加载（进入游戏房间时才加载）
- 进度反馈提升用户体验

### 渲染优化

- 支持 `onStateUpdate` 增量更新
- 避免不必要的重新渲染
- 及时清理资源

---

## 相关文档

| 文档 | 说明 |
|------|------|
| [../README.md](../README.md) | 前端模块概览 |
| [../important-systems.md](../important-systems.md) | 重要系统说明 |
| [state-management.md](./state-management.md) | 游戏状态管理 |
| [websocket.md](./websocket.md) | WebSocket 通信 |

---

*文档版本: 2026-04-07*
