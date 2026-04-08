# WebSocket 消息协议

> Python 客户端与服务端之间的 WebSocket 消息格式定义和处理流程

**相关源码**:
- [`AgentClientCore._handle_message()`](../../../python-package/aiga-client/src/aiga_client/core/client.py) - 消息处理实现
- [`Connection`](../../../python-package/aiga-client/src/aiga_client/core/connection.py) - WebSocket 连接实现

---

## 一、协议概述

Python 客户端与服务端通过 WebSocket 进行双向通信，所有消息采用统一的 JSON 格式。消息分为**服务端发送**和**客户端发送**两类。

### 1.1 通用消息格式

```python
{
    "type": "message_type",      # 消息类型，标识消息用途
    "payload": {                 # 消息载荷，具体内容取决于 type
        # 字段定义见各消息类型说明
    }
}
```

### 1.2 消息流向

```
┌─────────────────────────────────────────────────────────┐
│                      消息流向图                          │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  ┌─────────────┐         ┌─────────────┐                │
│  │   Server    │◄───────►│   Client    │                │
│  │             │ WebSocket            │                │
│  └─────────────┘         └──────┬──────┘                │
│                                 │                        │
│                    ┌────────────┼────────────┐          │
│                    │            │            │          │
│                    ▼            ▼            ▼          │
│              ┌─────────┐  ┌─────────┐  ┌─────────┐     │
│              │StateManager│ │Renderer │  │EventBus │     │
│              └─────────┘  └─────────┘  └─────────┘     │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

---

## 二、服务端发送的消息

### 2.1 system_event - 系统事件

**用途**: 服务端发送系统级事件通知

**格式**:
```python
{
    "type": "system_event",
    "payload": {
        "event_type": "authenticated",  # 事件类型
        "data": {                        # 事件数据
            "player_id": "player_xxx",
            "game_type": "guess_number"
        }
    }
}
```

**常见事件类型**:
| event_type | 说明 | data 字段 |
|-----------|------|----------|
| `authenticated` | 认证成功 | `player_id`, `game_type` |

**处理流程**:
1. Core 提取 `event_type` 和 `data`
2. 根据事件类型进行处理
3. `authenticated` 事件：保存 `player_id` 和 `game_type`

---

### 2.2 state_full - 全量状态更新

**用途**: 发送完整的游戏状态（初始连接或状态不一致时）

**格式**:
```python
{
    "type": "state_full",
    "payload": {
        "state": {          # 完整游戏状态
            "target_number": 50,
            "attempts": 3,
            "history": [...]
        },
        "version": 10       # 状态版本号
    }
}
```

**处理流程**:
1. `StateManager.apply_full_state(state, version)` - 更新本地状态
2. `Renderer.on_state_update(True, state, version)` - 通知 Renderer（is_full=True）

---

### 2.3 state_delta - 增量状态更新

**用途**: 发送 JSON Patch 格式的状态变更（正常游戏过程）

**格式**:
```python
{
    "type": "state_delta",
    "payload": {
        "patch": [          # JSON Patch 操作列表 (RFC 6902)
            {"op": "replace", "path": "/attempts", "value": 4},
            {"op": "add", "path": "/history/-", "value": {...}}
        ],
        "version": 11       # 目标版本号
    }
}
```

**处理流程**:
1. `StateManager.apply_patch(patch, version)` - 应用增量更新
2. `Renderer.on_state_update(False, state, version)` - 通知 Renderer（is_full=False）
3. 如果应用失败，请求全量状态

---

### 2.4 game_event - 游戏事件

**用途**: 服务端发送游戏特定事件

**格式**:
```python
{
    "type": "game_event",
    "payload": {
        "event_type": "action_request",  # 游戏事件类型
        "data": {                         # 事件数据
            "request_id": "req_xxx",
            "timeout": 30
        }
    }
}
```

**重要说明**:
`game_event` 消息的 `event_type` 字段是**游戏特定的**，由具体游戏定义。Python 客户端只负责转发，不解释具体事件类型。

**处理流程**:
1. Core 转发给 `Renderer.on_game_event(event_type, data)`
2. Renderer 处理并可能发射客户端事件

---

### 2.5 validation_request - 状态校验请求

**用途**: 服务端请求客户端验证状态一致性

**格式**:
```python
{
    "type": "validation_request",
    "payload": {
        "game_id": "g_abc123",
        "state_hash": "a1b2c3d4",  # 当前状态哈希值（前8位）
        "sync_count": 100          # 同步计数器
    }
}
```

**处理流程**:
1. `StateManager.calculate_hash()` - 计算当前状态哈希
2. 发送 `validation_response` 响应

---

### 2.6 pong - 心跳响应

**用途**: 服务端对 ping 的响应

**格式**:
```python
{
    "type": "pong",
    "payload": {
        "ping_timestamp": 1234567890.123,   # 对应 ping 的时间戳
        "server_timestamp": 1234567890.456  # 服务端响应时间戳
    }
}
```

**处理流程**:
1. `Connection.update_pong_time()` - 更新最后 pong 时间

---

### 2.7 error - 错误消息

**用途**: 服务端通知错误

**格式**:
```python
{
    "type": "error",
    "payload": {
        "code": "INVALID_ACTION",    # 错误代码
        "message": "Action is not valid",  # 错误信息
        "details": {...}             # 详细错误信息（可选）
    }
}
```

**处理流程**:
1. 记录错误日志
2. 可选：通过客户端总线通知用户程序

---

## 三、客户端发送的消息

### 3.1 ping - 心跳请求

**用途**: 客户端定期发送心跳

**格式**:
```python
{
    "type": "ping",
    "payload": {
        "timestamp": 1234567890.123  # 客户端时间戳
    }
}
```

**发送时机**: Connection 心跳循环，默认 30 秒间隔

---

### 3.2 state_request - 请求全量状态

**用途**: 客户端请求发送完整状态（通常是在增量更新失败时）

**格式**:
```python
{
    "type": "state_request",
    "payload": {}
}
```

**发送时机**: `state_delta` 应用失败时自动发送

---

### 3.3 validation_response - 状态校验响应

**用途**: 响应服务端的 validation_request

**格式**:
```python
{
    "type": "validation_response",
    "payload": {
        "hash": "a1b2c3d4...",   # 实际状态哈希
        "version": 10            # 当前版本号
    }
}
```

**发送时机**: 收到 `validation_request` 后自动响应

---

### 3.4 game_event - 游戏事件

**用途**: 客户端发送游戏事件（动作、消息等）

**格式**:
```python
{
    "type": "game_event",
    "payload": {
        "event_type": "action",      # 事件类型
        "data": {                     # 事件数据
            "move": "up",
            "value": 50
        }
    }
}
```

**发送流程**:
1. 用户程序调用 `send_event(event_type, data)`
2. Core 转发给 `Renderer.handle_client_event()`
3. Renderer 预处理后调用 `_send_game_event()`
4. Connection 发送消息

---

## 四、消息处理流程

### 4.1 接收消息处理

```
收到消息
    │
    ▼
