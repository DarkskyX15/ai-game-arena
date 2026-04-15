# aiga-devtools 设计方案

> AIGA 游戏模块开发测试与调试工具

**版本**: v1.0  
**日期**: 2026-04-15

---

## 一、背景与目标

### 1.1 现状问题

当前 AIGA 游戏模块开发存在以下痛点：

1. **无法独立测试服务端逻辑**：开发者编写完 `GameInterface` 实现后，必须启动完整的后端服务（FastAPI + 数据库 + 认证系统）才能验证逻辑是否正确
2. **无法独立测试 Renderer**：Renderer 依赖 `aiga-client` 的双总线架构，测试时需要真实的 WebSocket 连接和服务器
3. **缺乏完整流程模拟**：无法便捷地模拟多玩家交互、断线重连、异常事件等场景
4. **调试困难**：游戏状态变化、事件流转缺乏可视化手段，只能依赖日志排查

### 1.2 设计目标

构建一个轻量级 Mock 测试服务 **aiga-devtools**，面向游戏模块开发者，提供：

- **零依赖启动**：不依赖后端数据库、认证系统，在游戏模块目录下直接启动
- **服务端逻辑单元测试**：直接加载 `GameInterface` 实现，验证 setup / 状态 / 事件处理
- **完整游戏流程模拟**：模拟 GameSession 生命周期，支持多玩家加入、交互、断线
- **Renderer 测试**：模拟 Core 双总线环境，验证 Renderer 的状态渲染和事件转换
- **Web 调试面板**：提供可视化界面，实时查看游戏状态、事件日志、模拟玩家操作

### 1.3 面向用户

| 用户 | 使用场景 |
|------|----------|
| **游戏模块开发者** | 开发 `server.py` (GameInterface)、`renderer.py` (RendererBase) 时的测试与调试 |

---

## 二、架构设计

### 2.1 整体架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        aiga-devtools                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌─────────────────┐     ┌──────────────────────────────────┐  │
│  │   CLI 入口       │     │         Mock 服务器               │  │
│  │  (启动/配置)     │────►│                                  │  │
│  └─────────────────┘     │  ┌────────────┐  ┌───────────┐  │  │
│                           │  │MockSession │  │ HTTP 服务  │  │  │
│                           │  │(模拟       │  │ (REST API  │  │  │
│                           │  │GameSession)│  │ + Web 面板)│  │  │
│                           │  └─────┬──────┘  └─────┬─────┘  │  │
│                           │        │               │         │  │
│                           │  ┌─────┴──────┐  ┌─────┴─────┐  │  │
│                           │  │  WS 端点   │  │ 静态文件   │  │  │
│                           │  │ (模拟后端  │  │ (调试面板  │  │  │
│                           │  │  WebSocket)│  │  HTML/JS)  │  │  │
│                           │  └────────────┘  └───────────┘  │  │
│                           └──────────────────────────────────┘  │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                     测试辅助模块                           │  │
│  │                                                          │  │
│  │  ┌───────────────┐  ┌───────────┐  ┌─────────────────┐  │  │
│  │  │ GameHarness   │  │  MockBus  │  │  RendererHarness│  │  │
│  │  │ (GameInterface│  │ (模拟回调 │  │  (Renderer      │  │  │
│  │  │  测试驱动)    │  │  和事件)  │  │   测试驱动)     │  │  │
│  │  └───────────────┘  └───────────┘  └─────────────────┘  │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 核心组件

| 组件 | 职责 | 对应真实组件 |
|------|------|-------------|
| **MockSession** | 模拟 `GameSession` 的完整生命周期 | `backend/app/core/game_manager.py: GameSession` |
| **MockStateSync** | 模拟状态同步，生成 full/delta 消息 | `backend/app/core/state_sync.py: StateSync` |
| **MockRoomManager** | 管理 WebSocket 连接，广播消息 | `backend/app/core/room_manager.py: RoomManager` |
| **GameHarness** | 直接测试 GameInterface 实现的测试驱动 | 无（新增） |
| **RendererHarness** | 直接测试 RendererBase 实现的测试驱动 | 无（新增） |
| **EventRecorder** | 记录所有事件流转，供调试和断言 | 无（新增） |
| **Web 调试面板** | 可视化游戏状态、事件日志、模拟操作 | 无（新增） |

### 2.3 与真实后端的关系

Mock 服务器复用真实后端的核心抽象，但**不依赖**后端的任何模块：

