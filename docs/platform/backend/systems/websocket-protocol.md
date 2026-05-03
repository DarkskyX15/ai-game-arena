# WebSocket 消息协议

> 定义客户端与服务端之间的 WebSocket 通信格式，使用 Pydantic 提供类型安全

---

## 一、协议概述

### 1.1 设计目标

- **类型安全**：使用 Pydantic 模型提供编译时类型检查
- **自动验证**：运行时自动验证数据格式
- **IDE 支持**：代码补全和跳转
- **序列化**：内置 JSON 转换
- **可扩展**：支持游戏特定的动态字段

### 1.2 设计原则

- **核心字段强类型**：`game_id`, `request_id` 等使用强类型
- **游戏字段动态化**：`action`, `data` 等保持 `Dict[str, Any]`
- **消息类型区分**：使用 `Literal` 类型区分不同消息

### 1.3 消息分类

| 方向 | 消息类型 | 用途 |
|------|----------|------|
| 服务端 → 客户端 | `state_full` | 全量状态同步 |
| 服务端 → 客户端 | `state_delta` | 增量状态更新 |
| 服务端 → 客户端 | `validation_request` | 状态校验请求 |
| 服务端 → 客户端 | `game_event` | 游戏事件通知 |
| 服务端 → 客户端 | `system_event` | 系统事件通知 |
| 服务端 → 客户端 | `pong` | 心跳响应 |
| 服务端 → 客户端 | `error` | 错误响应 |
| 客户端 → 服务端 | `ping` | 心跳请求 |
| 客户端 → 服务端 | `game_event` | 游戏事件提交 |

---

## 二、服务端 → 客户端消息

### 2.1 全量状态同步 (state_full)

**使用场景**：

- 客户端首次连接
- 状态同步出错后的恢复
- 客户端请求全量状态

**消息格式**：

```json
{
    "type": "state_full",
    "payload": {
        "game_id": "g_abc123",
        "state": {
            "players": [...],
            "current_turn": "p_xxx",
            "board": [...]
        },
        "version": 42
    }
}
```

**Pydantic 模型**：

```python
class StateFullPayload(BaseModel):
    game_id: str
    state: Dict[str, Any]      # 游戏特定状态
    version: int               # 状态版本号

class StateFullMessage(BaseModel):
    type: Literal["state_full"]
    payload: StateFullPayload
```

**字段说明**：

| 字段 | 类型 | 说明 |
|------|------|------|
| `game_id` | `str` | 游戏唯一标识 |
| `state` | `Dict[str, Any]` | 完整的游戏状态 |
| `version` | `int` | 状态版本号，用于增量同步 |

---

### 2.2 增量状态更新 (state_delta)

**使用场景**：

- 状态变化频繁时减少数据传输
- 客户端已持有基础状态

**消息格式**：

```json
{
    "type": "state_delta",
    "payload": {
        "game_id": "g_abc123",
        "patch": [
            {"op": "replace", "path": "/current_turn", "value": "p_yyy"},
            {"op": "add", "path": "/moves/-", "value": {...}}
        ],
        "version": 43
    }
}
```

**Pydantic 模型**：

```python
class StateDeltaPayload(BaseModel):
    game_id: str
    patch: List[Dict[str, Any]]  # RFC 6902 JSON Patch
    version: int

class StateDeltaMessage(BaseModel):
    type: Literal["state_delta"]
    payload: StateDeltaPayload
```

**JSON Patch 操作**（RFC 6902 标准）：

详见 [JSON Patch 参考文档](../../shared/json-patch-reference.md)。

| 操作 | 说明 | 必需字段 | 示例 |
|------|------|---------|------|
| `add` | 添加值 | `op`, `path`, `value` | `{"op": "add", "path": "/moves/-", "value": {...}}` |
| `remove` | 删除值 | `op`, `path` | `{"op": "remove", "path": "/players/2"}` |
| `replace` | 替换值 | `op`, `path`, `value` | `{"op": "replace", "path": "/score", "value": 100}` |
| `move` | 移动值 | `op`, `from`, `path` | `{"op": "move", "from": "/a", "path": "/b"}` |
| `copy` | 复制值 | `op`, `from`, `path` | `{"op": "copy", "from": "/a", "path": "/b"}` |
| `test` | 测试值 | `op`, `path`, `value` | `{"op": "test", "path": "/version", "value": 5}` |

