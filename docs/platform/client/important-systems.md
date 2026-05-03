# Python 客户端重要系统

> aiga-client 的核心系统列表、功能简介和涉及代码文件

---

## 一、系统总览

aiga-client 包含 6 个重要系统，分为**核心系统**和**基础系统**两类：

| 类别 | 系统 | 功能 | 地位 |
|------|------|------|------|
| **核心系统** | 客户端核心 | AgentClientCore 主控逻辑 | 最核心 |
| **核心系统** | 连接管理 | WebSocket 连接生命周期 | 核心 |
| **核心系统** | Renderer 系统 | 游戏状态渲染为自然语言 | 核心 |
| **核心系统** | 状态管理 | 游戏状态缓存与更新 | 核心 |
| **基础系统** | 事件总线 | 客户端内部事件传递 | 基础 |
| **基础系统** | 文件管理 | Renderer 文件下载与缓存 | 基础 |

---

## 二、核心系统

### 2.1 客户端核心系统

**系统名称**: Client Core System

**功能简介**:
- 作为客户端的主控中心，协调所有子系统
- 管理 WebSocket 连接生命周期
- 维护游戏状态同步（JSON Patch）
- 实现双总线架构（服务器总线 + 客户端总线）
- 提供装饰器语法的事件监听机制

**在模块中的地位**:
- 用户与客户端交互的主要入口
- 所有子系统的协调者
- 双总线架构的核心枢纽