```
真实后端                          aiga-devtools
────────                          ────────────
GameSession                  ──►  MockSession（简化重新实现）
  ├── GameInterface (aiga-bricks) ──► 直接复用（import aiga_bricks）
  ├── StateSync              ──►  MockStateSync（复用 jsonpatch 逻辑）
  ├── RoomManager            ──►  MockRoomManager（简化实现）
  ├── MessageBus             ──►  不需要（用 EventRecorder 替代）
  └── Database / Auth        ──►  不需要（跳过认证）
```

**依赖关系**：`aiga-devtools` 仅依赖 `aiga-bricks`（GameInterface 定义），不依赖 `backend` 或 `aiga-client`。

---

## 三、功能详细设计

### 3.1 GameHarness - 服务端逻辑测试驱动

直接加载并驱动 `GameInterface` 实现，无需网络层。

**核心功能**：

```python
from aiga_devtools import GameHarness

# 1. 加载游戏模块
harness = GameHarness.from_module("path/to/game_module")
# 或直接传入工厂函数
harness = GameHarness(factory=game_factory)

# 2. 配置游戏
harness.setup({"total_rounds": 3, "max_guesses": 10})

# 3. 初始化
await harness.initialize()

# 4. 添加玩家
p1 = await harness.add_player("player1", nickname="Alice")
p2 = await harness.add_player("player2", nickname="Bob")

# 5. 开始游戏
await harness.start_game()

# 6. 模拟游戏事件
await harness.send_game_event(p1, "guess", {"guess_number": 50})

# 7. 检查状态
state = harness.get_state()
assert state["status"] == "playing"

# 8. 查看事件记录
events = harness.get_events()  # 所有 state_changed 和 game_event 的记录
events = harness.get_events(event_type="game_event")  # 过滤特定类型

# 9. 模拟系统事件
await harness.send_system_event("force_stop", {})

# 10. 检查游戏结束
assert harness.is_game_over()
```

**关键设计**：
- `GameHarness` 内部创建 `GameInterface` 实例，注册 mock 回调函数
- `on_state_changed` 回调：记录状态变化历史，生成 full/delta 消息
- `send_game_event` 回调：记录所有发出的游戏事件（目标玩家、事件类型、数据）
- `on_remove_player` 回调：记录玩家移除事件
- 提供 `EventRecorder` 收集所有事件，支持过滤、搜索、断言

**EventRecorder 设计**：

```python
class EventRecorder:
    """事件记录器 - 记录所有事件流转"""

    def get_all(self) -> List[RecordedEvent]
    def get_by_type(self, event_type: str) -> List[RecordedEvent]
    def get_state_changes(self) -> List[StateChangeRecord]
    def get_game_events(self) -> List[GameEventRecord]
    def get_game_events_for(self, player_id: str) -> List[GameEventRecord]
    def last_state(self) -> Dict[str, Any]
    def clear(self)

@dataclass
class RecordedEvent:
    timestamp: float
    category: str       # "state_change" | "game_event" | "system_event" | "player_removed"
    data: Dict[str, Any]

@dataclass
class StateChangeRecord:
    timestamp: float
    is_full: bool
    state: Dict[str, Any]
    version: int

@dataclass
class GameEventRecord:
    timestamp: float
    target_player_id: str   # "*" 表示广播
    event_type: str
    data: Dict[str, Any]
```

### 3.2 RendererHarness - Renderer 测试驱动

模拟 `AgentClientCore` 的双总线环境，直接测试 Renderer 逻辑。

**核心功能**：

```python
from aiga_devtools import RendererHarness

# 1. 加载 Renderer
harness = RendererHarness.from_module("path/to/renderer_module")

# 2. 初始化（自动注入 mock 回调）
await harness.initialize(player_id="p_001")

# 3. 模拟服务器发送全量状态
await harness.push_state_update(is_full=True, state={
    "status": "playing",
    "players": [...],
    "current_round": 1
}, version=1)

# 4. 模拟服务器发送游戏事件
await harness.push_game_event("round_started", {
    "round_number": 1,
    "min_number": 1,
    "max_number": 100,
    "first_player": "p_001"
})

# 5. 检查 Renderer 发出的客户端事件
client_events = harness.get_client_events()
assert any(e.event_type == "your_turn" for e in client_events)

# 6. 模拟用户程序发送事件（经 Renderer 预处理）
await harness.send_client_event("action", {"action": "guess", "guess_number": 50})

# 7. 检查 Renderer 是否向服务器发送了 game_event
server_events = harness.get_server_events()
assert any(e.event_type == "guess" for e in server_events)

# 8. 清理
await harness.cleanup()
```

