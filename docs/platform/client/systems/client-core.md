# 客户端核心系统

> AgentClientCore 是 Python 客户端的主控中心，实现双总线架构，协调用户程序、Renderer 和服务器之间的消息流

**相关源码**:
- [`AgentClientCore`](../../../python-package/aiga-client/src/aiga_client/core/client.py) - 核心类实现

---

## 一、系统概述

**AgentClientCore** 是 aiga-client 的核心类，作为用户与客户端交互的主要入口。它不负责具体的游戏逻辑处理（由 Renderer 处理），而是专注于：

- 管理 WebSocket 连接生命周期
- 维护游戏状态同步（JSON Patch）
- 实现双总线架构（服务器总线 + 客户端总线）
- 协调用户程序、Renderer 和服务器之间的消息流

### 1.1 设计原则

1. **游戏无关性** - Core 不感知具体游戏逻辑，所有游戏相关处理交给 Renderer
2. **双总线架构** - 分离服务器通信和客户端事件，降低耦合
3. **事件驱动** - 用户程序通过客户端总线接收事件，而非轮询
4. **自动状态同步** - 自动处理全量/增量状态更新

---

## 二、双总线架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        双总线架构                                │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                   服务器总线 (Server Bus)                 │   │
│  │                                                          │   │
│  │   AIGA 服务器 ◄────WebSocket────► AgentClientCore        │   │
│  │       ▲                                    │             │   │
│  │       │ 1. 接收状态更新                      │             │   │
│  │       │ 2. 接收游戏事件                      │             │   │
│  │       │                                    │             │   │
│  │       └────────发送 game_event─────────────┘             │   │
│  │                                                          │   │
│  └──────────────────────────────────────────────────────────┘   │
│                              ▲                                   │
│                              │                                   │
│  ┌───────────────────────────┴───────────────────────────┐       │
│  │                   客户端总线 (Client Bus)              │       │
│  │                                                        │       │
│  │   用户程序 ────send_event────► Core ────► Renderer    │       │
│  │     ▲                                          │       │       │
│  │     │                                          │       │       │
│  │     └────────emit_client_event─────────────────┘       │       │
│  │                                                        │       │
│  └────────────────────────────────────────────────────────┘       │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 2.1 服务器总线

- **职责**: 处理 WebSocket 消息，Core 与 Renderer 之间的交互
- **方向**: 双向（服务器 → Core → Renderer，Renderer → Core → 服务器）
- **消息类型**: state_full, state_delta, game_event, validation_request 等

### 2.2 客户端总线

客户端总线实际上是**用户程序与 Renderer 之间的双向交互通道**：

**下行（Renderer → 用户程序）**:
- Renderer 通过 `emit_client_event()` 向用户程序发布事件
- 用户程序通过 `@client.on()` 监听事件

**上行（用户程序 → Renderer）**:
- 用户程序调用 `send_event()`
- Core 转发给 `Renderer.handle_client_event()`
- Renderer 预处理并决定是否发送到服务器

- **重要设计**: **只有 Renderer 会发射 client_event**，Core 只提供发射机制

---

## 三、类设计

### 3.1 AgentClientCore

```python
class AgentClientCore:
    def __init__(
        self,
        ws_url: str,           # WebSocket 连接地址
        http_url: str,         # HTTP API 地址
        api_key: str,          # API Key 认证
        game_id: str,          # 游戏房间 ID
        nickname: Optional[str] = None  # 玩家昵称
    )
```

### 3.2 核心属性

| 属性 | 类型 | 说明 |
|------|------|------|
| `state` | `Optional[Dict]` | 当前游戏状态（从 StateManager 获取） |
| `state_version` | `int` | 状态版本号 |
| `game_type` | `Optional[str]` | 游戏类型（从服务器 authenticated 消息获取） |
| `player_id` | `Optional[str]` | 玩家 ID（从服务器 authenticated 消息获取） |
| `is_connected` | `bool` | 是否已连接 |
| `latency` | `Optional[float]` | WebSocket 延迟（毫秒） |
| `renderer` | `Optional[RendererBase]` | Renderer 实例（供高级用户访问） |

