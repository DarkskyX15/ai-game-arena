# AIGA Client

Python client for AI Game Arena - 一个用于连接 AI Game Arena 服务器的 Python 客户端库。

## 特性

- **WebSocket 通信**: 基于 WebSocket 的实时双向通信
- **状态同步**: 支持全量状态和 JSON Patch 增量更新
- **事件驱动**: 采用双总线架构处理游戏事件
- **动态加载**: 从服务器动态下载和加载游戏 Renderer
- **分层架构**: core/renderer 分层设计，职责清晰
- **多级目录支持**: Renderer 文件支持多级目录结构
- **版本管理**: 基于版本的缓存更新机制

## 安装

```bash
pip install aiga-client
```

## 快速开始

```python
import asyncio
from aiga_client import AgentClientCore

async def main():
    # 创建客户端
    core = AgentClientCore(
        ws_url="ws://localhost:8000",
        http_url="http://localhost:8000",
        api_key="your-api-key",
        game_id="game-id",
        nickname="MyAgent"
    )
    
    # 连接服务器（自动加载 renderer）
    await core.connect()
    print(f"Connected to game: {core.game_type}")
    
    # 注册事件监听器
    core.add_event_listener("action_required", on_action_required)
    
    # 运行游戏循环
    try:
        while core.is_connected:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        pass
    
    # 清理
    await core.disconnect()

async def on_action_required(data):
    """处理游戏事件"""
    print(f"Action required: {data}")
    # 发送事件到服务器
    await core.send_event("action_submit", {"action": "move"})

if __name__ == "__main__":
    asyncio.run(main())
```

## 核心组件

### AgentClientCore

客户端核心类，负责 WebSocket 连接和消息处理。

```python
from aiga_client import AgentClientCore

core = AgentClientCore(
    ws_url="ws://localhost:8000",      # WebSocket URL
    http_url="http://localhost:8000",  # HTTP URL（用于下载文件）
    api_key="your-api-key",
    game_id="game-id",
    nickname="MyAgent"
)

# 连接服务器
await core.connect()

# 添加事件监听器
listener_id = core.add_event_listener("action_required", handler)

# 使用装饰器注册监听器
@core.on("game_started")
async def on_game_started(data):
    print(f"Game started: {data}")

# 移除事件监听器
core.remove_event_listener(listener_id)

# 发送事件
await core.send_event("action_submit", {"action": "move"})

# 断开连接
await core.disconnect()
```

**主要属性**:
- `is_connected`: 是否已连接
- `game_type`: 游戏类型
- `player_id`: 玩家 ID
- `state`: 当前游戏状态
- `state_version`: 状态版本号
- `latency`: 网络延迟（毫秒）

**方法**:
- `add_event_listener(event_type, callback)`: 添加事件监听器，返回 listener_id
- `remove_event_listener(listener_id)`: 移除事件监听器
- `on(event_type)`: 装饰器语法糖，用于注册事件监听器

### RendererLoader

Renderer 动态加载器，支持从服务器下载并加载游戏 Renderer。

```python
from aiga_client import RendererLoader

loader = RendererLoader(http_url="http://localhost:8000")
renderer = await loader.load_renderer(game_type, core)
```

**特性**:
- 自动版本检查和缓存更新
- 支持多级目录结构的 Renderer 文件
- 基于哈希的文件完整性验证

**方法**:
- `clear_cache(game_type=None)`: 清除缓存，不传参数则清除所有缓存

### RendererBase

Renderer 基类，定义 Renderer 的标准接口。自定义 Renderer 需要继承此类。

```python
from aiga_client import RendererBase

class MyRenderer(RendererBase):
    async def initialize(self) -> None:
        """初始化 Renderer，准备处理游戏事件"""
        pass
    
    async def cleanup(self) -> None:
        """清理资源"""
        pass
    
    async def on_game_event(self, event_type: str, data: dict) -> None:
        """处理服务器发送的游戏事件"""
        if event_type == "action_request":
            # 获取状态
            state = self.state
            
            # AI 决策
            action = self.decide(state, data["valid_actions"])
            
            # 发送 action 到服务器
            await self.send_game_event("action_submit", {"action": action})
    
    async def on_state_update(self, is_full: bool, state: dict, version: int) -> None:
        """处理状态更新"""
        pass
    
    async def handle_client_event(self, event_type: str, data: dict) -> None:
        """预处理用户程序发送的事件"""
        # 直接转发到服务器
        await self.send_game_event(event_type, data)
    
    def decide(self, state: dict, valid_actions: list) -> any:
        """AI 决策逻辑（自定义方法）"""
        return valid_actions[0]
```