**关键设计**：
- 创建一个 `MockCore` 对象模拟 `AgentClientCore`，注入到 Renderer
- 拦截 `emit_client_event` 和 `send_game_event` 回调，记录到事件列表
- 提供 `push_*` 方法模拟服务器下行消息
- 提供 `get_client_events()` / `get_server_events()` 检查 Renderer 行为

### 3.3 MockSession - 完整游戏流程模拟

模拟 `GameSession` 的完整生命周期，提供 WebSocket 端点供真实客户端连接。

**核心设计**：

```python
class MockSession:
    """模拟 GameSession，提供 WebSocket 端点"""

    def __init__(self, game_factory, config: Dict[str, Any]):
        self.game: GameInterface = game_factory("test-game-001")
        self.state_sync = MockStateSync("test-game-001")
        self.connections: Dict[str, WebSocket] = {}
        self.players: List[MockPlayer] = []
        self.event_recorder = EventRecorder()
        self.status: str = "waiting"

    async def start(self) -> None:
        """启动会话（注册回调 + 初始化游戏）"""

    async def add_player(self, player_id: str, nickname: str) -> bool:
        """添加玩家（通过 system_event）"""

    async def start_game(self) -> Dict[str, Any]:
        """开始游戏"""

    async def handle_ws_message(self, player_id: str, message: Dict) -> None:
        """处理 WebSocket 消息"""

    async def broadcast_state(self, is_full: bool) -> None:
        """广播状态更新"""
```

**MockStateSync**：复用 `jsonpatch` 库的增量计算逻辑，生成与真实后端一致的 `state_full` / `state_delta` / `validation_request` 消息。不依赖 `backend` 的 Pydantic 消息模型，而是自行生成等价的 dict 结构。

### 3.4 Mock 服务器 - HTTP + WebSocket

一个轻量级 FastAPI 服务，提供：

**WebSocket 端点**：

| 端点 | 说明 |
|------|------|
| `ws://localhost:{port}/ws/player/{game_id}` | 模拟玩家连接（无需 JWT） |
| `ws://localhost:{port}/ws/agent/{game_id}` | 模拟 Agent 连接（无需 API Key） |

