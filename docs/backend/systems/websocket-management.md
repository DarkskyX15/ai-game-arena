# WebSocket 连接管理

> 处理玩家、AI 代理、观众三种类型的 WebSocket 连接，是实时通信的核心组件

---

## 一、系统概述

### 1.1 什么是 WebSocket 连接管理

WebSocket 连接管理系统负责处理客户端与服务器之间的实时双向通信。它管理三种类型的连接：玩家（Player）、AI 代理（Agent）、观众（Viewer），每种类型有不同的认证方式和权限。

### 1.2 设计目标

- **统一入口**：通过 `manager.py` 统一处理所有 WebSocket 连接
- **类型区分**：区分玩家、Agent、观众三种连接类型
- **身份验证**：支持 API Key（Agent）和 JWT（Player/Viewer）两种认证方式
- **职责分离**：manager 负责认证和分发，handler 负责业务逻辑
- **自动清理**：连接断开时自动清理资源

### 1.3 架构设计

```
┌─────────────────────────────────────────────────────────────┐
│                    WebSocket 管理器                          │
│                      (manager.py)                            │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  路由注册                                             │  │
│  │  - /ws/agent/{game_id}  - AI 代理连接                  │  │
│  │  - /ws/player/{game_id} - 玩家连接                     │  │
│  │  - /ws/viewer/{game_id} - 观众连接                     │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  身份验证                                             │  │
│  │  - Agent: API Key 验证                                │  │
│  │  - Player/Viewer: JWT Token 验证                      │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  连接分发                                             │  │
│  │  - 验证游戏存在                                       │  │
│  │  - 调用对应 Handler                                   │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────────────────┬────────────────────────────────────┘
                         │
         ┌───────────────┼───────────────┐
         ▼               ▼               ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│  Agent Handler  │ │ Player Handler  │ │ Viewer Handler  │
│ (agent_handler) │ │(player_handler) │ │(viewer_handler) │
└─────────────────┘ └─────────────────┘ └─────────────────┘
```

---

## 二、连接类型

### 2.1 三种连接类型对比

| 特性 | Agent (AI 代理) | Player (人类玩家) | Viewer (观众) |
|------|-----------------|-------------------|---------------|
| **端点** | `/ws/agent/{game_id}` | `/ws/player/{game_id}` | `/ws/viewer/{game_id}` |
| **认证方式** | API Key | JWT Token | JWT Token |
| **身份标识** | `api_key_id` | `user_id` | `user_id` |
| **player_id 前缀** | `a_` | `p_` | `v_` |
| **可发送事件** | ✅ game_event | ✅ game_event | ❌ 只读 |
| **可接收状态** | ✅ | ✅ | ✅ |
| **加入游戏** | ✅ | ✅ | ❌ |

### 2.2 Agent 连接

**用途**：AI 代理（机器人）连接游戏

**认证方式**：
- API Key（格式：`ak_live_xxxxxxxx...`）
- 通过 `Sec-WebSocket-Protocol` 头部或查询参数传递

**特点**：
- 使用 API Key ID 识别和区分不同的 Agent
- 支持同一用户创建多个 Agent（不同 API Key）
- 可以发送 game_event 参与游戏

### 2.3 Player 连接

**用途**：人类玩家连接游戏

**认证方式**：
- JWT Token
- 通过 Cookie、查询参数或子协议传递

**特点**：
- 使用 user_id 识别玩家
- 支持断线重连（通过 user_id 识别）
- WebSocket 连接建立即自动加入游戏

### 2.4 Viewer 连接

**用途**：观众观看游戏（只读）

**认证方式**：
- JWT Token

**特点**：
- 只能接收状态更新，不能发送 game_event
- 不加入游戏（不在 game_session.players 中）
- 适合直播、观战场景

---

## 三、连接流程

### 3.1 通用连接流程