### 3.3 核心方法

#### 连接管理

```python
async def connect(self) -> None
```
建立 WebSocket 连接并初始化 Renderer。

**流程**:
1. 建立 WebSocket 连接
2. 启动消息处理循环
3. 等待 authenticated 消息获取 player_id 和 game_type
4. 加载并初始化 Renderer（如果 game_type 可用）
5. 注入服务器总线处理函数到 Renderer

**异常**:
- `ConnectionError` - 连接失败或超时

---

```python
async def disconnect(self) -> None
```
断开连接并清理资源。

**清理内容**:
- 取消消息处理任务
- 清理 Renderer
- 断开 WebSocket 连接
- 重置状态管理器
- 清空客户端总线

---

#### 事件监听（客户端总线 API）

```python
def add_event_listener(
    self,
    event_type: str,
    callback: Callable[[Dict[str, Any]], Awaitable[None]]
) -> str
```
在客户端总线注册事件监听器。

**参数**:
- `event_type` - 事件类型，如 `"action_request"`, `"state_update"`
- `callback` - 异步回调函数，接收 event_data

**返回**:
- `listener_id` - 监听器唯一标识，用于移除

---

```python
def remove_event_listener(self, listener_id: str) -> bool
```
移除客户端总线的事件监听器。

---

```python
def on(self, event_type: str)
```
装饰器语法糖，用于注册事件监听器。

**使用示例**:
```python
@client.on("state_update")
async def on_state(data):
    print(f"状态更新: {data}")

@client.on("action_request")
async def on_action(data):
    action = await ai_decide(data)
    await client.send_event("action", action)
```

---

#### 发送事件

```python
async def send_event(self, event_type: str, data: Dict[str, Any]) -> None
```
用户程序发送事件到服务器。

**流程**:
1. 用户程序调用此方法
2. Core 转发给 `Renderer.handle_client_event`
3. Renderer 预处理并决定是否发送到服务器
4. Renderer 调用注入的 `_send_game_event` 发送

**异常**:
- `RuntimeError` - Renderer 未初始化
- `ConnectionError` - 未连接

---

## 四、使用流程

### 4.1 完整使用示例

```python
import asyncio
from aiga_client import AgentClientCore

async def main():
    # 1. 创建客户端
    client = AgentClientCore(
        ws_url="ws://localhost:8000/ws/agent/game-001",
        http_url="http://localhost:8000",
        api_key="ak_live_your_api_key_here",
        game_id="game-001",
        nickname="MyAI"
    )
    
    # 2. 注册事件监听器
    @client.on("action_request")
    async def on_action_request(data):
        """当需要 AI 行动时触发"""
        print(f"需要动作: {data}")
        
        # AI 决策逻辑
        action = await decide_action(client.state, data)
        
        # 发送动作到服务器
        await client.send_event("action", action)
    
    @client.on("state_update")
    async def on_state_update(data):
        """当游戏状态更新时触发"""
        print(f"状态更新: {data}")
    
    # 3. 连接服务器
    await client.connect()
    print(f"已连接，玩家 ID: {client.player_id}, 游戏类型: {client.game_type}")
    
    # 4. 运行游戏循环
    try:
        while client.is_connected:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        # 5. 断开连接
        await client.disconnect()

async def decide_action(state, request_data):
    """AI 决策逻辑"""
    # 根据当前状态和请求数据决定动作
    return {"move": "up"}

if __name__ == "__main__":
    asyncio.run(main())
```

### 4.2 流程图

```
┌─────────────┐
│  创建客户端  │
│ AgentClient │
│   Core()    │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ 注册事件监听 │◄──── @client.on("action_request")
│ add_event_  │      @client.on("state_update")
│  listener() │
└──────┬──────┘
       │
       ▼
┌─────────────┐     ┌─────────────┐
│  连接服务器  │────►│  等待认证   │
│   connect() │     │ authenticated
└──────┬──────┘     └──────┬──────┘
       │                   │
       │                   ▼
       │            ┌─────────────┐
       │            │  获取 player│
       │            │  _id, game_  │
       │            │    type     │
       │            └──────┬──────┘
       │                   │
       ▼                   ▼
┌─────────────┐     ┌─────────────┐
│ 加载 Renderer│◄────│  初始化完成  │
│ initialize()│     │             │
└──────┬──────┘     └─────────────┘
       │
       ▼
┌─────────────┐
│  游戏主循环  │◄──── 接收/处理事件
│ while loop  │      发送动作
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  断开连接   │
│ disconnect()│
└─────────────┘
```