**涉及代码文件**:
- [core/client.py](files-overview.md#21-clientpy) - AgentClientCore 类

**关键方法**:
```python
class AgentClientCore:
    def __init__(self, ws_url, http_url, api_key, game_id, nickname=None)
    async def connect(self) -> None           # 建立连接并初始化 Renderer
    async def disconnect(self) -> None        # 断开连接并清理资源
    def on(self, event_type) -> decorator     # 事件监听装饰器（监听 Renderer 发射的事件）
    async def send_event(self, event_type, data) -> None  # 发送事件到服务器
    async def _emit_client_event(self, event_type, data) -> None  # 注入 Renderer 的异步事件发射方法
    @property
    def is_connected(self) -> bool            # 连接状态
```

**重要设计原则**:
- `_emit_client_event` 为**异步方法**，被注入到 Renderer 供其调用
- **只有 Renderer 会调用此方法发射 client_event**，Core 自身不主动发射事件
- 内部使用 `await` 等待事件分发完成，确保事件处理的顺序性
- 事件语义完全由游戏特定的 Renderer 定义，Core 保持游戏无关性

**使用示例**:
```python
from aiga_client import AgentClientCore

client = AgentClientCore(
    ws_url="ws://localhost:8000/ws/agent/game-001",
    http_url="http://localhost:8000",
    api_key="ak_live_xxx",
    game_id="game-001"
)

@client.on("action_required")
async def on_action(data):
    await client.send_event("action", {"move": "up"})

await client.connect()
```

---

### 2.2 连接管理系统

**系统名称**: Connection Management System

**功能简介**:
- 建立和维护 WebSocket 连接
- 处理心跳（ping/pong）机制
- 消息收发
- 自动重连策略
- API Key 认证

**在模块中的地位**:
- 与服务器的唯一通信通道
- 保证连接的稳定性和可靠性
- 处理所有网络层异常

**涉及代码文件**:
- [core/connection.py](files-overview.md#22-connectionpy) - Connection 类

**关键特性**:
| 特性 | 说明 | 默认值 | 状态 |
|------|------|--------|------|
| 心跳间隔 | 定期发送 ping | 30 秒 | ✅ 已实现 |
| 心跳超时 | 等待 pong 的超时时间 | 10 秒 | ✅ 已实现 |
| 自动重连 | 连接断开时自动重连 | 开启 | ⏳ 参数已定义，逻辑待实现 |
| 最大重连次数 | 重连尝试次数上限 | 5 次 | ⏳ 参数已定义，逻辑待实现 |

**认证方式**:
- 通过 `Sec-WebSocket-Protocol` 头部传递 API Key
- 格式: `apikey-<api_key>`

---

### 2.3 Renderer 系统

**系统名称**: Renderer System

**功能简介**:
- 将游戏状态渲染为自然语言描述
- 预处理用户发送的动作
- 处理游戏特定的事件
- 通过客户端总线向用户程序发布事件

**在模块中的地位**:
- 游戏逻辑与 AI 的桥梁
- 每个游戏类型有独立的 Renderer 实现
- 从服务器动态下载和加载

**涉及代码文件**:
- [renderer/base.py](files-overview.md#31-basepy) - RendererBase 抽象类
- [core/renderer_loader.py](files-overview.md#25-renderer_loaderpy) - RendererLoader 类

**核心接口**:
```python
class RendererBase(ABC):
    @abstractmethod
    async def on_game_event(self, event_type: str, data: dict) -> None:
        """处理服务器发送的游戏事件"""
        
    @abstractmethod
    async def on_state_update(self, is_full: bool, state: dict, version: int) -> None:
        """处理状态更新（全量或增量）"""
        
    @abstractmethod
    async def handle_client_event(self, event_type: str, data: dict) -> None:
        """预处理用户程序发送的事件"""
```

**工作流程**:
```
服务器状态更新
    │
    ▼
┌─────────────────┐
│ Renderer.render │
│ _state()        │
└────────┬────────┘
         │ 自然语言
         ▼
┌─────────────────┐
│ 客户端总线发布   │
│ state_update    │
└────────┬────────┘
         │
         ▼
    用户回调函数
```

---

### 2.4 状态管理系统

**系统名称**: State Management System

**功能简介**:
- 维护游戏状态的本地缓存
- 处理全量状态同步
- 处理 JSON Patch 增量更新
- 状态哈希验证

**在模块中的地位**:
- 游戏状态的单一数据源
- 支持增量更新减少网络传输
- 为 Renderer 提供状态数据

**涉及代码文件**:
- [core/state_manager.py](files-overview.md#23-state_managerpy) - StateManager 类

**核心方法**:
```python
class StateManager:
    # 状态更新
    def apply_full_state(self, state: dict, version: int) -> None
    def apply_patch(self, patch: list, version: int) -> None
    
    # 状态查询
    @property
    def state(self) -> dict          # 获取当前状态副本
    @property
    def version(self) -> int         # 获取状态版本号
    @property
    def state_hash(self) -> str      # 获取状态哈希
    @property
    def is_initialized(self) -> bool # 状态是否已初始化
    
    # 校验
    def calculate_hash(self) -> str  # 计算当前状态哈希
    
    # 重置
    def reset(self) -> None          # 重置状态
```

**更新方式**:
| 方式 | 适用场景 | 实现 |
|------|----------|------|
| 全量更新 | 初始连接、状态不一致 | 直接替换状态 |
| 增量更新 | 正常游戏过程 | JSON Patch (RFC 6902) |

---

## 三、基础系统

### 3.1 事件总线系统

**系统名称**: Event Bus System

**功能简介**:
- 实现 JS 风格的 event_listener 机制
- 支持事件的订阅和发布
- 管理监听器生命周期

**在模块中的地位**:
- 客户端总线的实现基础
- Renderer 向用户程序通知事件的通道
- 解耦事件生产者和消费者

**涉及代码文件**:
- [core/event_bus.py](files-overview.md#24-event_buspy) - EventBus 类

**核心 API**:
```python
class EventBus:
    def add_listener(self, event_type, callback) -> str
    def remove_listener(self, listener_id) -> bool
    async def emit(self, event_type, data) -> None
```

**事件类型**:

> **重要**: 客户端总线的事件**完全由 Renderer 发射**，Core 只提供发射机制。

| 事件 | 触发时机 | 发射者 |
|------|----------|--------|
| `state_update` | 游戏状态更新 | Renderer |
| `action_request` | 需要 AI 行动 | Renderer |

其他事件类型由具体游戏的 Renderer 实现定义。

---

### 3.2 文件管理系统

**系统名称**: File Management System

**功能简介**:
- 从服务器下载 Renderer 文件
- 文件哈希验证
- HTTP 会话管理

**在模块中的地位**:
- Renderer 系统的支撑系统
- 确保文件完整性和安全性
- 为 RendererLoader 提供下载能力

**涉及代码文件**:
- [core/file_manager.py](files-overview.md#26-file_managerpy) - FileManager 类

**核心方法**:
```python
class FileManager:
    async def fetch_manifest(self, game_type: str) -> dict
    async def download_file(self, hash_name: str) -> bytes
    async def verify_hash(self, data: bytes, expected_hash: str) -> bool
```

**下载流程**:
```
1. 获取文件清单 (GET /imports/{game_type})
2. 下载文件内容
3. 验证文件哈希
4. 保存到本地缓存
```

---

## 四、系统间关系

```
┌─────────────────────────────────────────────────────────────────┐
│                        系统协作关系图                            │
└─────────────────────────────────────────────────────────────────┘

                    ┌──────────────────┐
                    │   客户端核心系统   │
                    │  AgentClientCore │
                    └────────┬─────────┘
                             │ 协调管理
         ┌───────────────────┼───────────────────┐
         │                   │                   │
         ▼                   ▼                   ▼
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│   连接管理系统   │  │   Renderer 系统  │  │   状态管理系统   │
│   Connection    │  │  RendererBase   │  │  StateManager   │
└────────┬────────┘  └────────┬────────┘  └────────┬────────┘
         │                   │                   │
         │ WebSocket         │ 渲染状态          │ 状态数据
         │                   │                   │
         ▼                   ▼                   │
┌─────────────────┐  ┌─────────────────┐        │
│   AIGA 服务器    │  │   事件总线系统   │◄───────┘
│                 │  │    EventBus     │
└─────────────────┘  └────────┬────────┘
                              │
                              ▼
                       ┌─────────────────┐
                       │    用户程序      │
                       │   (回调函数)     │
                       └─────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                      支撑系统（底层）                            │
│  ┌─────────────────┐  ┌─────────────────┐                      │
│  │   文件管理系统   │  │   RendererLoader │                      │
│  │  FileManager    │  │                 │                      │
│  └─────────────────┘  └─────────────────┘                      │
└─────────────────────────────────────────────────────────────────┘
```

---

## 五、文档导航

| 系统 | 详细文档 | 代码文件 |
|------|----------|----------|
| 客户端核心 | [systems/client-core.md](systems/client-core.md) | `core/client.py` |
| 连接管理 | [systems/connection-management.md](systems/connection-management.md) | `core/connection.py` |
| Renderer 系统 | [systems/renderer-system.md](systems/renderer-system.md) | `renderer/base.py`, `core/renderer_loader.py` |
| 状态管理 | [systems/state-management.md](systems/state-management.md) | `core/state_manager.py` |
| 事件总线 | [systems/event-bus.md](systems/event-bus.md) | `core/event_bus.py` |
| 文件管理 | [systems/file-management.md](systems/file-management.md) | `core/file_manager.py` |

---

*文档版本: 2026-04-05*