```
客户端发起 WebSocket 连接
         │
         ▼
┌─────────────────────────────────────────┐
│  1. 接受连接 (websocket.accept())       │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  2. 身份验证                            │
│     - Agent: 提取并验证 API Key         │
│     - Player/Viewer: 提取并验证 JWT     │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  3. 验证游戏存在                        │
│     - 检查 game_id 是否有效             │
│     - 获取 GameSession                  │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  4. 添加到游戏                          │
│     - 调用 game_session.add_player()    │
│     - 获取 player_id                    │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  5. 添加到 RoomManager                  │
│     - 建立 WebSocket 到 player_id 映射  │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  6. 发送初始状态                        │
│     - 发送全量状态给客户端              │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  7. 进入消息循环                        │
│     - 接收并处理客户端消息              │
│     - 转发 game_event 给游戏逻辑        │
└─────────────────────────────────────────┘
```

### 3.2 Agent 连接详细流程

```python
# manager.py
@app.websocket("/ws/agent/{game_id}")
async def agent_websocket(websocket: WebSocket, game_id: str):
    await websocket.accept()
    
    # 1. 提取 API Key
    api_key = await _extract_api_key(websocket)
    if not api_key:
        await _send_auth_error(websocket, "API Key required")
        return
    
    # 2. 验证 API Key
    api_key_data = await _validate_api_key(api_key)
    if not api_key_data:
        await _send_auth_error(websocket, "Invalid API Key")
        return
    
    api_key_id = api_key_data["api_key_id"]
    
    # 3. 验证游戏存在
    game_session = await _get_game_session(websocket, game_id)
    if not game_session:
        return
    
    # 4. 提取 nickname（可选）
    nickname = await _extract_nickname(websocket)
    
    # 5. 进入 Handler
    await agent_websocket_handler(
        websocket, game_id, api_key_id, game_session, nickname
    )
```

### 3.3 断开连接处理

当 WebSocket 连接断开时，系统会执行以下清理操作：

```python
# 在 Handler 的 finally 块中
finally:
    # 1. 从 RoomManager 移除连接
    await room_manager.remove_connection(player_id, reason="connection_closed")
    
    # 2. 标记玩家为离线（发送 player_disconnect system_event）
    await game_session.disconnect_player(player_id)
    
    # 注意：玩家不从 game_session.players 中移除，支持重连
```

---

## 四、Handler 设计

### 4.1 Handler 职责划分

| Handler | 主要职责 | 特殊处理 |
|---------|----------|----------|
| `agent_handler.py` | 处理 AI 代理连接 | 使用 api_key_id 识别，支持自定义 nickname |
| `player_handler.py` | 处理人类玩家连接 | 从数据库获取 username 作为 nickname |
| `viewer_handler.py` | 处理观众连接 | 只读，拒绝 game_event |

### 4.2 Handler 通用结构

所有 Handler 都遵循相同的结构：

```python
async def xxx_websocket_handler(
    websocket: WebSocket,
    game_id: str,
    user_id: str,  # 或 api_key_id / viewer_id
    game_session: GameSession,
    nickname: Optional[str] = None
) -> None:
    room_manager = game_session.room_manager
    
    # 1. 添加到 GameSession（获取 player_id）
    player_id = await game_session.add_player(...)
    if not player_id:
        await send_error(websocket, ErrorCode.GAME_FULL, "...")
        return
    
    try:
        # 2. 添加到 RoomManager
        await room_manager.add_connection(player_id, websocket)
        
        # 3. 发送认证成功事件
        auth_message = create_system_event_message(...)
        await websocket.send_json(auth_message)
        
        # 4. 发送初始状态
        await _send_initial_state(websocket, game_session)
        
        # 5. 消息循环
        while True:
            data = await websocket.receive_text()
            # 解析并处理消息...
            
    except Exception as e:
        logger.error(f"Handler error: {e}")
    finally:
        # 6. 清理
        await room_manager.remove_connection(player_id, ...)
        await game_session.disconnect_player(player_id)
```

### 4.3 消息处理流程