**REST API 端点**：

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/api/status` | 获取当前游戏状态、玩家列表、事件统计 |
| `POST` | `/api/game/create` | 创建游戏（自动加载 game module） |
| `POST` | `/api/game/start` | 开始游戏 |
| `POST` | `/api/game/destroy` | 销毁游戏 |
| `POST` | `/api/player/add` | 手动添加模拟玩家 |
| `POST` | `/api/player/remove` | 移除玩家 |
| `POST` | `/api/event/game` | 以指定玩家身份发送 game_event |
| `POST` | `/api/event/system` | 发送 system_event |
| `GET` | `/api/events` | 获取事件日志（支持分页和过滤） |
| `GET` | `/api/state` | 获取当前完整状态 |
| `GET` | `/api/state/history` | 获取状态变化历史 |

**WebSocket 消息协议**：与真实后端完全兼容，使用相同的消息格式（`state_full`、`state_delta`、`game_event`、`system_event`、`ping`/`pong`、`error`），确保 `aiga-client` 可以直接连接。

**认证简化**：
- WebSocket 连接不验证 JWT 或 API Key
- 通过查询参数 `?nickname=xxx` 设置玩家昵称
- 自动分配 `player_id`（使用 `p_` 或 `a_` 前缀）

### 3.5 Web 调试面板

内嵌在 Mock 服务器中的单页 HTML 应用（无前端构建依赖，使用内联 JS/CSS），提供以下功能：

**面板布局**：

```
┌────────────────────────────────────────────────────────────────┐
│  aiga-devtools - {game_type} 调试面板                    [设置] │
├──────────────────────┬─────────────────────────────────────────┤
│                      │                                         │
│  游戏状态 (JSON)      │  事件日志（实时滚动）                    │
│  ┌──────────────────┐│  ┌─────────────────────────────────────┐│
│  │ {                ││  │ 12:00:01 [STATE] full sync v1       ││
│  │   "status": ...  ││  │ 12:00:02 [SYSTEM] add_player p_001 ││
│  │   "players": ... ││  │ 12:00:03 [SYSTEM] add_player p_002 ││
│  │   "rounds": ...  ││  │ 12:00:05 [SYSTEM] start_game       ││
│  │ }                ││  │ 12:00:06 [STATE] full sync v2       ││
│  └──────────────────┘│  │ 12:00:10 [GAME] guess -> p_001     ││
│                      │  │ 12:00:11 [GAME] guess_result <- *   ││
│  玩家列表             │  └─────────────────────────────────────┘│
│  ┌──────────────────┐│                                         │
│  │ p_001 Alice  🟢  ││  操作面板                                │
│  │ p_002 Bob    🟢  ││  ┌─────────────────────────────────────┐│
│  └──────────────────┘│  │ 身份: [p_001 ▼]                     ││
│                      │  │ 事件类型: [guess        ]            ││
│  快捷操作             │  │ 数据:                                ││
│  ┌──────────────────┐│  │ { "guess_number": 50 }              ││
│  │ [添加玩家]        ││  │                                     ││
│  │ [开始游戏]        ││  │ [发送 game_event] [发送 system_event]││
│  │ [强制结束]        ││  └─────────────────────────────────────┘│
│  │ [重置游戏]        ││                                         │
│  └──────────────────┘│                                         │
├──────────────────────┴─────────────────────────────────────────┤
│  状态版本: v5  |  同步次数: 12  |  玩家数: 2/2  |  状态: playing │
└────────────────────────────────────────────────────────────────┘
```

**功能清单**：

| 功能 | 说明 |
|------|------|
| **状态实时展示** | JSON 树形展示当前游戏状态，状态变化时高亮差异 |
| **事件日志** | 按时间顺序展示所有事件，支持按类别过滤（STATE / GAME / SYSTEM） |
| **玩家管理** | 添加/移除模拟玩家，查看玩家在线状态 |
| **手动操作** | 选择玩家身份，手动发送 game_event 或 system_event |
| **快捷按钮** | 常用操作一键执行（添加玩家、开始游戏、强制结束、重置） |
| **状态历史** | 查看状态变化历史，支持回放 |

**技术实现**：
- 使用 FastAPI 的 `HTMLResponse` 直接返回内联 HTML
- 前端使用原生 JS + CSS（无框架依赖），通过 WebSocket 实时接收事件
- JSON 展示使用简单的 `<pre>` + 语法高亮
- Web 面板连接一个专用的 WebSocket 端点 `ws://localhost:{port}/ws/panel` 接收实时推送

---

## 四、CLI 设计

### 4.1 命令格式

```bash
# 启动 Mock 服务器（在游戏模块目录下运行）
aiga-devtools serve [OPTIONS]

# 运行单元测试（headless 模式，不启动服务器）
aiga-devtools test [OPTIONS]
```

### 4.2 serve 命令

```bash
aiga-devtools serve \
  --module ./server.py \          # 游戏模块路径（默认: 当前目录下的 server.py）
  --factory game_factory \        # 工厂函数名（默认: game_factory）
  --config ./game.json \          # 配置文件路径（默认: 当前目录下的 game.json）
  --renderer ./renderer/ \        # Renderer 模块路径（可选）
  --port 9000 \                   # 服务端口（默认: 9000）
  --auto-create \                 # 启动时自动创建一局游戏（默认: 开启）
  --auto-players 2 \              # 自动添加的模拟玩家数量（默认: 0）
  --auto-start                    # 自动开始游戏（需配合 --auto-players）
```

**启动流程**：

```
1. 解析命令行参数
2. 动态加载游戏模块（importlib）
3. 读取 game.json 获取默认配置
4. 创建 MockSession
5. 启动 FastAPI 服务器
6. 如果 --auto-create：自动创建游戏
7. 如果 --auto-players：自动添加模拟玩家
8. 如果 --auto-start：自动开始游戏
9. 打印访问地址：
   - Web 面板: http://localhost:9000
   - WebSocket: ws://localhost:9000/ws/player/test-game-001
   - API: http://localhost:9000/api/status
```

**输出示例**：

