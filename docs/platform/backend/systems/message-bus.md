# 消息总线系统

> 提供事件发布/订阅功能，用于后端各组件间的解耦通信

---

## 一、系统概述

### 1.1 什么是消息总线

消息总线（MessageBus）是后端组件间的发布-订阅系统，提供了事件驱动的通信机制。它允许组件之间松耦合地传递游戏生命周期事件、玩家事件等，而无需直接依赖。

### 1.2 设计目标

- **解耦合**：组件间不直接依赖，通过事件通信
- **可扩展**：易于添加新的监听器和处理器
- **异步处理**：支持异步事件处理，不阻塞主流程
- **类型安全**：使用预定义的事件类型，避免魔法字符串

### 1.3 架构设计

```
┌─────────────────────────────────────────────────────────────┐
│                      MessageBus                              │
│                                                              │
│   ┌──────────┐    ┌──────────┐    ┌──────────┐            │
│   │ GameSession│    │RoomManager│    │  Logger  │            │
│   │  (发布者)  │    │ (订阅者)  │    │ (订阅者)  │            │
│   └─────┬────┘    └────▲─────┘    └────▲─────┘            │
│         │              │              │                   │
│         │   publish    │  subscribe   │                   │
│         └──────────────┼──────────────┘                   │
│                        │                                    │
│         ┌──────────────┼──────────────┐                   │
│         │              │              │                   │
│         ▼              ▼              ▼                   │
│   ┌─────────────────────────────────────┐                 │
│   │           Event (事件)               │                 │
│   │  - type: 事件类型                    │                 │
│   │  - data: 事件数据                    │                 │
│   │  - timestamp: 时间戳                 │                 │
│   │  - source: 来源标识                  │                 │
│   └─────────────────────────────────────┘                 │
│                                                              │
│   ┌─────────────────────────────────────┐                 │
│   │         Handlers (处理器)           │                 │
│   │  _handlers: {                       │                 │
│   │    "player_joined": [handler1, ...],│                 │
│   │    "game_started": [handler2, ...]  │                 │
│   │  }                                  │                 │
│   │  _wildcard_handlers: [handler3, ...]│                 │
│   └─────────────────────────────────────┘                 │
└─────────────────────────────────────────────────────────────┘
```

### 1.4 职责分离

| 组件 | 职责 |
|------|------|
| **发布者** | 产生事件，调用 `publish()` 发布 |
| **MessageBus** | 管理订阅关系，分发事件给处理器 |
| **订阅者** | 注册处理器，响应特定类型的事件 |

---

## 二、事件类型

### 2.1 预定义事件类型

```python
class EventType(Enum):
    # 游戏生命周期事件
    GAME_CREATED = "game_created"
    GAME_STARTED = "game_started"
    GAME_FINISHED = "game_finished"
    GAME_DESTROYED = "game_destroyed"
    
    # 玩家事件
    PLAYER_JOINED = "player_joined"
    PLAYER_LEFT = "player_left"
    PLAYER_READY = "player_ready"
    
    # 游戏流程事件
    TURN_STARTED = "turn_started"
    TURN_ENDED = "turn_ended"
    ACTION_EXECUTED = "action_executed"
    
    # 系统事件
    CONNECTION_LOST = "connection_lost"
    ERROR = "error"
```

### 2.2 事件类型说明

| 事件类型 | 说明 | 典型数据 |
|----------|------|----------|
| `GAME_CREATED` | 游戏创建 | `game_id`, `game_type`, `config` |
| `GAME_STARTED` | 游戏开始 | `game_id`, `start_time` |
| `GAME_FINISHED` | 游戏结束 | `game_id`, `result`, `winner` |
| `GAME_DESTROYED` | 游戏销毁 | `game_id`, `reason` |
| `PLAYER_JOINED` | 玩家加入 | `game_id`, `player_id`, `role` |
| `PLAYER_LEFT` | 玩家离开 | `game_id`, `player_id`, `reason` |
| `PLAYER_READY` | 玩家准备 | `game_id`, `player_id` |
| `TURN_STARTED` | 回合开始 | `game_id`, `turn_number`, `current_player` |
| `TURN_ENDED` | 回合结束 | `game_id`, `turn_number`, `actions` |
| `ACTION_EXECUTED` | 动作执行 | `game_id`, `player_id`, `action`, `result` |
| `CONNECTION_LOST` | 连接断开 | `game_id`, `player_id`, `reason` |
| `ERROR` | 错误 | `game_id`, `error_code`, `message` |

---

## 三、核心类设计

### 3.1 Event 数据类

```python
@dataclass
class Event:
    """事件数据类"""
    type: str                    # 事件类型字符串
    data: Dict[str, Any]         # 事件数据字典
    timestamp: datetime          # 事件发生时间
    source: Optional[str] = None # 事件来源标识
```

**示例**：

```python
event = Event(
    type="player_joined",
    data={
        "game_id": "game-001",
        "player_id": "p1",
        "role": "player"
    },
    timestamp=datetime.now(),
    source="GameSession"
)
```

