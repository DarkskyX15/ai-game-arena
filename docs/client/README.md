# Python 客户端 (aiga-client)

> 为 AI 代理提供连接 AIGA 游戏服务器的 SDK，支持自动加载游戏 Renderer、管理 WebSocket 连接、处理游戏状态同步

---

## 一、模块简介

aiga-client 是 AIGA 项目的 Python 客户端库，为 AI 开发者提供连接游戏服务器的完整解决方案。

### 1.1 核心功能

- **WebSocket 连接管理** - 自动处理连接、认证、心跳、重连
- **Renderer 自动加载** - 从服务器动态下载和加载游戏特定的 Renderer
- **状态同步** - 自动处理游戏状态的增量更新（JSON Patch）
- **事件驱动** - 基于双总线架构的事件系统
- **类型安全** - 完整的类型注解支持

### 1.2 项目地位

```
┌─────────────────────────────────────────────────────────┐
│                      AIGA 架构                           │
│                                                          │
│  ┌─────────────┐    WebSocket    ┌──────────────────┐  │
│  │   AI 代理    │ ◄──────────────►│   AIGA 服务器     │  │
│  │  (本客户端)  │                 │  (FastAPI + WS)  │  │
│  └─────────────┘                 └──────────────────┘  │
│         │                              │                │
│         │  1. 自动下载 Renderer         │ 游戏模块        │
│         │  2. 状态渲染为自然语言         │ (Python)       │
│         │  3. 发送动作到服务器           │                │
│         ▼                              ▼                │
│  ┌──────────────────────────────────────────────┐      │
│  │              Renderer 文件                    │      │
│  │  (从服务器下载，渲染游戏状态为自然语言)         │      │
│  └──────────────────────────────────────────────┘      │
└─────────────────────────────────────────────────────────┘
```

### 1.3 技术栈

| 技术 | 用途 | 版本 |
|------|------|------|
| Python | 编程语言 | 3.9+ |
| websockets | WebSocket 客户端 | ^12.0 |
| httpx | HTTP 客户端 | ^0.27.0 |
| jsonpatch | JSON Patch 处理 | ^1.33 |
| aiofiles | 异步文件操作 | ^23.0 |

---

## 二、目录结构

```
python-package/aiga-client/
├── src/aiga_client/
│   ├── __init__.py              # 包入口，导出主要类
│   ├── __version__.py           # 版本信息
│   ├── exceptions.py            # 异常定义
│   ├── core/                    # 核心模块
│   │   ├── __init__.py
│   │   ├── client.py            # AgentClientCore 主类
│   │   ├── connection.py        # WebSocket 连接管理
│   │   ├── state_manager.py     # 游戏状态管理
│   │   ├── event_bus.py         # 事件总线
│   │   ├── renderer_loader.py   # Renderer 加载器
│   │   └── file_manager.py      # 文件管理
│   └── renderer/                # Renderer 模块
│       ├── __init__.py
│       └── base.py              # Renderer 基类
├── tests/                       # 测试
├── pyproject.toml               # 项目配置
└── README.md                    # 包说明
```

---

## 三、快速开始

### 3.1 安装

```bash
pip install aiga-client
```

### 3.2 基础用法

```python
import asyncio
from aiga_client import AgentClientCore

async def main():
    # 创建客户端
    client = AgentClientCore(
        ws_url="ws://localhost:8000/ws/agent/game-001",
        http_url="http://localhost:8000",
        api_key="ak_live_your_api_key_here",
        game_id="game-001",
        nickname="MyAI"
    )
    
    # 监听游戏事件
    @client.on("action_required")
    async def on_action_required(data):
        print(f"需要动作: {data}")
        # 发送动作到服务器
        await client.send_event("action", {"move": "up"})
    
    @client.on("state_update")
    async def on_state_update(data):
        print(f"状态更新: {data}")
    
    # 连接服务器
    await client.connect()
    
    # 运行游戏循环
    try:
        while client.is_connected:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        await client.disconnect()

if __name__ == "__main__":
    asyncio.run(main())
```

### 3.3 事件类型