---

### 2.3 状态校验请求 (validation_request)

**使用场景**：

- 定期校验客户端状态一致性
- 客户端发现不一致时请求全量状态

**消息格式**：

```json
{
    "type": "validation_request",
    "payload": {
        "game_id": "g_abc123",
        "state_hash": "a1b2c3d4",
        "sync_count": 100
    }
}
```

**Pydantic 模型**：

```python
class ValidationRequestPayload(BaseModel):
    game_id: str
    state_hash: str      # 当前状态哈希值（前8位）
    sync_count: int      # 同步计数器

class ValidationRequestMessage(BaseModel):
    type: Literal["validation_request"]
    payload: ValidationRequestPayload
```

**客户端处理**：

```javascript
if (clientStateHash !== state_hash) {
    // 状态不一致，请求全量状态
    ws.send(JSON.stringify({
        type: 'state_request',
        payload: {}
    }));
}
```

---

### 2.4 游戏事件通知 (game_event)

**使用场景**：

- 回合开始/结束
- 游戏结束
- 其他游戏生命周期事件

**消息格式**：

```json
{
    "type": "game_event",
    "payload": {
        "game_id": "g_abc123",
        "event_type": "turn_start",
        "data": {
            "player_id": "p_xxx",
            "time_limit": 30
        },
        "target_player_id": "p_xxx",
        "timestamp": "2026-04-05T12:00:00Z"
    }
}
```

**Pydantic 模型**：

```python
class GameEventPayload(BaseModel):
    game_id: str
    event_type: str                    # 事件类型
    data: Dict[str, Any]               # 事件数据
    target_player_id: Optional[str]    # 目标玩家ID，None表示广播
    timestamp: datetime                # 事件发生时间

class GameEventMessage(BaseModel):
    type: Literal["game_event"]
    payload: GameEventPayload
```

**常见事件类型**：

| 事件类型 | 说明 | 数据示例 |
|----------|------|----------|
| `turn_start` | 回合开始 | `{"player_id": "p_xxx", "time_limit": 30}` |
| `turn_end` | 回合结束 | `{"player_id": "p_xxx"}` |
| `game_over` | 游戏结束 | `{"winner": "p_xxx", "reason": "checkmate"}` |
| `player_action` | 玩家行动 | `{"player_id": "p_xxx", "action": "move", ...}` |

---

### 2.5 系统事件通知 (system_event)

**使用场景**：

- 玩家加入/离开
- 连接断开
- 系统错误
- 认证成功

**消息格式**：

```json
{
    "type": "system_event",
    "payload": {
        "event_type": "player_joined",
        "data": {
            "player_id": "p_xxx",
            "nickname": "Alice"
        },
        "timestamp": "2026-04-05T12:00:00Z"
    }
}
```

**Pydantic 模型**：

```python
class SystemEventPayload(BaseModel):
    event_type: str
    data: Dict[str, Any]
    timestamp: datetime

class SystemEventMessage(BaseModel):
    type: Literal["system_event"]
    payload: SystemEventPayload
```

**常见事件类型**：

| 事件类型 | 说明 | 触发时机 |
|----------|------|----------|
| `authenticated` | 认证成功 | WebSocket 连接认证成功后 |
| `player_joined` | 玩家加入 | 新玩家加入游戏时 |
| `player_left` | 玩家离开 | 玩家离开游戏时 |
| `player_disconnected` | 玩家断线 | 玩家 WebSocket 断开时 |
| `game_started` | 游戏开始 | 游戏从 waiting 变为 playing 时 |
| `game_ended` | 游戏结束 | 游戏结束时 |

---

### 2.6 心跳响应 (pong)

**使用场景**：

- 响应客户端的 ping 请求
- 测量网络延迟

**消息格式**：

