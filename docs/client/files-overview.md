# Python 客户端文件概览

> aiga-client 包的所有代码文件目录、功能说明和文件间引用关系

---

## 一、目录结构总览

```
python-package/aiga-client/src/aiga_client/
├── __init__.py              # 包入口，导出主要类
├── __version__.py           # 版本信息
├── exceptions.py            # 异常定义
├── core/                    # 核心模块
│   ├── __init__.py
│   ├── client.py            # AgentClientCore 主类
│   ├── connection.py        # WebSocket 连接管理
│   ├── state_manager.py     # 游戏状态管理
│   ├── event_bus.py         # 事件总线
│   ├── renderer_loader.py   # Renderer 加载器
│   └── file_manager.py      # 文件管理
└── renderer/                # Renderer 模块
    ├── __init__.py
    └── base.py              # Renderer 基类
```

---

## 二、Core 模块文件

### 2.1 client.py

**路径**: `core/client.py`

**功能**: AgentClientCore 主类，客户端的入口和协调中心

**主要职责**:
- 管理 WebSocket 连接生命周期
- 维护游戏状态同步（JSON Patch）
- 管理双总线架构（服务器总线 + 客户端总线）
- 协调用户程序、Renderer 和服务器之间的消息流

**关键类**:
```python
class AgentClientCore:
    def __init__(self, ws_url, http_url, api_key, game_id, nickname=None)
    async def connect(self) -> None           # 建立连接
    async def disconnect(self) -> None        # 断开连接
    def on(self, event_type) -> decorator     # 事件监听装饰器（监听 Renderer 发射的事件）
    async def send_event(self, event_type, data) -> None  # 发送事件到服务器
    async def _emit_client_event(self, event_type, data) -> None  # 注入到 Renderer 的异步事件发射方法
```

**重要设计**: `_emit_client_event` 方法被注入到 Renderer，**只有 Renderer 会调用此方法发射 client_event**，Core 自身不主动发射事件。该方法为异步方法，内部使用 `await` 等待事件分发完成。

**依赖**:
- `connection.Connection` - WebSocket 连接
- `state_manager.StateManager` - 状态管理
- `event_bus.EventBus` - 客户端事件总线
- `renderer_loader.RendererLoader` - Renderer 加载

---

### 2.2 connection.py

**路径**: `core/connection.py`

**功能**: WebSocket 连接管理器

**主要职责**:
- 建立和维护 WebSocket 连接
- 处理心跳（ping/pong）
- 消息收发
- 自动重连

**关键类**:
```python
class Connection:
    def __init__(self, ws_url, api_key, game_id, nickname=None, ...)
    async def connect(self) -> None           # 建立连接
    async def disconnect(self) -> None        # 断开连接
    async def send(self, message: dict) -> None   # 发送消息
    async def receive(self) -> Optional[dict]     # 接收消息
```

**依赖**: `websockets` 库

---

### 2.3 state_manager.py

**路径**: `core/state_manager.py`

**功能**: 游戏状态管理器

**主要职责**:
- 维护游戏状态
- 处理全量同步和 JSON Patch 增量更新
- 状态哈希验证

**关键类**:
```python
class StateManager:
    def __init__(self)
    def apply_full_state(self, state, version) -> None   # 全量更新
    def apply_patch(self, patch, version) -> None        # 增量更新
    def get_state(self) -> dict                          # 获取当前状态
    def calculate_hash(self) -> str                      # 计算状态哈希
```

**依赖**: `jsonpatch` 库

---

### 2.4 event_bus.py

**路径**: `core/event_bus.py`

**功能**: 事件总线，实现 JS 风格的 event_listener 机制

**主要职责**:
- 事件订阅和发布
- 监听器管理

**关键类**:
```python
class EventBus:
    def __init__(self)
    def add_listener(self, event_type, callback) -> str   # 添加监听
    def remove_listener(self, listener_id) -> bool        # 移除监听
    async def emit(self, event_type, data) -> None        # 发布事件
```

**数据类**:
```python
@dataclass
class EventListener:
    listener_id: str
    event_type: str
    callback: Callable
```

---

### 2.5 renderer_loader.py

**路径**: `core/renderer_loader.py`

**功能**: Renderer 动态加载器

**主要职责**:
- 从服务器获取文件清单
- 下载 renderer 文件到本地缓存
- 使用标准 import 机制加载模块
- 版本检查和自动更新
- 缓存管理

**关键类**:
```python
class RendererLoader:
    AIGA_DIR = ".aiga"
    RENDERER_DIR = "renderer"
    CACHE_FILE = "cache.json"
    
    def __init__(self, http_url, base_dir=None)
    async def load(self, game_type: str) -> Type[RendererBase]  # 加载 Renderer
    def _load_cache(self) -> dict          # 加载缓存元数据
    def _save_cache(self) -> None          # 保存缓存元数据
```

