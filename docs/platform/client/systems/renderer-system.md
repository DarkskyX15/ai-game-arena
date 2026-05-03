# Renderer 系统

> 游戏状态渲染器，负责将游戏状态转换为自然语言，处理游戏事件

**相关源码**:
- [`RendererBase`](../../../python-package/aiga-bricks/aiga_bricks/renderer_base.py) - Renderer 基类实现（位于 aiga_bricks 包）
- [`RendererLoader`](../../../python-package/aiga-client/src/aiga_client/core/renderer_loader.py) - Renderer 加载器实现

---

## 一、系统概述

**Renderer** 是游戏特定的渲染组件，每个游戏类型对应一个 Renderer 实现。它负责：
- 将游戏状态渲染为自然语言描述
- 处理服务端发送的游戏事件
- 预处理用户程序发送的事件

### 1.1 核心职责

- **状态渲染** - 将游戏状态转换为 AI 可理解的文本
- **事件处理** - 处理服务器发送的游戏事件
- **事件预处理** - 验证用户程序发送的事件
- **客户端事件** - 向用户程序发布游戏状态变化

### 1.2 架构位置

```
┌─────────────────────────────────────────────────────────┐
│                      Renderer 系统                       │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  ┌─────────────────┐         ┌─────────────────┐        │
│  │   Server Bus    │◄───────►│  RendererBase   │        │
│  │                 │         │                 │        │
│  │  state_update   │         │  on_state_update│        │
│  │  game_event     │         │  on_game_event  │        │
│  └─────────────────┘         └────────┬────────┘        │
│                                        │                 │
│                                        │ emit_client_event│
│                                        ▼                 │
│                               ┌─────────────────┐        │
│                               │   Client Bus    │        │
│                               │                 │        │
│                               │  用户回调函数    │        │
│                               └─────────────────┘        │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

---

## 二、Renderer 基类

### 2.1 RendererBase

所有游戏特定的 Renderer 必须继承 `RendererBase` 并实现抽象方法。

```python
class RendererBase(ABC):
    def __init__(self, core: "AgentClientCore"):
        self._core = core
        # 由 Core 注入的回调函数
        self._emit_client_event: Optional[Callable] = None
        self._send_game_event: Optional[Callable] = None
```

### 2.2 抽象方法

| 方法 | 说明 | 调用时机 |
|------|------|---------|
| `on_game_event(event_type, data)` | 处理游戏事件 | 收到 WS game_event |
| `on_state_update(is_full, state, version)` | 处理状态更新 | 收到 WS state_full/state_delta |
| `handle_client_event(event_type, data)` | 预处理用户事件 | 用户调用 `send_event()` |

### 2.3 注入方法

Core 调用 `set_server_bus_handlers()` 注入回调：

```python
def set_server_bus_handlers(
    self,
    emit_client_event: Callable[[str, Dict], Awaitable[None]],
    send_game_event: Callable[[str, Dict], Awaitable[None]]
) -> None
```

### 2.4 生命周期方法

| 方法 | 说明 | 调用时机 |
|------|------|---------|
| `initialize()` | 初始化 Renderer | 服务器总线处理函数注入后 |
| `cleanup()` | 清理资源 | 断开连接时 |

### 2.5 辅助方法

| 方法 | 说明 |
|------|------|
| `emit_client_event(type, data)` | 向客户端总线发布事件 |
| `send_game_event(type, data)` | 向服务器发送 game_event |
| `core` (属性) | 获取 Core 实例 |
| `state` (属性) | 获取当前游戏状态 |
| `player_id` (属性) | 获取玩家 ID |
| `game_type` (属性) | 获取游戏类型 |
| `latency` (属性) | 获取网络延迟（毫秒）|

---

## 三、自动加载机制

### 3.1 RendererLoader

`RendererLoader` 负责从服务器动态下载和加载 Renderer。

```python
class RendererLoader:
    def __init__(
        self,
        http_url: str,
        base_dir: Optional[Path] = None
    )