```json
{
    "type": "pong",
    "payload": {
        "ping_timestamp": 1712313600.123,
        "server_timestamp": 1712313600.456
    }
}
```

**Pydantic 模型**：

```python
class PongPayload(BaseModel):
    ping_timestamp: float      # 对应 ping 的时间戳
    server_timestamp: float    # 服务端响应时间戳

class PongMessage(BaseModel):
    type: Literal["pong"]
    payload: PongPayload
```

---

### 2.7 错误响应 (error)

**使用场景**：

- 消息格式错误
- 无权操作
- 游戏不存在
- 其他错误情况

**消息格式**：

```json
{
    "type": "error",
    "payload": {
        "code": "GAME_NOT_FOUND",
        "message": "Game g_abc123 does not exist"
    }
}
```

**Pydantic 模型**：

```python
class ErrorPayload(BaseModel):
    code: str      # 错误码
    message: str   # 错误描述

class ErrorMessage(BaseModel):
    type: Literal["error"]
    payload: ErrorPayload
```

**错误码定义**：

```python
class ErrorCode:
    GAME_NOT_FOUND = "GAME_NOT_FOUND"      # 游戏不存在
    GAME_FULL = "GAME_FULL"                # 游戏已满
    INVALID_MESSAGE = "INVALID_MESSAGE"    # 消息格式错误
    UNAUTHORIZED = "UNAUTHORIZED"          # 无权操作
    INVALID_REQUEST = "INVALID_REQUEST"    # 请求ID不存在
    TIMEOUT = "TIMEOUT"                    # 操作超时
    CONNECTION_ERROR = "CONNECTION_ERROR"  # 连接错误
    INTERNAL_ERROR = "INTERNAL_ERROR"      # 内部错误
```

---

## 三、客户端 → 服务端消息

### 3.1 心跳请求 (ping)

**使用场景**：

- 保持连接活跃
- 测量网络延迟

**消息格式**：

```json
{
    "type": "ping",
    "payload": {
        "timestamp": 1712313600.123
    }
}
```

**Pydantic 模型**：

```python
class PingPayload(BaseModel):
    timestamp: float   # 客户端发送时间戳

class PingMessage(BaseModel):
    type: Literal["ping"]
    payload: PingPayload
```

**客户端示例**：

```javascript
// 每 30 秒发送一次心跳
setInterval(() => {
    ws.send(JSON.stringify({
        type: 'ping',
        payload: { timestamp: Date.now() }
    }));
}, 30000);

// 接收 pong 计算延迟
ws.onmessage = (event) => {
    const msg = JSON.parse(event.data);
    if (msg.type === 'pong') {
        const latency = Date.now() - msg.payload.ping_timestamp;
        console.log(`Latency: ${latency}ms`);
    }
};
```

---

### 3.2 游戏事件提交 (game_event)

**使用场景**：

- 玩家执行游戏动作
- 提交游戏决策

**消息格式**：

```json
{
    "type": "game_event",
    "payload": {
        "game_id": "g_abc123",
        "event_type": "make_move",
        "data": {
            "from": "e2",
            "to": "e4"
        },
        "target_player_id": null,
        "timestamp": "2026-04-05T12:00:00Z"
    }
}
```

**注意**：客户端提交的 `game_event` 与服务端下发的格式相同，但 `target_player_id` 通常为 `null`（服务端会处理）。

---

## 四、消息解析

### 4.1 服务端消息解析

```python
from app.models.messages import parse_message

# 接收消息
data = await websocket.receive_json()

# 解析为对应的消息模型
msg = parse_message(data)

# 根据类型处理
if isinstance(msg, PingMessage):
    # 处理 ping
    await handle_ping(websocket, msg.payload)
elif isinstance(msg, GameEventMessage):
    # 处理 game_event
    await handle_game_event(websocket, msg.payload)
```

### 4.2 客户端消息解析（JavaScript）