```
╔════════════════════════════════════════════════╗
║          aiga-devtools v1.0.0                  ║
║          Game Module Test Server               ║
╚════════════════════════════════════════════════╝

  Game Module : guess-number (v1.0.11)
  Factory     : game_factory
  Config      : game.json (6 config items)

  Game created: test-game-001
  Player added: p_001 (MockPlayer-1)
  Player added: p_002 (MockPlayer-2)

  ┌─────────────────────────────────────────────┐
  │  Web Panel : http://localhost:9000           │
  │  WS Player : ws://localhost:9000/ws/player/  │
  │  WS Agent  : ws://localhost:9000/ws/agent/   │
  │  REST API  : http://localhost:9000/api/      │
  └─────────────────────────────────────────────┘

  Press Ctrl+C to stop
```

### 4.3 test 命令

```bash
aiga-devtools test \
  --module ./server.py \          # 游戏模块路径
  --factory game_factory \        # 工厂函数名
  --config ./game.json \          # 配置文件路径
  --renderer ./renderer/ \        # Renderer 模块路径（可选）
  --scenario basic                # 测试场景名（默认: basic）
```

**内置测试场景**：

| 场景 | 说明 |
|------|------|
| `basic` | 基础流程：创建 -> 配置 -> 初始化 -> 添加玩家 -> 开始 -> 验证状态 |
| `lifecycle` | 生命周期：完整的 setup -> initialize -> start -> play -> end 流程 |
| `disconnect` | 断线测试：玩家断线后游戏的响应 |
| `config-validation` | 配置验证：各种合法/非法配置的 setup 测试 |
| `state-consistency` | 状态一致性：验证 get_state 在各阶段返回正确状态 |
| `all` | 运行所有内置场景 |

**输出示例**：

```
aiga-devtools test v1.0.0

Running test scenarios for: guess-number

  [basic]
    ✓ setup with default config
    ✓ initialize returns True
    ✓ add_player returns success
    ✓ is_full after max players
    ✓ start_game transitions to playing
    ✓ get_state returns valid state

  [lifecycle]
    ✓ complete game flow from start to end
    ✓ state transitions: waiting -> playing -> finished
    ✓ winner correctly determined

  [disconnect]
    ✓ player_disconnect handled
    ✓ game ends on disconnect

  [config-validation]
    ✓ valid config accepted
    ✓ invalid config rejected with error dict

  [state-consistency]
    ✓ state matches after each event

Results: 13 passed, 0 failed
```

---

## 五、项目结构

```
python-package/aiga-devtools/
├── pyproject.toml                    # 包配置
├── README.md                         # 使用说明
├── src/aiga_devtools/
│   ├── __init__.py                   # 包入口，导出核心类
│   ├── __version__.py                # 版本信息
│   ├── cli.py                        # CLI 入口（serve / test 命令）
│   │
│   ├── harness/                      # 测试驱动模块
│   │   ├── __init__.py
│   │   ├── game_harness.py           # GameHarness - 服务端逻辑测试
│   │   ├── renderer_harness.py       # RendererHarness - Renderer 测试
│   │   ├── event_recorder.py         # EventRecorder - 事件记录
│   │   └── mock_core.py              # MockCore - 模拟 AgentClientCore
│   │
│   ├── server/                       # Mock 服务器模块
│   │   ├── __init__.py
│   │   ├── app.py                    # FastAPI 应用
│   │   ├── mock_session.py           # MockSession - 模拟 GameSession
│   │   ├── mock_state_sync.py        # MockStateSync - 模拟状态同步
│   │   ├── ws_handler.py             # WebSocket 处理（player/agent/panel）
│   │   ├── api_routes.py             # REST API 路由
│   │   └── panel.py                  # Web 调试面板 HTML 生成
│   │
│   ├── loader/                       # 模块加载
│   │   ├── __init__.py
│   │   └── module_loader.py          # 动态加载游戏模块和 Renderer
│   │
│   ├── scenarios/                    # 内置测试场景
│   │   ├── __init__.py
│   │   ├── base.py                   # 场景基类
│   │   ├── basic.py                  # 基础测试场景
│   │   ├── lifecycle.py              # 生命周期测试
│   │   ├── disconnect.py             # 断线测试
│   │   ├── config_validation.py      # 配置验证测试
│   │   └── state_consistency.py      # 状态一致性测试
│   │
│   └── utils/                        # 工具函数
│       ├── __init__.py
│       ├── config_parser.py          # 解析 game.json 提取默认配置值
│       └── message_factory.py        # 生成 WS 消息（与后端格式兼容）
│
└── tests/                            # aiga-devtools 自身的测试
    ├── test_game_harness.py
    ├── test_renderer_harness.py
    ├── test_mock_session.py
    └── test_event_recorder.py
```

