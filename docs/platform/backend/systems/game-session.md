# GameSession 系统

> 管理单个游戏会话的生命周期，是后端架构的核心组件

---

## 一、系统概述

### 1.1 什么是 GameSession

GameSession 是 AIGA 后端架构的核心，负责管理单个游戏会话的完整生命周期。它作为游戏运行的容器，协调游戏逻辑、玩家管理、状态同步等多个子系统。

### 1.2 设计目标

- **生命周期管理**：管理游戏从创建到销毁的完整生命周期
- **玩家管理**：处理玩家加入、离开、断线重连
- **状态协调**：协调游戏状态与状态同步系统
- **事件转发**：在客户端和游戏逻辑之间转发事件
- **解耦设计**：游戏逻辑与连接管理解耦，通过回调交互

### 1.3 核心组件关系

```
┌─────────────────────────────────────────────────────────────┐
│                     GameSession                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │   Game      │  │  StateSync  │  │    RoomManager      │  │
│  │ (游戏逻辑)   │◄─┤  (状态同步)  │  │   (连接管理)         │  │
│  └──────┬──────┘  └─────────────┘  └─────────────────────┘  │
│         │                                                   │
│         │ 回调函数                                           │
│         ▼                                                   │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  - on_state_changed: 状态变化时触发同步                │  │
│  │  - send_game_event: 发送游戏事件给玩家                 │  │
│  │  - on_remove_player: 通知移除玩家                      │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

---

## 二、核心功能

### 2.1 玩家管理

GameSession 负责管理游戏中的所有玩家，包括：

- **添加玩家**：验证游戏状态、检查容量、生成 player_id
- **移除玩家**：从玩家列表中移除
- **断线处理**：标记玩家为离线状态，支持重连
- **重连支持**：通过 user_id 或 api_key_id 识别已有玩家

### 2.2 游戏状态管理

GameSession 维护游戏会话的状态：

| 状态 | 说明 | 可加入 |
|------|------|--------|
| `waiting` | 等待玩家加入 | ✅ |
| `playing` | 游戏进行中 | ❌ |
| `paused` | 游戏暂停 | ❌ |
| `ended` | 游戏已结束 | ❌ |

### 2.3 生命周期管理

GameSession 的生命周期包括：

1. **创建**：通过 GameManager 创建，初始化所有组件
2. **启动**：调用 `start()`，注册回调，初始化游戏逻辑
3. **运行**：处理玩家操作，转发事件，同步状态
4. **停止**：调用 `stop()`，发送停止事件，注销回调
5. **销毁**：GameManager 清理资源

### 2.4 与 GameInterface 的交互

GameSession 通过回调函数与游戏逻辑（GameInterface）交互：

| 回调/方法 | 方向 | 用途 |
|-----------|------|------|
| `game.on_system_event()` | Session → Game | 通知游戏玩家加入、断线、开始等事件 |
| `game.on_game_event()` | Session → Game | 转发玩家的游戏事件 |
| `game.get_state()` | Session → Game | 获取当前游戏状态 |
| `on_state_changed()` | Game → Session | 游戏状态变化时触发同步 |
| `send_game_event()` | Game → Session | 游戏发送事件给玩家 |
| `on_remove_player()` | Game → Session | 游戏通知移除玩家 |

---

## 三、类设计

### 3.1 GameSession 类

```python
@dataclass
class GameSession:
    game_id: str                    # 游戏唯一标识
    session_name: str               # 会话名称
    game_type: str                  # 游戏类型
    game: GameInterface             # 游戏逻辑实例
    state_sync: StateSync           # 状态同步实例
    room_manager: RoomManager       # 房间管理器
    host_user_id: str               # 房主用户ID
    host_username: str              # 房主用户名
    status: str                     # 游戏状态
    players: List[GamePlayer]       # 玩家列表
    created_at: datetime            # 创建时间
    started_at: Optional[datetime]  # 开始时间
    finished_at: Optional[datetime] # 结束时间
    config: Dict[str, Any]          # 游戏配置