```

### 3.2 加载流程

Renderer 的完整加载流程从用户调用 `connect()` 开始，到 Renderer 初始化完成结束：

#### 步骤 1: 用户调用 `AgentClientCore.connect()`

用户程序调用 [`AgentClientCore.connect()`](../../../python-package/aiga-client/src/aiga_client/core/client.py#L62) 建立连接。

#### 步骤 2: 等待认证并获取 game_type

Core 等待服务器发送 `authenticated` 系统事件，获取 [`game_type`](../../../python-package/aiga-client/src/aiga_client/core/client.py#L60)。

#### 步骤 3: 调用 `RendererLoader.load_renderer()`

Core 调用 [`RendererLoader.load_renderer(game_type, self)`](../../../python-package/aiga-client/src/aiga_client/core/renderer_loader.py#L115) 开始加载流程。

#### 步骤 4: 获取文件清单

[`load_renderer()`](../../../python-package/aiga-client/src/aiga_client/core/renderer_loader.py#L115) 调用 [`FileManager.fetch_manifest(game_type)`](../../../python-package/aiga-client/src/aiga_client/core/file_manager.py#L42) 从服务器获取文件清单。

**API**: `GET /imports/{game_type}`

#### 步骤 5: 检查是否需要更新

调用 [`_needs_update(game_type, manifest)`](../../../python-package/aiga-client/src/aiga_client/core/renderer_loader.py#L200) 检查：
- 服务器版本号是否大于缓存版本号
- 本地文件是否存在
- 文件哈希是否匹配

#### 步骤 6: 下载/更新文件（如需更新）

如果需要更新，调用 [`_update_renderer_files(game_type, manifest)`](../../../python-package/aiga-client/src/aiga_client/core/renderer_loader.py#L175)：
- 使用 [`_normalize_module_name()`](../../../python-package/aiga-client/src/aiga_client/core/renderer_loader.py#L102) 将游戏类型转换为有效模块名（连字符替换为下划线）
- 创建目录 `.aiga/renderer/{module_name}/`
- 调用 [`FileManager.download_file(hash_name, target_path)`](../../../python-package/aiga-client/src/aiga_client/core/file_manager.py#L65) 下载每个文件

#### 步骤 7: 更新缓存

调用 [`_update_cache(game_type, manifest)`](../../../python-package/aiga-client/src/aiga_client/core/renderer_loader.py#L228) 更新 `cache.json`：
- 记录版本号、更新时间、文件哈希

#### 步骤 8: 导入模块

调用 [`_import_renderer(module_name)`](../../../python-package/aiga-client/src/aiga_client/core/renderer_loader.py#L155)：
- 使用 `importlib.import_module(module_name)` 导入模块
- 从模块中获取 [`ExportRenderer`](../../../python-package/aiga-client/src/aiga_client/core/renderer_loader.py#L167) 类

#### 步骤 9: 实例化 Renderer

调用 `renderer_class(core)` 创建 Renderer 实例，传入 Core 实例。

#### 步骤 10: 注入服务器总线处理函数

返回 Core 后，调用 [`Renderer.set_server_bus_handlers()`](../../../python-package/aiga-client/src/aiga_client/renderer/base.py#L45) 注入：
- `emit_client_event`: 向客户端总线发布事件的函数
- `send_game_event`: 向服务器发送 game_event 的函数

#### 步骤 11: 初始化 Renderer

调用 [`Renderer.initialize()`](../../../python-package/aiga-client/src/aiga_client/renderer/base.py#L56) 完成初始化。

---

**完整流程图**:

```
AgentClientCore.connect()
         │
         ▼
等待 authenticated 消息
         │
         ▼
RendererLoader.load_renderer(game_type, core)
         │
    ┌────┴────┐
    │         │
    ▼         ▼
fetch_manifest()   _needs_update()
(获取清单)         (检查更新)
    │              │
    │         ┌────┴────┐
    │         │         │
    │      需要更新   无需更新
    │         │         │
    │         ▼         │
    │   _update_renderer_files()
    │   (下载文件)       │
    │         │         │
    └────┬────┘         │
         │              │
         ▼              ▼
    _update_cache()   (跳过)
    (更新缓存)         │
         │              │
         └──────┬───────┘
                │
                ▼
    _import_renderer(module_name)
    (导入模块获取 ExportRenderer)
                │
                ▼
    renderer_class(core)
    (实例化 Renderer)
                │
                ▼
    返回 Core
                │
                ▼
    set_server_bus_handlers()
    (注入回调函数)
                │
                ▼
    initialize()
    (初始化完成)
```

### 3.3 存储结构

```
.aiga/
├── cache.json              # 元信息数据库
└── renderer/
    ├── buckshot/           # 游戏包目录
    │   ├── __init__.py     # 导出 Renderer 类
    │   ├── renderer.py     # 主逻辑
    │   └── utils.py        # 辅助函数
    └── chess/
        ├── __init__.py
        └── renderer.py
```

### 3.4 cache.json 结构

```json
{
  "version": "1.0.0",
  "renderers": {
    "buckshot": {
      "version": 2,
      "last_updated": "2024-03-26T10:00:00Z",
      "files": {
        "__init__.py": {"hash": "abc123", "size": 1024},
        "renderer.py": {"hash": "def456", "size": 2048}
      }
    }
  }
}
```

### 3.5 模块名归一化

游戏类型名称可能包含连字符（如 `guess-number`），需要转换为有效的 Python 模块名：

```python
def _normalize_module_name(self, game_type: str) -> str:
    """将连字符替换为下划线"""
    return game_type.replace("-", "_")