---

## 六、依赖关系

### 6.1 运行时依赖

```toml
[project]
dependencies = [
    "aiga-bricks",              # GameInterface 定义（本项目内的包）
    "fastapi>=0.100.0",         # HTTP + WebSocket 服务器
    "uvicorn>=0.20.0",          # ASGI 服务器
    "jsonpatch>=1.33",          # JSON Patch 增量计算
    "click>=8.0",               # CLI 框架
]
```

### 6.2 可选依赖

```toml
[project.optional-dependencies]
renderer = [
    "aiga-client",              # 测试 Renderer 时需要 RendererBase
]
```

### 6.3 不依赖

- `backend/` 的任何代码
- 数据库 (aiosqlite)
- JWT / 认证模块
- Pydantic（消息格式使用简单 dict 构造）

---

## 七、关键实现细节

### 7.1 模块动态加载

```python
# loader/module_loader.py

import importlib.util
import sys

def load_game_module(module_path: str, factory_name: str = "game_factory"):
    """
    从文件路径动态加载游戏模块

    Args:
        module_path: Python 文件路径（如 ./server.py）
        factory_name: 工厂函数名

    Returns:
        Callable: game_factory 函数
    """
    spec = importlib.util.spec_from_file_location("game_module", module_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["game_module"] = module
    spec.loader.exec_module(module)

    factory = getattr(module, factory_name, None)
    if not factory or not callable(factory):
        raise ValueError(f"Module does not export callable '{factory_name}'")

    return factory
```

### 7.2 game.json 配置解析

devtools 需要从 `game.json` 中提取默认配置值，将嵌套的配置格式定义转换为扁平的配置字典：

```python
# utils/config_parser.py

def extract_default_config(game_json: Dict[str, Any]) -> Dict[str, Any]:
    """
    从 game.json 的 config 定义中提取默认值

    处理嵌套 group 结构，保持原始嵌套层级。

    输入示例:
        {
            "random_range": {
                "type": "group",
                "values": {
                    "min": {"type": "int", "default": 1},
                    "max": {"type": "int", "default": 100}
                }
            },
            "total_rounds": {"type": "int", "default": 3}
        }

    输出示例:
        {
            "random_range": {"min": 1, "max": 100},
            "total_rounds": 3
        }
    """
```

### 7.3 消息格式兼容

`message_factory.py` 生成与真实后端完全兼容的消息 dict，确保 `aiga-client` 可以无修改连接：

```python
# utils/message_factory.py

def create_state_full(game_id: str, state: dict, version: int) -> dict:
    return {
        "type": "state_full",
        "payload": {"game_id": game_id, "state": state, "version": version}
    }

def create_state_delta(game_id: str, patch: list, version: int) -> dict:
    return {
        "type": "state_delta",
        "payload": {"game_id": game_id, "patch": patch, "version": version}
    }

def create_game_event(game_id: str, event_type: str, data: dict) -> dict:
    return {
        "type": "game_event",
        "payload": {
            "game_id": game_id,
            "event_type": event_type,
            "data": data,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    }

def create_system_event(event_type: str, data: dict) -> dict:
    return {
        "type": "system_event",
        "payload": {
            "event_type": event_type,
            "data": data,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    }

def create_error(code: str, message: str) -> dict:
    return {
        "type": "error",
        "payload": {"code": code, "message": message}
    }
```

### 7.4 WebSocket 连接认证简化

Mock 服务器对 WebSocket 连接不做任何认证，但保持 URL 路径兼容：

```python
# server/ws_handler.py

@app.websocket("/ws/player/{game_id}")
async def ws_player(websocket: WebSocket, game_id: str):
    await websocket.accept()
    nickname = websocket.query_params.get("nickname", f"Player-{next_id}")
    player_id = generate_player_id("p_")
    # ... 直接进入消息循环，无需 JWT

@app.websocket("/ws/agent/{game_id}")
async def ws_agent(websocket: WebSocket, game_id: str):
    await websocket.accept()
    nickname = websocket.query_params.get("nickname", f"Agent-{next_id}")
    player_id = generate_player_id("a_")
    # ... 直接进入消息循环，无需 API Key
```

对于 `aiga-client` 连接，使用 subprotocol 传递的 API Key 会被接受但不验证。

