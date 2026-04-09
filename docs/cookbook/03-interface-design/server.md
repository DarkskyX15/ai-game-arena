# 服务器接口设计指南

> **阶段**: 3.1 接口设计  
> **目标**: 设计游戏服务器端的接口实现，基于 GameInterface

---

## 概述

服务器接口设计是将游戏逻辑转化为代码实现的关键步骤。通过实现 `GameInterface` 抽象基类，游戏模块可以与 AIGA 平台无缝集成。

---

## GameInterface 接口详解

### 接口源码

[game_interface.py](../../python-package/aiga-bricks/aiga_bricks/game_interface.py)

```python
class GameInterface(ABC):
    """游戏接口基类 - 所有游戏模块必须实现此接口"""
    
    def __init__(self, game_id: str) -> None:
        self.game_id = game_id
        self.on_state_changed: Optional[StateChangedCallback] = None
        self.send_game_event: Optional[SendGameEventMethod] = None
        self.on_remove_player: Optional[Callable[[str], Awaitable[None]]] = None
```

---

## 必须实现的方法

### 1. setup(config)

**源码**: [game_interface.py#L60-L72](../../python-package/aiga-bricks/aiga_bricks/game_interface.py#L60-L72)

```python
@abstractmethod
def setup(self, config: Dict[str, Any]) -> None:
    """
    设置游戏配置
    
    由 GameManager.create_game 调用，用于将配置应用于游戏。
    子类在此方法中初始化游戏特定的配置。
    
    Args:
        config: 游戏配置字典（来自 game.json 和用户设置）
    """
    pass
```

**设计要点**:
- 解析配置字典
- 初始化游戏参数
- 验证配置合法性

**示例**:
```python
def setup(self, config: Dict[str, Any]) -> None:
    self.config = GameConfig(
        min_number=config.get("min_number", 1),
        max_number=config.get("max_number", 100),
        max_guesses=config.get("max_guesses", 20)
    )
```

---

### 2. get_state()

**源码**: [game_interface.py#L74-L82](../../python-package/aiga-bricks/aiga_bricks/game_interface.py#L74-L82)

```python
@abstractmethod
def get_state(self) -> Dict[str, Any]:
    """
    获取当前游戏状态
    
    Returns:
        Dict[str, Any]: 完整的游戏状态字典
    """
    pass
```

**设计要点**:
- 返回完整的游戏状态（包含敏感信息）
- 状态结构应与 game_state.md 设计一致
- 确保状态可序列化为 JSON

**示例**:
```python
def get_state(self) -> Dict[str, Any]:
    return {
        "game_id": self.game_id,
        "status": self.status.value,
        "players": [p.to_dict() for p in self.players],
        "config": self.config.to_dict(),
        "round_state": self.round_state.to_dict() if self.round_state else None
    }
```

---

### 3. on_game_event(player_id, event_type, data)

**源码**: [game_interface.py#L84-L95](../../python-package/aiga-bricks/aiga_bricks/game_interface.py#L84-L95)

```python
@abstractmethod
async def on_game_event(self, player_id: str, event_type: str, data: Dict[str, Any]) -> None:
    """
    处理游戏事件 (RPC)
    
    处理来自玩家的游戏事件，如行动提交、物品使用等。
    
    Args:
        player_id: 发送事件的玩家ID
        event_type: 事件类型
        data: 事件数据
    """
    pass
```

**设计要点**:
- 使用事件分发模式处理不同类型的事件
- 验证事件合法性（是否是该玩家的回合等）
- 更新游戏状态
- 触发状态同步
- 发送游戏事件通知

**示例**:
```python
async def on_game_event(self, player_id: str, event_type: str, data: Dict[str, Any]) -> None:
    if event_type == "guess":
        await self._handle_guess(player_id, data)
    else:
        logger.warning(f"Unknown event type: {event_type}")

async def _handle_guess(self, player_id: str, data: Dict[str, Any]) -> None:
    number = data.get("number")
    # 验证...
    # 处理...
    # 发送事件...
    await self.emit_game_event("*", "guess_result", {...})
    # 触发状态同步
    await self.notify_state_changed()
```

---

### 4. on_system_event(event_type, data)

**源码**: [game_interface.py#L97-L114](../../python-package/aiga-bricks/aiga_bricks/game_interface.py#L97-L114)

```python
@abstractmethod
async def on_system_event(self, event_type: str, data: Dict[str, Any]) -> Dict[str, Any]:
    """
    处理系统控制事件
    
    Args:
        event_type: 系统事件类型
        data: 事件数据
        
    Returns:
        Dict[str, Any]: 处理结果，格式：
        {
            "success": bool,
            "message": str,
        }
    """
    pass
```

**标准系统事件**:

| 事件 | 说明 | 返回值 |
|------|------|--------|
| `start_game` | 开始游戏 | `{"success": bool, "message": str}` |
| `force_end` | 强制结束 | `{"success": bool, "message": str}` |
| `add_player` | 添加玩家 | `{"success": bool, "message": str}` |
| `kick_player` | 踢出玩家 | `{"success": bool, "message": str}` |
| `player_disconnect` | 玩家断线 | `{"success": bool, "message": str}` |
| `force_stop` | 强制停止 | `{"success": bool, "message": str}` |

**示例**:
```python
async def on_system_event(self, event_type: str, data: Dict[str, Any]) -> Dict[str, Any]:
    handlers = {
        "start_game": self._handle_start_game,
        "force_end": self._handle_force_end,
        "add_player": self._handle_add_player,
    }
    
    handler = handlers.get(event_type)
    if handler:
        return await handler(data)
    
    return {"success": False, "message": f"Unknown system event: {event_type}"}
```

---

### 5. initialize()

**源码**: [game_interface.py#L116-L127](../../python-package/aiga-bricks/aiga_bricks/game_interface.py#L116-L127)

```python
@abstractmethod
async def initialize(self) -> bool:
    """
    初始化游戏
    
    在 GameSession.start() 时调用，用于初始化游戏逻辑。
    实际的"开始游戏"操作通过向游戏发送 start_game 类型的 system_event 触发。
    
    Returns:
        bool: 是否成功初始化
    """
    pass
```

**设计要点**:
- 初始化游戏内部状态
- 不直接开始游戏（等待 start_game 系统事件）
- 返回初始化是否成功

**示例**:
```python
async def initialize(self) -> bool:
    self.status = GameStatus.WAITING
    self.players = []
    self.round_state = None
    return True
```

---

### 6. is_game_over()

**源码**: [game_interface.py#L129-L136](../../python-package/aiga-bricks/aiga_bricks/game_interface.py#L129-L136)

```python
@abstractmethod
def is_game_over(self) -> bool:
    """
    检查游戏是否结束
    
    Returns:
        bool: 游戏是否已结束
    """
    pass
```

**示例**:
```python
def is_game_over(self) -> bool:
    return self.status == GameStatus.FINISHED
```

---

### 7. is_full()

**源码**: [game_interface.py#L138-L146](../../python-package/aiga-bricks/aiga_bricks/game_interface.py#L138-L146)

```python
@abstractmethod
def is_full(self) -> bool:
    """
    检查游戏是否已经满员
    
    Returns:
        bool: 如果玩家数达到最大值返回 True
    """
    pass
```

**示例**:
```python
def is_full(self) -> bool:
    return len(self.players) >= 2
```

---

## 回调辅助方法

### notify_state_changed(is_full)

**源码**: [game_interface.py#L148-L159](../../python-package/aiga-bricks/aiga_bricks/game_interface.py#L148-L159)

```python
async def notify_state_changed(self, is_full: bool = False) -> None:
    """
    通知状态变化，触发状态同步
    
    游戏逻辑在状态变化后调用此方法。
    
    Args:
        is_full: 是否发送全量状态（True=全量，False=增量）
    """
    if self.on_state_changed:
        await self.on_state_changed(is_full)
```

**使用场景**:
- 玩家行动后触发状态同步
- 回合切换时触发状态同步
- 游戏结束时触发全量同步

---

### emit_game_event(player_id, event_type, data)

**源码**: [game_interface.py#L161-L172](../../python-package/aiga-bricks/aiga_bricks/game_interface.py#L161-L172)

```python
async def emit_game_event(self, player_id: str, event_type: str, data: Dict[str, Any]) -> None:
    """
    发送游戏事件到指定玩家
    
    Args:
        player_id: 目标玩家ID ("*" 表示广播)
        event_type: 事件类型
        data: 事件数据
    """
    if self.send_game_event:
        await self.send_game_event(player_id, event_type, data)
```

**使用场景**:
- 广播游戏事件给所有玩家
- 发送特定事件给特定玩家

---

## 文档结构模板

```markdown
# {游戏名称} 服务器接口设计

## 1. 类结构设计

### 1.1 主类定义
```python
class {GameName}Game(GameInterface):
    def __init__(self, game_id: str):
        super().__init__(game_id)
        # 初始化属性
```

### 1.2 依赖模块
- state.py - 状态管理
- actions.py - 动作处理
- types.py - 类型定义

## 2. 方法实现设计

### 2.1 setup(config)
**职责**: {说明}
**实现逻辑**:
1. {步骤1}
2. {步骤2}

### 2.2 get_state()
**职责**: {说明}
**返回结构**: {结构}

### 2.3 on_game_event(player_id, event_type, data)
**职责**: {说明}
**事件处理表**:

| 事件类型 | 处理方法 | 说明 |
|----------|----------|------|
| {event} | {handler} | {说明} |

### 2.4 on_system_event(event_type, data)
**职责**: {说明}
**系统事件处理表**:

| 事件类型 | 处理方法 | 说明 |
|----------|----------|------|
| {event} | {handler} | {说明} |

### 2.5 initialize()
**职责**: {说明}
**初始化内容**:
- {内容1}
- {内容2}

### 2.6 is_game_over()
**判断逻辑**: {逻辑}

### 2.7 is_full()
**判断逻辑**: {逻辑}

## 3. 内部方法设计

### 3.1 {内部方法}
**职责**: {说明}
**参数**: {参数}
**返回值**: {返回值}
```

---

## 参考实现

### 猜数字游戏实现

完整源码: [guess_number/game.py](../../game-modules/guess_number/game.py)

---

## 下一步

完成服务器接口设计后，进入 [renderer.md](./renderer.md) 进行 Renderer 设计。

---

**参考**: [GameInterface 详细文档](../../bricks/systems/game-interface.md)