```javascript
ws.onmessage = (event) => {
    const msg = JSON.parse(event.data);
    
    switch (msg.type) {
        case 'state_full':
            handleFullState(msg.payload);
            break;
        case 'state_delta':
            handleDeltaState(msg.payload);
            break;
        case 'game_event':
            handleGameEvent(msg.payload);
            break;
        case 'system_event':
            handleSystemEvent(msg.payload);
            break;
        case 'error':
            handleError(msg.payload);
            break;
        default:
            console.warn('Unknown message type:', msg.type);
    }
};
```

---

## 五、便捷函数

### 5.1 创建消息

```python
from app.models.messages import (
    create_state_full_message,
    create_state_delta_message,
    create_game_event_message,
    create_system_event_message,
    create_error_message,
)

# 创建全量状态消息
msg = create_state_full_message(
    game_id="g_abc123",
    state={"players": [...], "current_turn": "p_xxx"},
    version=42
)
await websocket.send_json(msg)

# 创建游戏事件消息
msg = create_game_event_message(
    game_id="g_abc123",
    event_type="turn_start",
    data={"player_id": "p_xxx"},
    target_player_id="p_xxx"  # None 表示广播
)
await websocket.send_json(msg)

# 创建错误消息
msg = create_error_message(
    code="GAME_NOT_FOUND",
    message="Game does not exist"
)
await websocket.send_json(msg)
```

---

## 六、消息流程示例

### 6.1 完整游戏流程

```
客户端                                    服务端
   │                                         │
   │────── WebSocket 连接 ─────────────────►│
   │                                         │
   │◄───── system_event (authenticated) ────│
   │                                         │
   │◄───── state_full (初始状态) ───────────│
   │                                         │
   │────── game_event (玩家动作) ───────────►│
   │                                         │
   │◄───── state_delta (状态更新) ──────────│
   │◄───── game_event (回合开始) ───────────│
   │                                         │
   │────── ping ────────────────────────────►│
   │◄───── pong ────────────────────────────│
   │                                         │
   │◄───── validation_request ──────────────│
   │                                         │
   │────── game_event (玩家动作) ───────────►│
   │                                         │
   │◄───── game_event (游戏结束) ───────────│
   │◄───── state_full (最终状态) ───────────│
```

### 6.2 状态同步流程

```
服务端                    客户端A                 客户端B
   │                        │                       │
   │◄── 玩家A动作 ──────────│                       │
   │                        │                       │
   │── state_delta ───────►│                       │
   │── state_delta ───────────────────────────────►│
   │                        │                       │
   │◄────────────────────────── 玩家B动作 ─────────│
   │                        │                       │
   │── state_delta ───────►│                       │
   │── state_delta ───────────────────────────────►│
```

---

## 七、注意事项

### 7.1 消息大小

- 建议单条消息大小不超过 100KB
- 大文件传输应使用 HTTP API
- 游戏状态应设计为可分页/分块加载

### 7.2 消息顺序

- 同一连接的消息保证按发送顺序到达
- 不同连接的消息顺序不保证
- 使用 `version` 字段检测乱序

### 7.3 错误处理

- 消息解析错误返回 `INVALID_MESSAGE`
- 未知消息类型返回 `INVALID_MESSAGE`
- 业务错误返回具体的错误码

### 7.4 时间戳

- 所有时间戳使用 UTC 时间
- 格式为 ISO 8601（`2026-04-05T12:00:00Z`）
- ping/pong 使用 Unix 时间戳（秒，浮点数）

---

## 八、待办事项 (TODO)

### 8.1 代码改进

- [ ] **迁移 parse_message 到 messages.py**
  - 当前 `protocol.py` 使用简单的 JSON 解析
  - 应迁移到使用 `messages.parse_message` 以获得类型安全
  - 需要修改 `agent_handler.py`, `player_handler.py`, `viewer_handler.py` 中的导入
  - 优势：Pydantic 验证、IDE 支持、更好的错误处理

---

## 九、相关文档

- [WebSocket 连接管理](websocket-management.md) - 连接管理详解
- [messages.py](../files-overview.md#messagespy) - 消息模型定义
- [protocol.py](../files-overview.md#protocolpy) - 协议工具函数

---

*文档版本: 2026-04-05*