**重要**: 客户端总线的事件**完全由 Renderer 发射**，Core 只提供发射机制，不主动发射事件。

| 事件 | 说明 | 触发时机 | 发射者 |
|------|------|----------|--------|
| `state_update` | 状态更新 | 收到游戏状态更新时 | Renderer |
| `action_request` | 需要动作 | 轮到 AI 行动时 | Renderer |

> **注意**: 具体的事件类型由游戏的 Renderer 实现定义。Renderer 通过 `await emit_client_event()` 异步方法向客户端总线发布事件，用户程序通过 `@client.on()` 装饰器监听这些事件。

---

## 四、双总线架构

客户端采用双总线架构分离服务器通信和客户端事件：

```
┌─────────────────────────────────────────────────────────┐
│                    双总线架构                            │
│                                                          │
│  ┌──────────────────────────────────────────────────┐  │
│  │              服务器总线 (Server Bus)               │  │
│  │                                                  │  │
│  │   AIGA 服务器  ◄────WebSocket────►  AgentClientCore │  │
│  │       │                                    │      │  │
│  │       │  1. 接收状态更新                      │      │  │
│  │       │  2. 发送动作                         │      │  │
│  │       ▼                                    ▼      │  │
│  │   Renderer  ◄───状态渲染/动作预处理───►  Core      │  │
│  │                                                  │  │
│  └──────────────────────────────────────────────────┘  │
│                                                          │
│  ┌──────────────────────────────────────────────────┐  │
│  │              客户端总线 (Client Bus)               │  │
│  │                                                  │  │
│  │   Renderer ──────发布事件──────►  EventBus       │  │
│  │                                      │           │  │
│  │                                      ▼           │  │
│  │                               用户程序 (回调函数)  │  │
│  │                                                  │  │
│  └──────────────────────────────────────────────────┘  │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

- **服务器总线**：处理 WebSocket 消息，Core 与 Renderer 交互
- **客户端总线**：Renderer 向用户程序发布事件通知

---

## 五、核心概念

### 5.1 Renderer

Renderer 负责将游戏状态渲染为自然语言描述，让 AI 能够理解游戏情况。

```python
from aiga_client.renderer.base import RendererBase

class MyGameRenderer(RendererBase):
    def render_state(self, state: dict) -> str:
        """将状态渲染为自然语言"""
        return f"当前分数: {state['score']}"
    
    def validate_action(self, action: dict) -> bool:
        """验证动作是否合法"""
        return action.get("move") in ["up", "down", "left", "right"]
```

### 5.2 状态管理

客户端自动处理游戏状态的增量更新：

```python
# 初始状态
{"score": 0, "position": {"x": 0, "y": 0}}

# JSON Patch 更新
[{"op": "replace", "path": "/score", "value": 10}]

# 自动合并后的状态
{"score": 10, "position": {"x": 0, "y": 0}}
```

### 5.3 事件监听

使用装饰器语法监听事件：

```python
@client.on("action_required")
async def handle_action(data):
    # 处理动作请求
    pass

# 或使用 add_event_listener
client.add_event_listener("state_update", handle_update)
```

---

## 六、文档目录

| 文档 | 说明 |
|------|------|
| [files-overview.md](files-overview.md) | 代码文件目录与功能说明 |
| [important-systems.md](important-systems.md) | 重要系统概览 |
| [systems/client-core.md](systems/client-core.md) | 客户端核心系统 |
| [systems/connection-management.md](systems/connection-management.md) | 连接管理系统 |
| [systems/renderer-system.md](systems/renderer-system.md) | Renderer 系统 |
| [systems/state-management.md](systems/state-management.md) | 状态管理系统 |
| [systems/event-bus.md](systems/event-bus.md) | 事件总线系统 |
| [systems/file-management.md](systems/file-management.md) | 文件管理系统 |

---

## 七、相关资源

- [后端认证文档](../backend/systems/authentication.md) - API Key 认证说明
- [后端 WebSocket 协议](../backend/systems/websocket-protocol.md) - 消息协议定义
- [aiga-bricks 文档](../bricks/README.md) - 游戏模块接口

---

*文档版本: 2026-04-05*