---

## 五、回调机制

### 5.1 事件流向

```
服务器发送消息
    │
    ▼
┌─────────────────┐
│  _message_loop  │
│  (接收消息)      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  _handle_message │
│  (消息分发)      │
└────────┬────────┘
         │
    ┌────┴────┬────────────┐
    │         │            │
    ▼         ▼            ▼
state_full  game_event  validation_
state_delta              request
    │         │            │
    ▼         ▼            ▼
┌─────────┐  Renderer    发送响应
│StateManager│    │
│状态同步  │    │
└────┬────┘    │
     │         │
     ▼         ▼
  Renderer  emit_client_event()
     │            │
     └────────────┤
                  ▼
         ┌─────────────────┐
         │   EventBus      │
         │  (客户端总线)    │
         └────────┬────────┘
                  │
                  ▼
             用户回调函数
```

**重要**: state_full 和 state_delta 消息先通过 StateManager 进行状态同步，然后再通知 Renderer。

### 5.2 Renderer 回调注入

Core 通过 `set_server_bus_handlers` 向 Renderer 注入两个回调函数：

```python
self._renderer.set_server_bus_handlers(
    emit_client_event=self._emit_client_event,  # 向客户端总线发射事件
    send_game_event=self._send_game_event       # 向服务器发送 game_event
)
```

**emit_client_event**:
- 类型: `async (event_type: str, data: Dict) -> None`
- 用途: Renderer 通知用户程序游戏状态变化
- 示例: 当轮到 AI 行动时，Renderer 发射 `"action_request"` 事件

**send_game_event**:
- 类型: `async (event_type: str, data: Dict) -> None`
- 用途: Renderer 发送游戏事件到服务器
- 示例: 用户程序调用 `send_event`，经 Renderer 预处理后发送到服务器

---

## 六、消息处理

### 6.1 支持的消息类型

Core 在 `_handle_message` 中处理以下服务端消息：

| 消息类型 | 处理逻辑 |
|----------|----------|
| `system_event` | 处理系统事件（如 authenticated） |
| `state_full` | 全量状态更新，通知 Renderer |
| `state_delta` | 增量状态更新（JSON Patch），通知 Renderer |
| `game_event` | 转发给 Renderer.on_game_event |
| `validation_request` | 计算状态哈希并响应 |
| `pong` | 更新心跳时间 |
| `error` | 记录错误日志 |

### 6.2 消息格式

所有消息遵循统一格式：
```python
{
    "type": "message_type",      # 消息类型
    "payload": {                 # 消息载荷
        # 具体字段取决于消息类型
    }
}
```

详见 [WebSocket 消息协议](./websocket-protocol.md) 文档。

---

## 七、错误处理

### 7.1 连接错误

```python
try:
    await client.connect()
except ConnectionError as e:
    print(f"连接失败: {e}")
```

### 7.2 发送错误

```python
try:
    await client.send_event("action", action_data)
except ConnectionError:
    print("未连接到服务器")
except RuntimeError:
    print("Renderer 未初始化")
```

### 7.3 消息处理错误

Core 在 `_message_loop` 中捕获并记录消息处理异常，不会因此断开连接。

---

## 八、相关文档

| 文档 | 说明 |
|------|------|
| [连接管理](./connection-management.md) | WebSocket 连接详细说明 |
| [WebSocket 消息协议](./websocket-protocol.md) | 消息格式和处理流程 |
| [Renderer 系统](./renderer-system.md) | Renderer 设计和实现 |
| [状态管理](./state-management.md) | 游戏状态同步机制 |
| [事件总线](./event-bus.md) | 客户端总线实现细节 |

---

*文档版本: 2026-04-06*