### 3.2 MessageBus 类

```python
class MessageBus:
    def __init__(self):
        # 特定类型的事件处理器
        self._handlers: Dict[str, List[EventHandler]] = {}
        # 通配符处理器（接收所有事件）
        self._wildcard_handlers: List[EventHandler] = []
```

**属性说明**：

| 属性 | 类型 | 说明 |
|------|------|------|
| `_handlers` | `Dict[str, List[EventHandler]]` | 按事件类型分组的处理器 |
| `_wildcard_handlers` | `List[EventHandler]` | 接收所有事件的处理器 |

---

## 四、订阅与发布

### 4.1 订阅特定类型事件

```python
def subscribe(self, event_type: str, handler: EventHandler) -> None:
    """订阅特定类型的事件"""
    if event_type not in self._handlers:
        self._handlers[event_type] = []
    
    if handler not in self._handlers[event_type]:
        self._handlers[event_type].append(handler)
```

**使用示例**：

```python
# 创建消息总线
bus = MessageBus()

# 定义处理器
async def on_player_joined(event: Event):
    print(f"Player joined: {event.data['player_id']}")

# 订阅事件
bus.subscribe(EventType.PLAYER_JOINED.value, on_player_joined)
```

### 4.2 通配符订阅

```python
def subscribe_all(self, handler: EventHandler) -> None:
    """订阅所有事件"""
    if handler not in self._wildcard_handlers:
        self._wildcard_handlers.append(handler)
```

**使用示例**：

```python
# 定义通用处理器
async def log_all_events(event: Event):
    logger.info(f"Event: {event.type}, Data: {event.data}")

# 订阅所有事件
bus.subscribe_all(log_all_events)
```

### 4.3 取消订阅

```python
# 取消特定类型订阅
bus.unsubscribe("player_joined", on_player_joined)

# 取消通配符订阅
bus.unsubscribe_all(log_all_events)
```

### 4.4 发布事件

#### 并行发布（默认）

```python
async def publish(self, event: Event) -> None:
    """发布事件（并行执行所有处理器）"""
    handlers = []
    
    # 收集特定类型的处理器
    if event.type in self._handlers:
        handlers.extend(self._handlers[event.type])
    
    # 收集通配符处理器
    handlers.extend(self._wildcard_handlers)
    
    # 并行执行所有处理器
    tasks = [self._safe_execute(handler, event) for handler in handlers]
    await asyncio.gather(*tasks, return_exceptions=True)
```

#### 串行发布

```python
async def publish_sync(self, event: Event) -> None:
    """同步发布事件（串行执行处理器）"""
    handlers = []
    
    if event.type in self._handlers:
        handlers.extend(self._handlers[event.type])
    
    handlers.extend(self._wildcard_handlers)
    
    # 按顺序执行
    for handler in handlers:
        await self._safe_execute(handler, event)
```

**使用示例**：

```python
# 创建事件
event = Event(
    type=EventType.PLAYER_JOINED.value,
    data={"game_id": "g1", "player_id": "p1", "role": "player"}
)

# 发布事件
await bus.publish(event)
```

---

## 五、事件处理流程

### 5.1 完整流程

```
组件A (发布者)
    │
    │ await bus.publish(event)
    ▼
┌─────────────────────────────────────┐
│           MessageBus                │
│                                     │
│  1. 收集处理器                      │
│     - _handlers[event.type]         │
│     - _wildcard_handlers            │
│                                     │
│  2. 并行执行                        │
│     asyncio.gather(                 │
│       handler1(event),              │
│       handler2(event),              │
│       ...                           │
│     )                               │
│                                     │
│  3. 异常隔离                        │
│     _safe_execute()                 │
│     捕获异常，不影响其他处理器       │
└─────────────────────────────────────┘
    │
    ├──────────────┬──────────────┐
    ▼              ▼              ▼
┌────────┐   ┌────────┐   ┌────────┐
│组件B   │   │组件C   │   │组件D   │
│处理器1 │   │处理器2 │   │通配符  │
│(订阅者)│   │(订阅者)│   │处理器  │
└────────┘   └────────┘   └────────┘
```

### 5.2 异常处理

```python
async def _safe_execute(self, handler: EventHandler, event: Event) -> None:
    """安全执行事件处理器"""
    try:
        await handler(event)
    except Exception as e:
        logger.error(
            f"Error executing handler for event {event.type}: {e}",
            exc_info=True
        )
```

**特点**：
- 每个处理器独立执行
- 一个处理器出错不影响其他处理器
- 异常被捕获并记录

---

## 六、便捷方法

MessageBus 提供了一系列便捷方法用于发布常见事件：

### 6.1 游戏生命周期事件

```python
# 发布游戏创建事件
await bus.publish_game_created(
    game_id="game-001",
    game_type="guess-number-pro",
    config={"max_rounds": 10}
)

# 发布游戏开始事件（需要在 EventType 中添加）
await bus.publish(Event(
    type=EventType.GAME_STARTED.value,
    data={"game_id": "game-001", "start_time": datetime.now().isoformat()}
))
```