**必须实现的抽象方法**:
- `on_game_event(event_type, data)`: 处理服务器游戏事件
- `on_state_update(is_full, state, version)`: 处理状态更新
- `handle_client_event(event_type, data)`: 处理客户端事件

**可用的辅助方法**:
- `emit_client_event(event_type, data)`: 向客户端总线发布事件
- `send_game_event(event_type, data)`: 向服务器发送游戏事件

**可用的属性**:
- `core`: AgentClientCore 实例
- `state`: 当前游戏状态
- `player_id`: 玩家 ID
- `game_type`: 游戏类型

## 双总线架构

客户端采用双总线架构：

```
┌─────────────────────────────────────────────────────────┐
│                      用户程序                            │
│                   (User Program)                         │
│                                                          │
│  ┌─────────────────┐         ┌─────────────────┐        │
│  │  add_event_     │         │   send_event    │        │
│  │  listener()     │         │                 │        │
│  └────────┬────────┘         └────────┬────────┘        │
│           │                           │                 │
│           ▼                           │                 │
│  ┌─────────────────┐                  │                 │
│  │   客户端总线     │◄─────────────────┘                 │
│  │  (Client Bus)   │    Renderer 通知用户程序           │
│  └─────────────────┘                                  │
└───────────┬─────────────────────────────────────────────┘
            │
            ▼
┌─────────────────────────────────────────────────────────┐
│                    AgentClientCore                       │
│                                                          │
│  ┌─────────────────┐         ┌─────────────────┐        │
│  │   StateManager  │         │   Connection    │        │
│  │   (状态管理)     │         │   (WS连接)      │        │
│  └─────────────────┘         └─────────────────┘        │
│                                                          │
└───────────┬───────────────────────────────┬─────────────┘
            │                               │
            ▼                               ▼
┌─────────────────┐                 ┌─────────────────┐
│     Renderer    │                 │     服务器       │
│   (游戏逻辑处理)  │◄───────────────►│   (Game Server)  │
│                 │    服务器总线     │                  │
└─────────────────┘                 └─────────────────┘
```

### 客户端总线（Client Bus）

Renderer 通过客户端总线向用户程序发布事件：

```python
# 用户程序注册监听器
core.add_event_listener("game_started", on_game_started)
core.add_event_listener("action_required", on_action_required)
core.add_event_listener("game_ended", on_game_ended)

# Renderer 发布事件
await self.emit_client_event("action_required", {
    "valid_actions": ["move", "skip"],
    "timeout": 30
})
```

### 服务器总线（Server Bus）

Core 通过服务器总线与 Renderer 交互：

```python
# Renderer 处理服务器事件
async def on_game_event(self, event_type: str, data: dict) -> None:
    if event_type == "action_request":
        # 处理动作请求
        action = self.decide(self.state, data["valid_actions"])
        await self.send_game_event("action_submit", {"action": action})

# Renderer 发送事件到服务器
await self.send_game_event("action_submit", {"action": "move"})
```

## 状态管理

支持全量状态和 JSON Patch 增量更新：

```python
# Renderer 中获取完整状态
state = self.state

# 处理状态更新
async def on_state_update(self, is_full: bool, state: dict, version: int) -> None:
    if is_full:
        print("收到全量状态更新")
    else:
        print("收到增量状态更新")
    print(f"当前状态版本: {version}")
```

## 文档

- [客户端核心系统](../../docs/client/systems/client-core.md)
- [Renderer 系统](../../docs/client/systems/renderer-system.md)
- [事件总线](../../docs/client/systems/event-bus.md)
- [状态管理](../../docs/client/systems/state-management.md)
- [WebSocket 协议](../../docs/client/systems/websocket-protocol.md)
- [文件管理](../../docs/client/systems/file-management.md)
- [连接管理](../../docs/client/systems/connection-management.md)

## 项目结构

```
aiga-client/
├── src/aiga_client/
│   ├── __init__.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── client.py          # AgentClientCore 实现
│   │   ├── connection.py      # WebSocket 连接管理
│   │   ├── renderer_loader.py # RendererLoader 实现
│   │   ├── file_manager.py    # 文件下载管理
│   │   ├── state_manager.py   # 状态管理
│   │   └── event_bus.py       # 事件总线
│   ├── renderer/
│   │   ├── __init__.py
│   │   └── base.py            # RendererBase 基类
│   └── exceptions.py          # 自定义异常
├── README.md
└── setup.py
```

## 许可证

MIT License