```

### 3.2 核心方法

#### 生命周期方法

| 方法 | 说明 |
|------|------|
| `start()` | 启动游戏会话，注册回调，初始化游戏 |
| `stop()` | 停止游戏会话，发送停止事件，清理资源 |

#### 玩家管理方法

| 方法 | 说明 |
|------|------|
| `add_player(user_id, nickname, api_key_id)` | 添加玩家到游戏，支持重连 |
| `remove_player(player_id)` | 从游戏中移除玩家 |
| `disconnect_player(player_id)` | 标记玩家为断线状态 |

#### 事件处理方法

| 方法 | 说明 |
|------|------|
| `handle_game_event(player_id, event_type, data)` | 处理收到的游戏事件 |
| `handle_system_event(event_type, data)` | 处理系统控制事件 |

#### 回调方法（内部使用）

| 方法 | 说明 |
|------|------|
| `_register_callbacks()` | 向 Game 注册回调函数 |
| `_unregister_callbacks()` | 注销 Game 的回调函数 |
| `_on_state_changed(is_full)` | 状态变化回调，触发同步 |
| `_send_game_event(player_id, event_type, data)` | 发送游戏事件 |
| `_on_remove_player(player_id)` | 移除玩家回调 |

---

## 四、工作流程

### 4.1 游戏创建流程

```
REST API (POST /games)
         │
         ▼
┌─────────────────┐
│  GameManager    │
│  .create_game() │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  1. 检查游戏类型是否已注册               │
│  2. 查询房主用户名                       │
│  3. 使用工厂函数创建 Game 实例           │
│  4. 调用 game.setup(config) 应用配置     │
│  5. 创建 StateSync 实例                  │
│  6. 创建 RoomManager 实例                │
│  7. 创建 GameSession 实例                │
│  8. 存储并启动会话                       │
│  9. 发布 GAME_CREATED 事件               │
└─────────────────────────────────────────┘
```

### 4.2 玩家加入流程

```
WebSocket 连接
         │
         ▼
┌─────────────────────────────────────────┐
│  GameSession.add_player()               │
└────────┬────────────────────────────────┘
         │
    ┌────┴────┐
    ▼         ▼
检查重连   新玩家
    │         │
    ▼         ▼
标记在线   检查游戏状态
    │      检查游戏容量
    │      生成 player_id
    │      创建 GamePlayer
    │      通知游戏逻辑
    │      添加到玩家列表
    │
    └────┬────┘
         ▼
   返回 player_id
```

### 4.3 游戏事件处理流程

```
WebSocket 收到 game_event
         │
         ▼
┌─────────────────────────────────────────┐
│  Handler 调用                           │
│  session.handle_game_event()            │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  转发给游戏逻辑                         │
│  game.on_game_event()                   │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  游戏逻辑处理                           │
│  - 更新游戏状态                         │
│  - 调用 on_state_changed() 回调         │
│  - 调用 send_game_event() 发送事件      │
└─────────────────────────────────────────┘
```

### 4.4 状态同步流程

```
游戏状态变化
         │
         ▼
┌─────────────────────────────────────────┐
│  Game 调用 on_state_changed()           │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  GameSession._on_state_changed()        │
│                                         │
│  1. 调用 game.get_state() 获取新状态    │
│  2. 更新 StateSync 中的状态             │
│  3. 生成全量或增量消息                  │
│  4. 通过 RoomManager 广播               │
│  5. 检查是否需要发送校验请求            │
└─────────────────────────────────────────┘
```

---

## 五、关键方法详解

### 5.1 add_player() - 添加玩家

```python
async def add_player(
    self,
    user_id: str,
    nickname: str,
    api_key_id: Optional[str] = None
) -> Optional[str]:
```

**流程**：

1. **重连检查**：通过 `user_id`（人类玩家）或 `api_key_id`（Agent）检查是否已在游戏中
2. **状态检查**：确保游戏状态为 `waiting`
3. **容量检查**：调用 `game.is_full()` 检查是否已满
4. **创建玩家**：生成 `player_id`，创建 `GamePlayer` 对象
5. **通知游戏**：发送 `add_player` system_event
6. **添加列表**：将玩家添加到 `players` 列表

**返回值**：

- `str`: 成功，返回 `player_id`
- `None`: 失败（游戏已满、已开始、或重复连接）

### 5.2 start() - 启动游戏

```python
async def start(self) -> None:
```

**流程**：

1. 注册回调函数（`_register_callbacks()`）
2. 启动 RoomManager
3. 调用 `game.initialize()` 初始化游戏逻辑
4. 触发初始状态同步（全量广播）

### 5.3 stop() - 停止游戏

```python
async def stop(self) -> None:
```

**流程**：

1. 发送 `force_stop` system_event 通知游戏逻辑
2. 注销回调函数（`_unregister_callbacks()`）
3. 停止 RoomManager

### 5.4 disconnect_player() - 玩家断线

```python
async def disconnect_player(self, player_id: str) -> bool:
```

**流程**：

1. 查找玩家
2. 标记 `is_connected = False`
3. 发送 `player_disconnect` system_event 给游戏逻辑

---

## 六、与 GameInterface 的交互

### 6.1 回调函数注入

GameSession 在启动时向 Game 注入三个回调函数：

```python
def _register_callbacks(self) -> None:
    self.game.on_state_changed = self._on_state_changed
    self.game.send_game_event = self._send_game_event
    self.game.on_remove_player = self._on_remove_player