```python
# 消息循环中的处理流程
while True:
    data = await websocket.receive_text()
    
    # 1. 解析消息
    parsed = await parse_message(data)
    if not parsed:
        await send_error(websocket, ErrorCode.INVALID_MESSAGE, "...")
        continue
    
    msg_type, payload = parsed
    
    # 2. 处理通用消息（ping, state_request）
    handled = await handle_common_message(
        websocket, game_session, player_id, msg_type, payload
    )
    if handled:
        continue
    
    # 3. 处理 game_event（Agent/Player）
    if msg_type == "game_event":
        await handle_game_event(websocket, game_session, player_id, payload)
    else:
        await send_error(websocket, ErrorCode.INVALID_MESSAGE, "...")
```

---

## 五、身份验证

### 5.1 API Key 验证（Agent）

**提取方式**：

```python
async def _extract_api_key(websocket: WebSocket) -> Optional[str]:
    # 方式1: Sec-WebSocket-Protocol 头部
    protocols = websocket.headers.get("sec-websocket-protocol", "")
    
    # 方式2: 查询参数
    query_params = parse_qs(websocket.url.query)
    
    # 方式3: 自定义头部
    api_key = websocket.headers.get("x-api-key")
```

**验证流程**：

```python
async def _validate_api_key(api_key: str) -> Optional[Dict[str, str]]:
    # 1. 使用缓存验证（O(1) 查找）
    cache = get_api_key_cache()
    cached = cache.get(api_key)
    
    if cached:
        return cached
    
    # 2. 缓存未命中，查询数据库
    # ... 验证逻辑 ...
    
    # 3. 缓存结果
    cache.set(api_key, {"api_key_id": ..., "user_id": ...})
    
    return {...}
```

### 5.2 JWT 验证（Player/Viewer）

**提取方式**：

```python
async def _extract_jwt_token(websocket: WebSocket) -> Optional[str]:
    # 方式1: Cookie
    cookie = websocket.headers.get("cookie", "")
    
    # 方式2: 查询参数
    query_params = parse_qs(websocket.url.query)
    
    # 方式3: Sec-WebSocket-Protocol
    protocols = websocket.headers.get("sec-websocket-protocol", "")
```

**验证流程**：

```python
async def _validate_jwt_token(token: str) -> Optional[str]:
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[AuthConstants.JWT_ALGORITHM]
        )
        return payload.get("sub")  # 返回 user_id
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None
```

---

## 六、连接状态管理

### 6.1 RoomManager 职责

RoomManager 负责管理游戏房间内的所有 WebSocket 连接：

```python
class RoomManager:
    def __init__(self, game_id: str, message_bus: MessageBus):
        self.game_id = game_id
        self._connections: Dict[str, WebSocket] = {}  # player_id -> WebSocket
        self._message_bus = message_bus
    
    async def add_connection(self, player_id: str, websocket: WebSocket):
        """添加连接"""
        self._connections[player_id] = websocket
        # 发布 PLAYER_JOINED 事件
    
    async def remove_connection(self, player_id: str, reason: str):
        """移除连接"""
        if player_id in self._connections:
            del self._connections[player_id]
        # 发布 PLAYER_LEFT 事件
    
    async def send_to(self, player_id: str, message: Dict[str, Any]):
        """发送消息给指定玩家"""
        websocket = self._connections.get(player_id)
        if websocket:
            await websocket.send_json(message)
    
    async def broadcast(self, message: Dict[str, Any]):
        """广播消息给所有连接"""
        for player_id, websocket in self._connections.items():
            await websocket.send_json(message)
```

### 6.2 连接状态转换

```
┌─────────┐    连接建立     ┌─────────┐
│  离线   │ ─────────────► │  在线   │
│         │                │         │
│         │ ◄───────────── │         │
└─────────┘    连接断开     └─────────┘
                    │
                    │ 断线（可重连）
                    ▼
              ┌─────────┐
              │  断线   │
              │ (保留)  │
              └─────────┘
```