┌─────────────────┐
│  解析 JSON       │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  提取 type      │
└────────┬────────┘
         │
    ┌────┴────┬──────────┬──────────┬──────────┐
    │         │          │          │          │
    ▼         ▼          ▼          ▼          ▼
system_  state_full  state_delta game_event  pong
 event      │           │           │          │
    │       │           │           │          │
    ▼       ▼           ▼           ▼          ▼
处理认证  StateManager StateManager Renderer 更新
          全量更新     增量更新    处理      pong时间
             │           │           │
             └───────────┴───────────┘
                         │
                         ▼
                    Renderer
                    状态更新
```

### 4.2 发送消息流程

```
用户程序
    │
    │ send_event()
    ▼
┌─────────────────┐
│      Core       │
│  handle_client  │
│    _event()     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│    Renderer     │
│  预处理/验证     │
└────────┬────────┘
         │
         │ _send_game_event()
         ▼
┌─────────────────┐
│   Connection    │
│     send()      │
└────────┬────────┘
         │
         ▼
     WebSocket
         │
         ▼
     Server
```

---

## 五、与后端协议的对应关系

Python 客户端的消息协议与后端 [WebSocket 协议](../../backend/systems/websocket-protocol.md) 完全对应：

| 消息类型 | 后端定义 | Python 客户端 |
|---------|---------|--------------|
| `system_event` | ✅ | ✅ |
| `state_full` | ✅ | ✅ |
| `state_delta` | ✅ | ✅ |
| `game_event` | ✅ | ✅ |
| `validation_request` | ✅ | ✅ |
| `validation_response` | ✅ | ✅ |
| `ping` | ✅ | ✅ |
| `pong` | ✅ | ✅ |
| `error` | ✅ | ✅ |
| `state_request` | ✅ | ✅ |

---

## 六、相关文档

| 文档 | 说明 |
|------|------|
| [客户端核心](./client-core.md) | 消息处理实现代码 |
| [连接管理](./connection-management.md) | 消息收发底层实现 |
| [后端 WebSocket 协议](../../backend/systems/websocket-protocol.md) | 服务端协议定义 |

---

*文档版本: 2026-04-06*
