# DevServer WebSocket 协议文档

> **版本**: v2.0  
> **更新日期**: 2026-04-25  
> **状态**: 已实现

---

## 概述

本文档定义 DevTool（前端）与 DevServer（后端）之间的 WebSocket 通信协议。

**设计原则**:
- 所有游戏操作通过 WebSocket 发送，不依赖 HTTP API
- 按组件维度组织消息：Game / Renderer / Visualizer / Game Logic / Server
- 仅保留全量状态同步（`state_sync`），移除增量同步

---

## 连接信息

| 项目 | 值 |
|------|-----|
| 端点 | `ws://{host}:{port}/{api_prefix}/ws` |
| 协议 | 标准 WebSocket |
| 身份验证 | 无（本地开发环境） |
| 连接数限制 | 1（只接受一个 DevTool 客户端） |

---

## 消息格式

所有消息使用 JSON 格式，统一结构：

```json
{
    "type": "message_type",
    "payload": {
        // 消息特定字段
    }
}
```

---

## 消息分类

共 5 类 **21 种**消息：

| 分类 | 消息 | 方向 | 说明 |
|------|------|------|------|
| **Game** | `state_sync` | S2C | 全量状态同步 |
| **Game** | `game_event` | 双向 | 游戏逻辑与 Visualizer 通讯 |
| **Renderer** | `create_renderer` | C2S | 创建 Renderer |
| **Renderer** | `remove_renderer` | C2S | 移除 Renderer |
| **Renderer** | `control_renderer` | C2S | 控制 Renderer |
| **Renderer** | `request_renderer` | C2S | 请求 Renderer 过滤状态 |
| **Renderer** | `renderer_client` | S2C | Renderer 客户端事件 |
| **Renderer** | `renderer_comm` | S2C | Renderer 通讯事件 |
| **Renderer** | `renderer_log` | S2C | Renderer 控制台日志 |
| **Renderer** | `renderer_response` | S2C | Renderer 过滤状态响应 |
| **Visualizer** | `connect_visualizer` | C2S | Visualizer 连接 |
| **Visualizer** | `disconnect_visualizer` | C2S | Visualizer 断开 |
| **Game Logic** | `request_state` | C2S | 请求状态 |
| **Game Logic** | `state_response` | S2C | 状态响应 |
| **Game Logic** | `control_game` | C2S | 控制游戏逻辑 |
| **Game Logic** | `game_comm` | S2C | 游戏逻辑通讯事件 |
| **Game Logic** | `game_log` | S2C | 游戏逻辑控制台日志 |
| **Server** | `reload` | C2S | 热重载 |
| **Server** | `ping` | C2S | 心跳 |
| **Server** | `pong` | S2C | 心跳响应 |
| **通用** | `error` | S2C | 错误响应 |

---

## C2S 消息（Client to Server）

### 1. Renderer 管理

#### create_renderer

**用途**: 创建 Renderer 实例。前端负责生成 `player_id`。