### 6.3 重连机制

GameSession 支持断线重连：

```python
async def add_player(self, user_id: str, nickname: str, api_key_id: Optional[str] = None):
    # 1. 检查是否已在游戏中（重连检查）
    for player in self.players:
        if player.user_id == user_id and not api_key_id:
            # 人类玩家通过 user_id 识别
            if player.is_connected:
                return None  # 已在线，拒绝重复连接
            # 玩家离线，允许重连
            player.is_connected = True
            return player.player_id
    
    # 2. 新玩家，正常添加流程...
```

---

## 七、错误处理

### 7.1 错误码定义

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

### 7.2 错误响应格式

```json
{
    "type": "error",
    "payload": {
        "code": "GAME_FULL",
        "message": "Failed to join game"
    }
}
```

### 7.3 常见错误场景

| 场景 | 错误码 | 处理方式 |
|------|--------|----------|
| 游戏不存在 | `GAME_NOT_FOUND` | 关闭连接 |
| 游戏已满 | `GAME_FULL` | 关闭连接 |
| 认证失败 | - | 关闭连接，发送错误 |
| 消息格式错误 | `INVALID_MESSAGE` | 发送错误，继续连接 |
| 无权操作 | `UNAUTHORIZED` | 发送错误，继续连接 |
| 内部错误 | `INTERNAL_ERROR` | 发送错误，记录日志 |

---

## 八、代码示例

### 8.1 建立 Agent 连接

```javascript
// JavaScript 客户端示例
const ws = new WebSocket(
    'ws://localhost:8000/ws/agent/game_123',
    ['ak_live_xxxxxxxxxxxxxxxx']  // API Key 作为子协议
);

ws.onopen = () => {
    console.log('Connected as Agent');
};

ws.onmessage = (event) => {
    const message = JSON.parse(event.data);
    console.log('Received:', message);
};

// 发送游戏事件
ws.send(JSON.stringify({
    type: 'game_event',
    payload: {
        event_type: 'make_guess',
        data: { number: 42 }
    }
}));
```

### 8.2 建立 Player 连接

```javascript
// 使用 JWT Token
const ws = new WebSocket(
    'ws://localhost:8000/ws/player/game_123?token=eyJhbG...'
);

ws.onopen = () => {
    console.log('Connected as Player');
};
```

### 8.3 发送 Ping 心跳

```javascript
// 保持连接活跃
setInterval(() => {
    ws.send(JSON.stringify({
        type: 'ping',
        payload: {
            timestamp: Date.now()
        }
    }));
}, 30000);

// 接收 pong 响应
ws.onmessage = (event) => {
    const message = JSON.parse(event.data);
    if (message.type === 'pong') {
        const latency = Date.now() - message.payload.ping_timestamp;
        console.log(`Latency: ${latency}ms`);
    }
};
```

---

## 九、注意事项

### 9.1 连接数限制

- 每个游戏的最大连接数由游戏配置决定
- 同一玩家（相同 user_id）不能同时有多个连接
- 同一 Agent（相同 api_key_id）不能同时有多个连接

### 9.2 消息大小限制

- WebSocket 消息大小受 FastAPI/Starlette 限制
- 建议游戏状态保持在合理大小（< 100KB）
- 大文件传输应使用 HTTP API

### 9.3 超时处理

- 连接空闲超时由 WebSocket 协议处理
- 建议客户端定期发送 ping 保持连接
- 服务器会响应 pong，可用于测量延迟

### 9.4 并发安全

- RoomManager 的操作是异步的
- 同一玩家的消息处理是顺序的
- 广播操作会遍历所有连接

---

## 十、相关文档

- [WebSocket 协议](websocket-protocol.md) - 消息格式详解
- [GameSession](game-session.md) - 游戏会话管理
- [RoomManager](../files-overview.md#roommanagerpy) - 房间连接管理
- [Protocol](../files-overview.md#protocolpy) - 协议工具函数

---

*文档版本: 2026-04-05*