**存储结构**:
```
.aiga/
├── cache.json              # 元信息数据库
└── renderer/
    ├── buckshot/           # 游戏包目录
    │   ├── __init__.py
    │   └── renderer.py
    └── chess/
        ├── __init__.py
        └── renderer.py
```

**依赖**: `file_manager.FileManager`

---

### 2.6 file_manager.py

**路径**: `core/file_manager.py`

**功能**: 文件管理器

**主要职责**:
- 从服务器下载文件
- 哈希验证

**关键类**:
```python
class FileManager:
    def __init__(self, http_url: str)
    async def fetch_manifest(self, game_type: str) -> dict   # 获取清单
    async def download_file(self, hash_name: str) -> bytes   # 下载文件
    async def verify_hash(self, data: bytes, expected_hash: str) -> bool
```

**依赖**: `aiohttp` 库

---

## 三、Renderer 模块文件

### 3.1 base.py

**路径**: `renderer/base.py`

**功能**: Renderer 基类，定义渲染器接口

**主要职责**:
- 处理服务器总线的事件
- 预处理用户程序发送的事件
- 向客户端总线发布事件

**关键类**:
```python
class RendererBase(ABC):
    def __init__(self, core: AgentClientCore)
    
    # 由 Core 注入的回调
    def set_server_bus_handlers(self, emit_client_event, send_game_event)
    
    # 子类必须实现
    @abstractmethod
    async def on_game_event(self, event_type: str, data: dict) -> None
    
    @abstractmethod
    async def on_state_update(self, state: dict, render_result: str) -> None
    
    @abstractmethod
    def render_state(self, state: dict) -> str
    
    @abstractmethod
    def preprocess_action(self, action: dict) -> dict
```

**设计原则**:
- 每个游戏类型对应一个 Renderer 实现
- 通过注入的回调函数与 Core 交互
- 不直接操作网络连接

---

## 四、其他文件

### 4.1 exceptions.py

**路径**: `exceptions.py`

**功能**: 异常定义模块

**异常类层次**:
```
AIGAClientError (基类)
├── ConnectionError      # 连接错误
├── AuthenticationError  # 认证错误
├── StateSyncError       # 状态同步错误
├── RendererLoadError    # Renderer 加载错误
└── FileDownloadError    # 文件下载错误
```

---

### 4.2 __version__.py

**路径**: `__version__.py`

**功能**: 版本信息

**导出变量**:
```python
__version__ = "0.1.0"
__author__ = "..."
__email__ = "..."
__license__ = "..."
```

---

### 4.3 __init__.py

**路径**: `__init__.py`

**功能**: 包入口，导出主要类

**导出内容**:
```python
from aiga_client.core.client import AgentClientCore
from aiga_client.renderer.base import RendererBase
from aiga_client.exceptions import (
    AIGAClientError,
    ConnectionError,
    AuthenticationError,
    StateSyncError,
    RendererLoadError,
    FileDownloadError,
)
```

---

## 五、文件引用关系

```
┌─────────────────────────────────────────────────────────────────┐
│                         文件引用关系图                            │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────┐
│   __init__.py   │◄──── 用户入口
└────────┬────────┘
         │ 导出
         ▼
┌─────────────────┐     ┌─────────────────┐
│  client.py      │◄────│ connection.py   │
│  (AgentClient   │     │  (WebSocket)    │
│   Core)         │     └─────────────────┘
└────────┬────────┘
         │
    ┌────┼────┬────────┬────────┐
    │    │    │        │        │
    ▼    ▼    ▼        ▼        ▼
┌──────┐┌──────┐┌──────────┐┌──────────┐┌──────────┐
│state_││event_││ renderer_││  base.py ││   file_  │
│manager││ bus  ││ loader   ││(Renderer ││ manager  │
│       ││      ││          ││  Base)   ││          │
└───────┘└──────┘└──────────┘└──────────┘└──────────┘
    ▲                                    ▲
    │                                    │
    └──────────────┬─────────────────────┘
                   │
                   ▼
            ┌─────────────┐
            │ exceptions  │
            │  (所有模块)  │
            └─────────────┘
```

---

## 六、依赖关系表

| 文件 | 依赖的文件/库 |
|------|--------------|
| `client.py` | `connection`, `state_manager`, `event_bus`, `renderer_loader`, `base` |
| `connection.py` | `websockets`, `exceptions` |
| `state_manager.py` | `jsonpatch`, `exceptions` |
| `event_bus.py` | 无外部依赖 |
| `renderer_loader.py` | `file_manager`, `exceptions` |
| `file_manager.py` | `aiohttp`, `exceptions` |
| `base.py` | `client` (TYPE_CHECKING) |
| `exceptions.py` | 无依赖 |

---

*文档版本: 2026-04-05*