### 6.2 玩家事件

```python
# 发布玩家加入事件
await bus.publish_player_joined(
    game_id="game-001",
    player_id="p1",
    role="player"
)

# 发布玩家离开事件
await bus.publish_player_left(
    game_id="game-001",
    player_id="p1",
    reason="disconnected"
)
```

### 6.3 系统事件

```python
# 发布连接断开事件
await bus.publish_connection_lost(
    game_id="game-001",
    player_id="p1",
    reason="timeout"
)

# 发布错误事件
await bus.publish_error(
    game_id="game-001",
    error_code="INVALID_ACTION",
    message="Invalid action type",
    details={"action": "unknown_action"}
)
```

---

## 七、全局单例

### 7.1 获取全局实例

```python
from app.core.message_bus import get_message_bus

# 获取全局消息总线
bus = get_message_bus()
```

### 7.2 设置全局实例

```python
from app.core.message_bus import set_message_bus

# 设置自定义消息总线（用于测试）
custom_bus = MessageBus()
set_message_bus(custom_bus)
```

### 7.3 重置全局实例

```python
from app.core.message_bus import reset_message_bus

# 重置全局消息总线（测试清理）
reset_message_bus()
```

---

## 八、当前使用位置

消息总线在以下位置被使用：

### 8.1 GameManager

`backend/app/core/game_manager.py`

- **初始化**：`GameManager` 接收 `message_bus` 参数，使用全局单例
- **发布游戏创建事件**：创建游戏会话时发布 `GAME_CREATED` 事件
- **发布游戏销毁事件**：销毁游戏会话时发布 `GAME_DESTROYED` 事件

```python
class GameManager:
    def __init__(self, message_bus: Optional[MessageBus] = None, ...):
        self.message_bus = message_bus or get_message_bus()
    
    async def create_game_session(self, ...):
        # ...
        await self.message_bus.publish(Event(
            type=EventType.GAME_CREATED,
            data={"game_id": game_id, ...}
        ))
```

### 8.2 RoomManager

`backend/app/core/room_manager.py`

- **发布玩家加入事件**：玩家连接时调用 `publish_player_joined()`
- **发布玩家离开事件**：玩家断开时调用 `publish_player_left()`

```python
class RoomManager:
    async def add_connection(self, player_id: str, websocket: WebSocket):
        # ...
        await self.message_bus.publish_player_joined(
            self.game_id, player_id, "connected"
        )
    
    async def remove_connection(self, player_id: str, reason: str):
        # ...
        await self.message_bus.publish_player_left(
            self.game_id, player_id, reason
        )
```

### 8.3 便捷方法定义

`backend/app/core/message_bus.py`

以下便捷方法在 `MessageBus` 类中定义，但当前主要被内部使用：

| 方法 | 用途 | 当前使用者 |
|------|------|------------|
| `publish_game_created()` | 发布游戏创建事件 | `GameManager` |
| `publish_player_joined()` | 发布玩家加入事件 | `RoomManager` |
| `publish_player_left()` | 发布玩家离开事件 | `RoomManager` |
| `publish_connection_lost()` | 发布连接断开事件 | 预留 |
| `publish_error()` | 发布错误事件 | 预留 |

### 8.4 预留扩展点

当前消息总线已预留以下扩展场景（尚未实现订阅者）：

- **日志记录**：可订阅所有事件进行统一日志记录
- **统计分析**：可订阅游戏事件进行数据统计
- **监控告警**：可订阅错误事件进行异常监控
- **数据持久化**：可将游戏事件保存到数据库用于审计

---

## 九、注意事项

### 9.1 处理器性能

- 处理器应尽量轻量，避免长时间阻塞
- 耗时操作应使用异步或放入后台任务
- 避免在处理器中进行同步 I/O 操作

### 9.2 事件顺序

- 默认并行执行，不保证处理器执行顺序
- 需要顺序保证时使用 `publish_sync()`
- 同一事件类型的多个处理器执行顺序不确定

### 9.3 内存管理

- 及时取消不再需要的订阅，避免内存泄漏
- 通配符订阅会接收所有事件，注意性能影响
- 长时间运行的应用应定期清理无效处理器

### 9.4 循环依赖

```python
# 避免处理器中再次发布事件导致循环
async def handler(event: Event):
    # 错误：可能导致无限循环
    await bus.publish(Event(type="another_event", data={}))

# 正确：使用条件判断或标记
async def handler(event: Event):
    if not event.data.get("processed"):
        await bus.publish(Event(
            type="another_event",
            data={"processed": True}
        ))
```

---

## 十、相关文档

- [game-session.md](game-session.md) - GameSession 系统
- [room-manager.md](../files-overview.md#room_managerpy) - 房间管理器
- [message_bus.py](../files-overview.md#message_buspy) - 消息总线模块

---

*文档版本: 2026-04-05*