### 7.5 GameHarness 回调注册

GameHarness 的核心在于注册 mock 回调，拦截 GameInterface 的所有输出：

```python
# harness/game_harness.py

class GameHarness:
    def __init__(self, factory):
        self._factory = factory
        self._game: Optional[GameInterface] = None
        self._recorder = EventRecorder()
        self._state_versions: List[Dict] = []
        self._version = 0

    def setup(self, config: dict) -> Optional[dict]:
        game_id = "harness-test-001"
        self._game = self._factory(game_id)
        return self._game.setup(config)

    async def initialize(self) -> bool:
        # 注册回调
        self._game.on_state_changed = self._on_state_changed
        self._game.send_game_event = self._on_send_game_event
        self._game.on_remove_player = self._on_remove_player
        return await self._game.initialize()

    async def _on_state_changed(self, is_full: bool) -> None:
        state = self._game.get_state()
        self._version += 1
        self._recorder.record_state_change(is_full, state, self._version)

    async def _on_send_game_event(self, player_id: str, event_type: str, data: dict) -> None:
        self._recorder.record_game_event(player_id, event_type, data)

    async def _on_remove_player(self, player_id: str) -> None:
        self._recorder.record_player_removed(player_id)
```

### 7.6 RendererHarness 双总线模拟

RendererHarness 需要模拟 `AgentClientCore` 的接口，为 Renderer 提供完整的运行环境：

```python
# harness/mock_core.py

class MockCore:
    """模拟 AgentClientCore，为 Renderer 提供运行环境"""

    def __init__(self, player_id: str, game_type: str = "test"):
        self._player_id = player_id
        self._game_type = game_type
        self._state: Optional[dict] = None

    @property
    def player_id(self) -> str:
        return self._player_id

    @property
    def game_type(self) -> str:
        return self._game_type

    @property
    def state(self) -> Optional[dict]:
        return self._state
```

```python
# harness/renderer_harness.py

class RendererHarness:
    def __init__(self, renderer_class):
        self._renderer_class = renderer_class
        self._renderer = None
        self._mock_core = None
        self._client_events: List[EventRecord] = []
        self._server_events: List[EventRecord] = []

    async def initialize(self, player_id: str, game_type: str = "test"):
        self._mock_core = MockCore(player_id, game_type)
        self._renderer = self._renderer_class(self._mock_core)

        # 注入回调
        self._renderer.set_server_bus_handlers(
            emit_client_event=self._capture_client_event,
            send_game_event=self._capture_server_event,
        )

        await self._renderer.initialize()

    async def _capture_client_event(self, event_type: str, data: dict):
        self._client_events.append(EventRecord(event_type=event_type, data=data))

    async def _capture_server_event(self, event_type: str, data: dict):
        self._server_events.append(EventRecord(event_type=event_type, data=data))
```

---

## 八、开发计划

### 8.1 里程碑

| 阶段 | 内容 | 预估工作量 |
|------|------|-----------|
| **M1: 核心框架** | 项目骨架 + GameHarness + EventRecorder + CLI 基础 | 中 |
| **M2: Mock 服务器** | MockSession + WebSocket 端点 + REST API + 消息兼容 | 大 |
| **M3: Web 面板** | 内嵌 HTML 面板（状态展示 + 事件日志 + 操作面板） | 中 |
| **M4: Renderer 测试** | RendererHarness + MockCore | 小 |
| **M5: 内置场景** | 5 个内置测试场景 + test 命令 | 小 |
| **M6: 文档与打磨** | README + CLI 帮助 + 使用示例 | 小 |

### 8.2 实现优先级

```
M1 (核心框架)
 │
 ├──► M2 (Mock 服务器) ──► M3 (Web 面板)
 │
 ├──► M4 (Renderer 测试)
 │
 └──► M5 (内置场景) ──► M6 (文档)
```

M1 是基础，M2/M4/M5 可以并行开发，M3 依赖 M2 完成。

### 8.3 各里程碑产出文件

**M1: 核心框架**
- `pyproject.toml`
- `src/aiga_devtools/__init__.py`
- `src/aiga_devtools/__version__.py`
- `src/aiga_devtools/cli.py`（仅 serve 命令骨架）
- `src/aiga_devtools/harness/game_harness.py`
- `src/aiga_devtools/harness/event_recorder.py`
- `src/aiga_devtools/loader/module_loader.py`
- `src/aiga_devtools/utils/config_parser.py`
- `src/aiga_devtools/utils/message_factory.py`

