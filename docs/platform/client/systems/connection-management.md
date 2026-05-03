# 连接管理系统

> Connection 类负责 WebSocket 连接的生命周期管理，包括连接建立、心跳维护、消息收发和断开清理

**相关源码**:
- [`Connection`](../../../python-package/aiga-client/src/aiga_client/core/connection.py) - 连接管理类实现

---

## 一、系统概述

**Connection** 是 Python 客户端的 WebSocket 连接管理器，作为与服务器的唯一通信通道。它封装了底层的 WebSocket 操作，提供高可靠的连接服务。

### 1.1 核心职责

- **建立连接** - 构建 WebSocket URL，传递 API Key 认证
- **心跳维护** - 定期发送 ping，检测连接健康状态
- **消息收发** - 提供异步消息发送和接收接口
- **连接状态** - 管理连接状态，处理异常断开

### 1.2 设计特点

- **异步设计** - 完全基于 asyncio，支持高并发
- **手动心跳** - 应用层心跳（ping/pong），更精确的控制
- **状态隔离** - 连接状态与业务逻辑分离

---

## 二、类设计

### 2.1 Connection

```python
class Connection:
    def __init__(
        self,
        ws_url: str,                    # WebSocket 服务器地址
        api_key: str,                   # API Key 认证
        game_id: str,                   # 游戏房间 ID
        nickname: Optional[str] = None, # 玩家昵称
        heartbeat_interval: float = 30.0,  # 心跳间隔（秒）
        heartbeat_timeout: float = 10.0,   # 心跳超时（秒）
        auto_reconnect: bool = True,        # 自动重连（参数保留）
        max_reconnect_attempts: int = 5     # 最大重连次数（参数保留）
    )
```

### 2.2 配置参数

| 参数 | 类型 | 默认值 | 说明 | 状态 |
|------|------|--------|------|------|
| `heartbeat_interval` | float | 30.0 | 心跳发送间隔（秒） | ✅ 已实现 |
| `heartbeat_timeout` | float | 10.0 | 心跳超时时间（秒） | ✅ 已实现 |
| `auto_reconnect` | bool | True | 是否自动重连 | ⏳ 参数保留 |
| `max_reconnect_attempts` | int | 5 | 最大重连尝试次数 | ⏳ 参数保留 |

### 2.3 核心属性

| 属性 | 类型 | 说明 |
|------|------|------|
| `is_connected` | bool | 是否已连接 |
| `is_closed` | bool | 是否已关闭（主动断开） |

---

## 三、连接流程

### 3.1 建立连接

```python
async def connect(self) -> None
```

**连接流程**:
1. 检查是否已连接
2. 构建 WebSocket URL（包含 game_id 和 nickname）
3. 构建 subprotocols（包含 API Key）
4. 建立 WebSocket 连接
5. 启动心跳任务

**URL 构建**:
```
{ws_url}/ws/agent/{game_id}?nickname={nickname}
```

**异常**:
- `AuthenticationError` (401) - API Key 无效
- `ConnectionError` (404) - 游戏房间不存在
- `ConnectionError` - 其他连接错误

---

### 3.2 断开连接

```python
async def disconnect(self) -> None
```

**断开流程**:
1. 标记为已关闭状态
2. 取消心跳任务
3. 关闭 WebSocket 连接
4. 清理状态

---

## 四、API Key 认证

### 4.1 认证方式

Connection 使用 WebSocket Subprotocol 传递 API Key：

```python
subprotocols = [f"apikey-{api_key}"]
```

**格式**: `apikey-<api_key>`

**示例**:
```python
api_key = "ak_live_abc123"
subprotocols = ["apikey-ak_live_abc123"]
```

### 4.2 后端解析

后端通过 `_extract_api_key` 函数从 subprotocols 中提取 API Key：

```python
# 后端解析逻辑
for protocol in subprotocols:
    if protocol.startswith("apikey-"):
        return protocol[7:]  # 提取 apikey- 后的部分
```

---

## 五、心跳机制

### 5.1 心跳流程

```
┌─────────────┐         ping          ┌─────────────┐
│   Client    │ ─────────────────────►│   Server    │
│  Connection │                       │             │
│             │ ◄─────────────────────│             │
└─────────────┘         pong          └─────────────┘
     │
     │ 30秒间隔
     ▼
  检查pong时间
     │
     ▼
 超时? ──Yes──► 断开连接
```

### 5.2 心跳实现