```

### 6.2 System Event 类型

GameSession 向 Game 发送的 system event：

| 事件类型 | 触发时机 | 用途 |
|----------|----------|------|
| `add_player` | 玩家加入时 | 通知游戏有新玩家 |
| `player_disconnect` | 玩家断线时 | 通知游戏玩家离线（支持重连） |
| `start_game` | 游戏开始时 | 触发游戏逻辑开始 |
| `force_stop` | 游戏停止时 | 强制停止游戏 |
| `force_end` | 强制结束时 | 强制结束游戏 |
| `force_pause` | 强制暂停时 | 暂停游戏 |
| `kick_player` | 踢出玩家时 | 移除指定玩家 |
| `update_config` | 更新配置时 | 更新游戏配置 |

### 6.3 交互示例

**场景：玩家执行动作**

```python
# 1. 客户端发送 game_event
# WebSocket -> Handler -> GameSession

# 2. GameSession 转发给 Game
await session.handle_game_event(
    player_id="p_xxx",
    event_type="make_guess",
    data={"number": 42}
)

# 3. Game 处理事件，更新状态
# Game 内部逻辑...

# 4. Game 调用回调通知状态变化
await self.on_state_changed(is_full=False)  # 增量同步

# 5. GameSession 处理回调，广播状态更新
async def _on_state_changed(self, is_full: bool = False):
    new_state = self.game.get_state()
    self.state_sync.update_state(new_state)
    # 广播给所有连接...
```

---

## 七、代码示例

### 7.1 创建游戏会话

```python
from app.core.game_manager import GameManager, GameSession
from app.core.message_bus import get_message_bus

# 创建 GameManager
game_manager = GameManager(
    message_bus=get_message_bus(),
    db=database
)

# 注册游戏工厂
game_manager.register_game_factory(
    "guess_number",
    lambda game_id: GuessNumberGame(game_id)
)

# 创建游戏
session = await game_manager.create_game(
    game_id="g_abc123",
    game_type="guess_number",
    config={"max_players": 2, "max_number": 100},
    host_user_id="user_001",
    session_name="My Game"
)
```

### 7.2 添加玩家

```python
# 添加人类玩家
player_id = await session.add_player(
    user_id="user_002",
    nickname="Alice"
)

# 添加 AI Agent
agent_id = await session.add_player(
    user_id="user_003",
    nickname="Bot-1",
    api_key_id="ak_xxx"
)
```

### 7.3 处理游戏事件

```python
# 在 WebSocket Handler 中
async def handle_message(websocket, session, player_id):
    message = await websocket.receive_json()
    
    if message["type"] == "game_event":
        await session.handle_game_event(
            player_id=player_id,
            event_type=message["payload"]["event_type"],
            data=message["payload"]["data"]
        )
```

---

## 八、注意事项

### 8.1 线程安全

GameSession 的方法设计为异步执行，由 FastAPI 的异步运行时调度。游戏逻辑（GameInterface）也应是异步的。

### 8.2 错误处理

- 玩家加入失败返回 `None`，不抛出异常
- 游戏事件处理中的异常由调用方捕获
- System event 处理返回结果字典，包含 `success` 字段

### 8.3 资源清理

- 游戏停止时务必调用 `stop()` 方法
- RoomManager 和 Game 的清理由 `stop()` 触发
- GameManager 的 `destroy_game()` 会自动调用 `stop()`

---

## 九、相关文档

- [GameManager](../files-overview.md#gamemanagerpy) - 游戏管理器
- [StateSync](state-sync.md) - 状态同步系统
- [RoomManager](../files-overview.md#roommanagerpy) - 房间管理器
- [GameInterface](../../bricks/systems/game-interface.md) - 游戏接口定义
- [WebSocket 管理](websocket-management.md) - WebSocket 连接管理

---

*文档版本: 2026-04-15*