**M2: Mock 服务器**
- `src/aiga_devtools/server/app.py`
- `src/aiga_devtools/server/mock_session.py`
- `src/aiga_devtools/server/mock_state_sync.py`
- `src/aiga_devtools/server/ws_handler.py`
- `src/aiga_devtools/server/api_routes.py`

**M3: Web 面板**
- `src/aiga_devtools/server/panel.py`

**M4: Renderer 测试**
- `src/aiga_devtools/harness/renderer_harness.py`
- `src/aiga_devtools/harness/mock_core.py`

**M5: 内置场景**
- `src/aiga_devtools/scenarios/base.py`
- `src/aiga_devtools/scenarios/basic.py`
- `src/aiga_devtools/scenarios/lifecycle.py`
- `src/aiga_devtools/scenarios/disconnect.py`
- `src/aiga_devtools/scenarios/config_validation.py`
- `src/aiga_devtools/scenarios/state_consistency.py`
- `cli.py` 完善 test 命令

---

## 九、使用场景示例

### 9.1 场景 A：开发新游戏的服务端逻辑

```bash
# 在游戏模块目录下
cd build-module/my-new-game/

# 启动 Mock 服务器，自动加载 server.py 并创建游戏
aiga-devtools serve --auto-players 2

# 打开 Web 面板
# http://localhost:9000

# 在面板中：
# 1. 点击 "开始游戏"
# 2. 选择 p_001 身份，发送 game_event
# 3. 观察状态变化和事件日志
# 4. 验证游戏逻辑是否正确
```

### 9.2 场景 B：用 aiga-client 连接测试

```bash
# 终端 1: 启动 Mock 服务器
aiga-devtools serve --auto-create --port 9000

# 终端 2: 运行 AI 客户端
python my_ai_agent.py \
  --ws-url ws://localhost:9000 \
  --api-key fake-key \
  --game-id test-game-001
```

### 9.3 场景 C：CI 中运行自动化测试

```bash
# 运行所有内置测试场景
aiga-devtools test --module ./server.py --scenario all

# 在 CI 中检查退出码
echo $?  # 0 = 全部通过, 1 = 有失败
```

### 9.4 场景 D：测试 Renderer

```python
# test_renderer.py
import asyncio
from aiga_devtools import RendererHarness

async def test_renderer():
    harness = RendererHarness.from_module("./renderer/")
    await harness.initialize(player_id="p_001")

    # 模拟初始状态
    await harness.push_state_update(True, {
        "status": "playing",
        "players": [{"id": "p_001", "nickname": "Alice", "wins": 0}],
        "current_round": 1,
        "rounds": [{"round_number": 1, "current_player": "p_001"}]
    }, version=1)

    # 检查 Renderer 是否发出了 state_update 事件
    events = harness.get_client_events()
    assert len(events) > 0
    assert events[0].event_type == "state_update"

    await harness.cleanup()

asyncio.run(test_renderer())
```

---

## 十、风险与考量

### 10.1 Mock 与真实后端的差异

| 方面 | Mock 服务器 | 真实后端 | 风险 |
|------|------------|---------|------|
| 认证 | 无 | JWT + API Key | Mock 测试通过不代表认证环境下正常 |
| 并发 | 单实例 | 多实例 | 并发竞态问题无法发现 |
| 消息格式 | dict 构造 | Pydantic 验证 | 字段类型差异（如 datetime 序列化） |
| 状态同步 | 简化实现 | 完整 StateSync | 极端场景下行为可能不一致 |

**缓解措施**：
- `message_factory.py` 中的消息格式严格对齐真实后端的 Pydantic 模型输出
- 文档中明确标注 Mock 测试的局限性
- 建议开发者在 Mock 测试通过后，再进行一次真实后端的集成测试

### 10.2 Web 面板的复杂度控制

Web 面板使用内联 HTML + 原生 JS 实现，避免引入前端构建依赖。如果功能需求增长，可以在后续版本中考虑引入轻量前端框架（如 Preact CDN 版本）。

### 10.3 版本兼容性

`aiga-devtools` 的消息格式需要与 `aiga-bricks` 和 `aiga-client` 保持兼容。当上游接口变更时，`aiga-devtools` 需要同步更新。建议在 CI 中增加兼容性检查。

---

*文档版本: 2026-04-15*