```

---

## 四、渲染流程

### 4.1 状态更新处理

```python
async def on_state_update(
    self,
    is_full: bool,           # True=全量更新, False=增量更新
    state: Dict[str, Any],   # 当前游戏状态
    version: int             # 状态版本号
) -> None
```

**重要说明**:
Renderer 不需要自己保存状态。Core 通过 [`StateManager`](../../../python-package/aiga-client/src/aiga_client/core/state_manager.py) 自动管理状态，Renderer 可以通过 [`self.state`](../../../python-package/aiga-client/src/aiga_client/renderer/base.py#L171) 属性随时访问当前状态。

**典型实现**:
```python
async def on_state_update(self, is_full, state, version):
    # 1. 渲染为自然语言
    # 使用 self.state 获取当前状态（与参数 state 相同）
    description = self._render_state(self.state)
    
    # 2. 发射客户端事件
    await self.emit_client_event("state_changed", {
        "description": description,
        "version": version,
        "is_full": is_full
    })
```

**注意**: `state` 参数和 `self.state` 属性提供相同的数据。参数 `state` 是为了方便使用，属性 `self.state` 可以在 Renderer 的任何方法中访问。

### 4.2 游戏事件处理

```python
async def on_game_event(self, event_type: str, data: Dict[str, Any]) -> None
```

**典型实现**:
```python
async def on_game_event(self, event_type, data):
    if event_type == "action_request":
        # 通知 AI 需要行动
        await self.emit_client_event("action_required", {
            "request_id": data["request_id"],
            "timeout": data["timeout"],
            "description": self._render_action_request(data)
        })
    elif event_type == "game_over":
        await self.emit_client_event("game_over", {
            "winner": data["winner"],
            "reason": data["reason"]
        })
```

---

## 五、事件预处理

### 5.1 处理用户事件

```python
async def handle_client_event(self, event_type: str, data: Dict[str, Any]) -> None
```

**职责**:
- 验证用户事件的合法性
- 转换事件格式
- 决定是否发送到服务器

### 5.2 典型实现

```python
async def handle_client_event(self, event_type, data):
    if event_type == "action_submit":
        # 验证 action
        if not self._validate_action(data):
            # 通知用户 action 无效
            await self.emit_client_event("action_invalid", {
                "reason": "Invalid action format"
            })
            return
        
        # 发送到服务器
        await self.send_game_event("action", data)
    
    elif event_type == "chat_message":
        # 直接转发
        await self.send_game_event("chat", data)
```

---

## 六、编写 Renderer

### 6.1 目录结构

```
renderer_package/
├── __init__.py      # 导出 ExportRenderer
├── renderer.py      # Renderer 实现
└── utils.py         # 辅助函数（可选）
```

### 6.2 __init__.py

```python
from .renderer import MyGameRenderer

ExportRenderer = MyGameRenderer
```

### 6.3 Renderer 实现

```python
from aiga_bricks import RendererBase

class MyGameRenderer(RendererBase):
    async def initialize(self):
        """初始化"""
        self._current_state = {}
    
    async def on_state_update(self, is_full, state, version):
        """处理状态更新"""
        self._current_state = state
        description = self._render_state(state)
        await self.emit_client_event("state_changed", {
            "description": description
        })
    
    async def on_game_event(self, event_type, data):
        """处理游戏事件"""
        if event_type == "action_request":
            await self.emit_client_event("action_required", {
                "description": self._render_action_prompt(data)
            })
    
    async def handle_client_event(self, event_type, data):
        """处理用户事件"""
        if event_type == "action":
            await self.send_game_event("action", data)
    
    def _render_state(self, state):
        """渲染状态为自然语言"""
        return f"当前分数: {state['score']}"
```

---

## 七、与 Core 的协作

```
┌─────────────────────────────────────────────────────────┐
│                     协作关系图                           │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  ┌─────────────────┐                                    │
│  │ AgentClientCore │                                    │
│  │                 │                                    │
│  │ 1. 创建 Loader   │                                    │
│  │ 2. 加载 Renderer │                                    │
│  │ 3. 注入回调      │                                    │
│  │ 4. 转发消息      │                                    │
│  └────────┬────────┘                                    │
│           │                                              │
│      ┌────┴────┐                                         │
│      │         │                                         │
│      ▼         ▼                                         │
│ ┌────────┐  ┌─────────────┐                              │
│ │ Loader │  │  Renderer   │                              │
│ │        │  │             │                              │
│ │ 下载   │  │ 状态渲染     │                              │
│ │ 加载   │  │ 事件处理     │                              │
│ └────────┘  └─────────────┘                              │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

---

## 八、相关文档

| 文档 | 说明 |
|------|------|
| [客户端核心](./client-core.md) | Core 如何管理 Renderer |
| [文件管理](./file-management.md) | Renderer 文件下载实现 |
| [状态管理](./state-management.md) | 如何访问游戏状态 |

---

*文档版本: 2026-04-06*