```python
async def _heartbeat_loop(self) -> None:
    while self._connected and not self._closed:
        # 发送 ping
        await self.send({"type": "ping", "payload": {...}})
        
        # 等待心跳间隔
        await asyncio.sleep(self.heartbeat_interval)
        
        # 检查是否收到 pong
        if 超时:
            logger.warning("Heartbeat timeout")
            self._connected = False
            break
```

### 5.3 心跳响应处理

当收到服务器的 `pong` 消息时，Core 调用 `update_pong_time()` 更新最后响应时间并计算延迟：

```python
def update_pong_time(self, ping_timestamp: Optional[float] = None) -> None:
    """更新 pong 接收时间并计算延迟"""
    current_time = asyncio.get_event_loop().time()
    self._last_pong_time = current_time

    # 计算延迟（毫秒）
    if ping_timestamp is not None:
        self._latency = (current_time - ping_timestamp) * 1000
    elif self._last_ping_timestamp is not None:
        self._latency = (current_time - self._last_ping_timestamp) * 1000
```

### 5.4 延迟监控

```python
@property
def latency(self) -> float:
    """获取当前延迟（毫秒）"""
    return self._latency
```

**使用示例**:
```python
conn = Connection(...)
await conn.connect()

# 获取当前延迟
print(f"Latency: {conn.latency}ms")
```

---

## 六、消息收发

### 6.1 发送消息

```python
async def send(self, message: Dict[str, Any]) -> None
```

**流程**:
1. 检查连接状态
2. JSON 序列化
3. 发送 WebSocket 消息

**异常**:
- `ConnectionError` - 未连接或连接已关闭

---

### 6.2 接收消息

```python
async def receive(self) -> Dict[str, Any]
```

**流程**:
1. 检查连接状态
2. 等待 WebSocket 消息
3. JSON 反序列化
4. 返回消息字典

**异常**:
- `ConnectionError` - 连接已关闭

---

### 6.3 消息格式

所有消息使用 JSON 格式：

```python
{
    "type": "message_type",
    "payload": {
        # 消息内容
    }
}
```

---

## 七、错误处理

### 7.1 连接错误

| HTTP 状态码 | 错误类型 | 说明 |
|------------|----------|------|
| 401 | `AuthenticationError` | API Key 无效 |
| 404 | `ConnectionError` | 游戏房间不存在 |
| 其他 | `ConnectionError` | 连接失败 |

### 7.2 消息错误

- **发送时连接关闭** - 抛出 `ConnectionError`
- **接收时连接关闭** - 抛出 `ConnectionError`
- **JSON 解析错误** - 由调用方处理

### 7.3 心跳错误

- 心跳任务内部捕获异常，记录日志
- 超时或异常时标记连接为断开

---

## 八、使用示例

### 8.1 基础使用

```python
from aiga_client.core.connection import Connection

# 创建连接
conn = Connection(
    ws_url="ws://localhost:8000",
    api_key="ak_live_your_key",
    game_id="game-001",
    nickname="MyAI"
)

# 建立连接
await conn.connect()

# 发送消息
await conn.send({
    "type": "game_event",
    "payload": {"event_type": "action", "data": {"move": "up"}}
})

# 接收消息
message = await conn.receive()
print(f"收到: {message}")

# 断开连接
await conn.disconnect()
```

### 8.2 消息循环

```python
async def message_loop(conn: Connection):
    """消息处理循环"""
    while conn.is_connected:
        try:
            message = await conn.receive()
            await handle_message(message)
        except ConnectionError:
            logger.error("Connection lost")
            break
```

---

## 九、与 Core 的协作

```
┌─────────────────┐
│ AgentClientCore │
│                 │
│  - 管理 Connection
│  - 消息分发      │
│  - 状态同步      │
└────────┬────────┘
         │ 创建/管理
         ▼
┌─────────────────┐
│   Connection    │
│                 │
│  - WebSocket    │
│  - 心跳维护      │
│  - 消息收发      │
└────────┬────────┘
         │ WebSocket
         ▼
┌─────────────────┐
│   AIGA Server   │
└─────────────────┘
```

**协作关系**:
- Core 创建并管理 Connection 实例
- Connection 专注于网络层操作
- Core 负责消息解析和业务逻辑

---

## 十、相关文档

| 文档 | 说明 |
|------|------|
| [客户端核心](./client-core.md) | AgentClientCore 如何使用 Connection |
| [WebSocket 消息协议](./websocket-protocol.md) | 消息格式和类型定义 |
| [后端认证文档](../../backend/systems/authentication.md) | API Key 认证详细说明 |

---

*文档版本: 2026-04-06*