```json
{
    "type": "create_renderer",
    "payload": {
        "player_id": "p_abc123",
        "nickname": "Player 1"
    }
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `player_id` | string | 是 | 前端生成的玩家唯一标识 |
| `nickname` | string | 是 | 玩家显示名称 |

**后端逻辑**: 调用 `ServerRunner.add_player()` → `RendererRunner.create_renderer()`

---

#### remove_renderer

**用途**: 移除 Renderer 实例。

```json
{
    "type": "remove_renderer",
    "payload": {
        "player_id": "p_abc123"
    }
}
```

---

#### control_renderer

**用途**: 控制指定 Renderer 的行为。

```json
{
    "type": "control_renderer",
    "payload": {
        "player_id": "p_abc123",
        "action": "connect" | "disconnect" | "act",
        "data": {}
    }
}
```

| action | 说明 | data 说明 |
|--------|------|-----------|
| `connect` | 标记玩家上线 | 空对象 `{}` |
| `disconnect` | 标记玩家断线 | 空对象 `{}` |
| `act` | 模拟玩家动作 | 包含 event_type 和 data |

---

#### request_renderer

**用途**: 请求指定 Renderer 的过滤后状态。

```json
{
    "type": "request_renderer",
    "payload": {
        "player_id": "a_abc123"
    }
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `player_id` | string | 是 | 目标 Renderer 的玩家ID |

**后端逻辑**: `WebSocketHandler` → `RendererRunner.handle_request_renderer` → `send_renderer_response`

**响应**: `renderer_response`

---

### 2. Visualizer 管理

#### connect_visualizer

**用途**: 通知 DevServer 有新的 Visualizer 连接。前端负责生成 `player_id`。

```json
{
    "type": "connect_visualizer",
    "payload": {
        "player_id": "p_abc123",
        "nickname": "Visualizer 1",
        "mode": "player" | "viewer"
    }
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `player_id` | string | 是 | 前端生成的玩家唯一标识 |
| `nickname` | string | 是 | 玩家显示名称 |
| `mode` | string | 否 | 玩家类型，默认 `"player"` |

#### disconnect_visualizer

**用途**: 通知 DevServer 特定 Visualizer 断开连接。

```json
{
    "type": "disconnect_visualizer",
    "payload": {
        "player_id": "p_abc123"
    }
}
```

---

### 3. 游戏逻辑管理

#### request_state

**用途**: 请求 DevServer 返回当前完整状态。

```json
{
    "type": "request_state",
    "payload": {}
}
```

**响应**: `state_response`

#### control_game

**用途**: 控制游戏逻辑。这是 DevTool 直接操控游戏逻辑的调试接口。

```json
{
    "type": "control_game",
    "payload": {
        "action": "game_event" | "system_event",
        "data": {}
    }
}
```

**action = `game_event`**: 手动模拟向游戏逻辑发送游戏事件，数据格式为 `{ "player_id": "...", "event_type": "...", "data": {...} }`

**action = `system_event`**: 发送系统管理事件，数据格式为 `{ "event_type": "start_game" | "force_stop", "data": {...} }`

> 注意：`control_game(game_event)` 与 `game_event`（C2S）的区别在于：前者是 DevTool 管理面板手动模拟发送，后者是 Visualizer 正常运行时的自动发送。

---

### 4. DevServer 管理

#### reload

```json
{
    "type": "reload",
    "payload": {}
}
```

#### ping

```json
{
    "type": "ping",
    "payload": { "timestamp": 1713686400.123 }
}
```

---

## S2C 消息（Server to Client）

### 1. 游戏类消息

#### state_sync

全量状态同步。DevServer 在游戏状态变化时推送。

```json
{
    "type": "state_sync",
    "payload": {
        "game_id": "dev-guess-number",
        "status": "playing",
        "version": 42,
        "players": [
            { "player_id": "p_abc123", "nickname": "Player 1", "player_type": "human", "is_connected": true }
        ],
        "state": { /* 游戏特定状态 */ }
    }
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `game_id` | string | 游戏实例 ID |
| `status` | string | 游戏状态（waiting/playing/paused/ended） |
| `version` | number | 单调递增版本号 |
| `players` | array | 玩家完整信息列表 |
| `state` | object | 游戏逻辑状态（供 Visualizer 和 JSON 展示） |

**用途**:
- 右侧面板的 StateInspector 据此更新摘要信息和 JSON 展示
- Visualizer 实例据此同步游戏状态（通过 visualizerTabs store）

#### game_event（S2C）

游戏逻辑向 Visualizer 推送事件。

```json
{
    "type": "game_event",
    "payload": {
        "game_id": "dev-guess-number",
        "event_type": "turn_start",
        "data": { "player_id": "p_abc123", "timeout": 30 },
        "target_player_id": "p_abc123"
    }
}
```

---

### 2. Renderer 消息

#### renderer_client

Renderer 通过 `emit_client_event()` 向用户代码通知的事件。

```json
{
    "type": "renderer_client",
    "payload": {
        "player_id": "p_abc123",
        "event_type": "action_required",
        "data": { "choices": ["up", "down", "left", "right"] }
    }
}
```

#### renderer_comm

Renderer 与服务器之间收发的通讯事件记录。

```json
{
    "type": "renderer_comm",
    "payload": {
        "player_id": "p_abc123",
        "direction": "C2S" | "S2C",
        "event_type": "server.action",
        "data": {}
    }
}
```

#### renderer_log

Renderer 的控制台日志输出。

```json
{
    "type": "renderer_log",
    "payload": {
        "source_type": "renderer",
        "level": "info" | "warning" | "error" | "debug",
        "message": "Renderer initialized",
        "timestamp": 1713686400.456
    }
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `source_type` | string | 来源类型（"server" / "renderer"） |
| `level` | string | 日志级别 |
| `message` | string | 日志消息 |
| `timestamp` | number | 时间戳（秒级浮点数） |

---

#### renderer_response

向指定 Renderer 推送过滤后状态。**两种触发方式**：
1. **被动推送**：每次 `send_state_update` 或 `send_game_event` 后自动发送
2. **主动请求**：前端发送 `request_renderer` 后响应

```json
{
    "type": "renderer_response",
    "payload": {
        "player_id": "a_abc123",
        "filtered_state": {
            "is_my_turn": true,
            "remaining_guesses": 5,
            "valid_range": [1, 100]
        }
    }
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `player_id` | string | 关联的 Renderer 玩家ID |
| `filtered_state` | object | 过滤后的玩家视角状态 |

---

### 3. 游戏逻辑消息

#### state_response

响应 `request_state` 请求返回的完整状态信息。

```json
{
    "type": "state_response",
    "payload": {
        "game_id": "dev-guess-number",
        "status": "waiting",
        "version": 42,
        "players": [
            { "player_id": "p_abc123", "nickname": "Player 1", "player_type": "human", "is_connected": true }
        ],
        "state": { /* 游戏状态 */ }
    }
}
```

#### game_comm

游戏逻辑收发的通讯事件记录。

```json
{
    "type": "game_comm",
    "payload": {
        "direction": "C2S" | "S2C",
        "event_type": "player_joined",
        "data": { "player_id": "p_abc123", "nickname": "Player 1" }
    }
}
```

#### game_log

游戏逻辑的控制台日志输出。

```json
{
    "type": "game_log",
    "payload": {
        "source_type": "server",
        "level": "info" | "warning" | "error" | "debug",
        "message": "Game started with 2 players",
        "timestamp": 1713686400.456
    }
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `source_type` | string | 来源类型（"server" / "renderer"） |
| `level` | string | 日志级别 |
| `message` | string | 日志消息 |
| `timestamp` | number | 时间戳（秒级浮点数） |

---

### 4. 通用消息

#### pong

```json
{
    "type": "pong",
    "payload": {
        "ping_timestamp": 1713686400.123,
        "server_timestamp": 1713686400.456
    }
}
```

#### error

```json
{
    "type": "error",
    "payload": {
        "code": "GAME_NOT_INITIALIZED",
        "message": "Game not initialized"
    }
}
```

| 错误码 | 说明 |
|--------|------|
| `MISSING_FIELD` | 缺少必填字段 |
| `CREATE_RENDERER_FAILED` | 创建 Renderer 失败 |
| `PLAYER_NOT_FOUND` | 玩家不存在 |
| `GAME_NOT_INITIALIZED` | 游戏未初始化 |
| `RELOAD_FAILED` | 重载失败 |
| `INVALID_ACTION` | 无效的操作类型 |
| `INTERNAL_ERROR` | 内部错误 |

---

## vs 旧版协议差异

| 操作 | 消息 | 说明 |
|------|------|------|
| 🗑 移除 | `state_full` | 由 `state_sync` 替代 |
| 🗑 移除 | `state_delta` | 不再增量同步 |
| 🗑 移除 | `add_player` | 由 `create_renderer` + `connect_visualizer` 替代 |
| 🗑 移除 | `remove_player` | 由 `remove_renderer` + `disconnect_visualizer` 替代 |
| 🗑 移除 | `disconnect_player` | 由 `control_renderer(disconnect)` 替代 |
| 🗑 移除 | `get_state` | 由 `request_state` 替代 |
| 🗑 移除 | `player_added` | 不再需要专门的响应消息 |
| 🗑 移除 | `system_event`（双向） | 拆分为 `renderer_comm`、`game_comm`、`control_game` |
| 🗑 移除 | `client_event` | 由 `renderer_client` 替代 |
| ✨ 新增 | `state_sync` | 全量状态同步 |
| ✨ 新增 | `create_renderer` / `remove_renderer` / `control_renderer` | Renderer 管理 |
| ✨ 新增 | `renderer_client` / `renderer_comm` / `renderer_log` | Renderer 专用通道 |
| ✨ 新增 | `connect_visualizer` / `disconnect_visualizer` | Visualizer 管理 |
| ✨ 新增 | `request_state` / `state_response` | 按需状态查询 |
| ✨ 新增 | `control_game` / `game_comm` / `game_log` | 游戏逻辑调试 |
| 🔄 保留 | `game_event`、`reload`、`ping`/`pong`、`error` | 不变 |

---

## 典型交互流程

```
启动游戏 + 添加 Renderer:
DevTool                              DevServer
  │                                     │
  │ ──── create_renderer ────────────>  │  (创建 Renderer，添加玩家)
  │                                     │
  │ <──── state_sync ───────────────── │  (全量状态同步)
  │ <──── game_comm (player_joined) ── │  (通讯事件记录)
  │                                     │
  │ ──── control_game (system_event: start_game) ──>  │
  │                                     │
  │ <──── state_sync ───────────────── │  (状态更新)
  │ <──── game_event (turn_start) ──── │  (游戏事件)
  │                                     │

发送游戏事件:
  │ ──── control_game (game_event) ──> │  (DevTool 手动模拟)
  │                                     │
  │ <──── state_sync ───────────────── │
  │ <──── game_comm ────────────────── │
  │                                     │

Renderer 客户端事件:
  │                                     │  (Renderer 内部触发)
  │ <──── renderer_client ──────────── │  (如 action_required)
  │ <──── renderer_comm ────────────── │  (通讯记录)
```

---

*文档版本: 2026-04-25*
