# GameInterface 系统

> 游戏模块接口定义 - 游戏模块与后端之间的标准化契约

---

## 系统概述

**GameInterface** 是 AIGA 平台的核心接口定义，所有游戏模块必须继承此抽象基类并实现其抽象方法。它定义了游戏模块与后端服务之间的标准化通信契约。

### 设计目的

1. **标准化接口**: 统一游戏模块的开发规范
2. **解耦通信**: 游戏逻辑与通信机制分离
3. **支持回调**: 通过回调机制实现双向通信
4. **类型安全**: 使用 Python 类型提示确保接口一致性

### 核心思想

采用**对等体+RPC**的设计思想：
- `get_state()` - 状态查询（类似 getter）
- `on_game_event()` - 游戏事件处理（RPC 调用）
- `on_system_event()` - 系统事件处理（RPC 调用）
- `send_game_event()` - 发送游戏事件（RPC 调用）

---

## 接口定义

### 类定义

```python
class GameInterface(ABC):
    """
    游戏接口基类
    
    所有游戏模块必须实现此接口。
    
    采用对等体+RPC思想:
    - get_state: 获取当前状态
    - on_game_event: 处理游戏事件 (RPC)
    - on_system_event: 处理系统控制事件 (来自管理API)
    - send_game_event: 发送游戏事件到指定玩家
    
    回调机制说明:
    - on_state_changed: 状态变化时调用，触发状态同步
    - send_game_event: 发送 game_event 到指定玩家（由 GameSession 注入）
    
    这些回调由 GameSession 在初始化时注册。
    """
```

### 构造函数

```python
def __init__(self, game_id: str) -> None:
    """
    初始化游戏接口
    
    Args:
        game_id: 游戏唯一ID
    """
    self.game_id = game_id
    # 状态变化回调（由 GameSession 注册）
    self.on_state_changed: Optional[StateChangedCallback] = None
    
    # 发送 game_event 的方法（由 GameSession 注入）
    self.send_game_event: Optional[SendGameEventMethod] = None
    
    # 通知 GameSession 移除玩家的回调（由 GameSession 注入）
    self.on_remove_player: Optional[Callable[[str], Awaitable[None]]] = None
```

---

## 核心方法

### 1. setup - 游戏配置

```python
@abstractmethod
def setup(self, config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    设置游戏配置
    
    由 GameManager.create_game 调用，用于将配置应用于游戏。
    子类在此方法中初始化游戏特定的配置。
    
    Args:
        config: 游戏配置字典
        
    Returns:
        Optional[Dict[str, Any]]: 
            - 返回 None 表示配置成功
            - 返回 Dict 表示配置失败，返回的错误信息字典会被填充到外部的 details 字段中
    """
    pass
```

**说明**:
- 在游戏创建后调用
- 用于应用用户配置（如最大玩家数、游戏模式等）
- 子类应在此保存配置供后续使用
- 配置验证失败时返回包含错误信息的字典，成功时返回 None

**示例**:
```python
def setup(self, config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    try:
        self.max_players = config.get("max_players", 2)
        self.game_mode = config.get("mode", "standard")
        
        # 验证配置
        if self.max_players < 2:
            return {"field": "max_players", "error": "max_players must be >= 2"}
        
        return None  # 配置成功
    except Exception as e:
        return {"field": "config", "error": str(e)}
```

---

### 2. get_state - 获取状态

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

**说明**:
- 返回完整的游戏状态
- 用于状态同步（全量或增量）
- 状态结构由游戏模块定义

**示例**:
```python
def get_state(self) -> Dict[str, Any]:
    return {
        "players": self.players,
        "board": self.board,
        "current_turn": self.current_turn,
        "game_over": self.is_game_over()
    }
```

---

### 3. on_game_event - 处理游戏事件

```python
@abstractmethod
async def on_game_event(self, player_id: str, event_type: str, data: Dict[str, Any]) -> None:
    """
    处理游戏事件 (RPC)
    
    处理来自玩家的游戏事件，如行动提交、物品使用等。
    
    Args:
        player_id: 发送事件的玩家ID
        event_type: 事件类型 (如 "action_submit", "item_use")
        data: 事件数据
    """
    pass
```

**说明**:
- 异步方法，可以执行 I/O 操作
- 处理玩家发送的游戏事件
- 事件类型由游戏模块定义
- 处理后应调用 `notify_state_changed()` 触发状态同步

**示例**:
```python
async def on_game_event(self, player_id: str, event_type: str, data: Dict[str, Any]) -> None:
    if event_type == "action_submit":
        action = data.get("action")
        if self._is_valid_action(player_id, action):
            self._apply_action(player_id, action)
            # 触发状态同步
            await self.notify_state_changed()
```

---

### 4. on_system_event - 处理系统事件

```python
@abstractmethod
async def on_system_event(self, event_type: str, data: Dict[str, Any]) -> Dict[str, Any]:
    """
    处理系统控制事件 (来自管理API)
    
    处理来自管理 REST API 的控制命令，如强制暂停、踢出玩家等。
    
    Args:
        event_type: 系统事件类型 (如 "force_pause", "kick_player", "update_config")
        data: 事件数据
        
    Returns:
        Dict[str, Any]: 处理结果字典，格式：
        {
            "success": bool,
            "message": str,              # 结果或错误信息
        }
    """
    pass
```

**说明**:
- 处理来自管理 API 的系统控制事件
- 返回处理结果，包含 success 和 message 字段
- 支持的事件类型见下文"System Event"章节

**示例**:
```python
async def on_system_event(self, event_type: str, data: Dict[str, Any]) -> Dict[str, Any]:
    if event_type == "kick_player":
        player_id = data.get("player_id")
        if player_id in self.players:
            await self.notify_remove_player(player_id)
            return {"success": True, "message": f"Player {player_id} kicked"}
        return {"success": False, "message": "Player not found"}
    
    return {"success": False, "message": f"Unknown event: {event_type}"}
```

---

### 5. initialize - 初始化游戏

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

**说明**:
- 在游戏开始前调用
- 用于初始化游戏状态、棋盘等
- 返回布尔值表示是否成功

**示例**:
```python
async def initialize(self) -> bool:
    self.board = self._create_board()
    self.current_turn = 0
    self.players = []
    return True
```

---

### 6. is_game_over - 检查游戏结束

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

**说明**:
- 用于判断游戏是否结束
- 后端可以据此进行清理工作
- 游戏模块根据游戏规则实现

**示例**:
```python
def is_game_over(self) -> bool:
    return self.winner is not None or self.is_draw
```

---

### 7. is_full - 检查是否满员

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

**说明**:
- 用于判断是否可以接受新玩家
- 后端据此控制玩家加入

**示例**:
```python
def is_full(self) -> bool:
    return len(self.players) >= self.max_players
```

---

## 回调机制

### 回调函数类型定义

```python
StateChangedCallback = Callable[[bool], Awaitable[None]]
"""状态变化回调：通过 game.get_state() 自动获取最新状态"""

GameEventCallback = Callable[[str, str, Dict[str, Any]], Awaitable[None]]
"""游戏事件回调"""

SystemEventCallback = Callable[[str, Dict[str, Any]], Awaitable[Dict[str, Any]]]
"""系统事件回调"""

SendGameEventMethod = Callable[[str, str, Dict[str, Any]], Awaitable[None]]
"""发送游戏事件方法"""
```

### 回调属性

#### on_state_changed

```python
self.on_state_changed: Optional[StateChangedCallback] = None
```

**说明**:
- 由 `GameSession` 在初始化时注入
- 状态变化时调用，触发状态同步
- 参数 `is_full` 表示是否发送全量状态

**使用**:
```python
await self.notify_state_changed(is_full=False)  # 触发增量同步
```

---

#### send_game_event

```python
self.send_game_event: Optional[SendGameEventMethod] = None
```

**说明**:
- 由 `GameSession` 在初始化时注入
- 用于向指定玩家发送游戏事件
- 参数: `(player_id, event_type, data)`

**使用**:
```python
await self.emit_game_event("player_1", "your_turn", {"timeout": 30})
```

---

#### on_remove_player

```python
self.on_remove_player: Optional[Callable[[str], Awaitable[None]]] = None
```

**说明**:
- 由 `GameSession` 在初始化时注入
- 通知 `GameSession` 从 players 列表中移除玩家
- 参数: `player_id`

**使用**:
```python
await self.notify_remove_player("player_1")
```

---

## System Event

### 支持的系统事件类型

| 事件类型 | 说明 | 数据字段 |
|---------|------|---------|
| `add_player` | 添加玩家 | `player_id`, `player_info` |
| `player_disconnect` | 玩家断线 | `player_id` |
| `start_game` | 开始游戏 | - |
| `force_stop` | 强制停止 | `reason` |
| `force_end` | 强制结束 | `reason` |
| `force_pause` | 强制暂停 | - |
| `kick_player` | 踢出玩家 | `player_id` |
| `update_config` | 更新配置 | `config` |

### 事件处理示例

```python
async def on_system_event(self, event_type: str, data: Dict[str, Any]) -> Dict[str, Any]:
    handlers = {
        "add_player": self._handle_add_player,
        "start_game": self._handle_start_game,
        "kick_player": self._handle_kick_player,
        "update_config": self._handle_update_config,
    }
    
    handler = handlers.get(event_type)
    if handler:
        return await handler(data)
    
    return {"success": False, "message": f"Unknown event: {event_type}"}

async def _handle_add_player(self, data: Dict[str, Any]) -> Dict[str, Any]:
    player_id = data.get("player_id")
    if self.is_full():
        return {"success": False, "message": "Game is full"}
    
    self.players.append(player_id)
    await self.notify_state_changed()
    return {"success": True, "message": f"Player {player_id} added"}

async def _handle_start_game(self, data: Dict[str, Any]) -> Dict[str, Any]:
    if len(self.players) < 2:
        return {"success": False, "message": "Not enough players"}
    
    self.game_started = True
    await self.notify_state_changed(is_full=True)
    return {"success": True, "message": "Game started"}
```

---

## 辅助方法

### notify_state_changed

```python
async def notify_state_changed(self, is_full: bool = False) -> None:
    """
    通知状态变化，触发状态同步
    
    游戏逻辑在状态变化后调用此方法。
    回调函数会自动调用 get_state() 获取最新状态。
    
    Args:
        is_full: 是否发送全量状态（True=全量，False=增量）
    """
    if self.on_state_changed:
        await self.on_state_changed(is_full)
```

---

### emit_game_event

```python
async def emit_game_event(self, player_id: str, event_type: str, data: Dict[str, Any]) -> None:
    """
    发送游戏事件到指定玩家 (RPC)
    
    Args:
        player_id: 目标玩家ID ("*" 表示广播)
        event_type: 事件类型
        data: 事件数据
    """
    if self.send_game_event:
        await self.send_game_event(player_id, event_type, data)
```

---

### notify_remove_player

```python
async def notify_remove_player(self, player_id: str) -> None:
    """
    通知 GameSession 移除玩家
    
    游戏逻辑在需要移除玩家时调用此方法，
    通过回调通知 GameSession 从 players 列表中移除。
    
    Args:
        player_id: 要移除的玩家ID
    """
    if self.on_remove_player:
        await self.on_remove_player(player_id)
```

---

## 实现示例

### 完整游戏模块示例

```python
from aiga_bricks import GameInterface
from typing import Dict, Any, Optional

class TicTacToeGame(GameInterface):
    """井字棋游戏实现"""
    
    def __init__(self, game_id: str):
        super().__init__(game_id)
        self.board = [[None] * 3 for _ in range(3)]
        self.players = []
        self.current_turn = 0
        self.winner = None
        self.max_players = 2
    
    def setup(self, config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        self.max_players = config.get("max_players", 2)
        # 验证配置
        if self.max_players < 2:
            return {"field": "max_players", "error": "max_players must be >= 2"}
        return None  # 配置成功
    
    def get_state(self) -> Dict[str, Any]:
        return {
            "board": self.board,
            "players": self.players,
            "current_turn": self.current_turn,
            "winner": self.winner,
            "game_over": self.is_game_over()
        }
    
    async def on_game_event(self, player_id: str, event_type: str, data: Dict[str, Any]) -> None:
        if event_type == "move":
            row = data.get("row")
            col = data.get("col")
            
            if self._is_valid_move(player_id, row, col):
                self.board[row][col] = self.players.index(player_id)
                self._check_winner()
                self.current_turn = 1 - self.current_turn
                await self.notify_state_changed()
    
    async def on_system_event(self, event_type: str, data: Dict[str, Any]) -> Dict[str, Any]:
        if event_type == "add_player":
            return await self._handle_add_player(data)
        elif event_type == "start_game":
            return await self._handle_start_game(data)
        return {"success": False, "message": f"Unknown event: {event_type}"}
    
    async def initialize(self) -> bool:
        self.board = [[None] * 3 for _ in range(3)]
        self.current_turn = 0
        self.winner = None
        return True
    
    def is_game_over(self) -> bool:
        return self.winner is not None or self._is_board_full()
    
    def is_full(self) -> bool:
        return len(self.players) >= self.max_players
    
    # 辅助方法
    def _is_valid_move(self, player_id: str, row: int, col: int) -> bool:
        return (0 <= row < 3 and 0 <= col < 3 and 
                self.board[row][col] is None and
                not self.is_game_over())
    
    def _check_winner(self):
        # 检查行、列、对角线
        pass
    
    def _is_board_full(self) -> bool:
        return all(cell is not None for row in self.board for cell in row)
```

---

## 最佳实践

### 1. 状态管理

- 在 `get_state()` 中返回完整状态
- 状态变化后调用 `notify_state_changed()`
- 使用 `is_full` 参数控制全量/增量同步

### 2. 事件处理

- 游戏事件使用 `on_game_event()` 处理
- 系统事件使用 `on_system_event()` 处理
- 始终返回标准格式的结果字典

### 3. 错误处理

- 验证输入数据的有效性
- 返回清晰的错误信息
- 不要抛出异常，使用返回值表示错误

### 4. 回调使用

- 检查回调是否为 None 再调用
- 使用辅助方法简化回调调用
- 不要直接操作回调属性

---

## 相关文档

| 文档 | 说明 |
|------|------|
| [../README.md](../README.md) | 模块概览 |
| [../files-overview.md](../files-overview.md) | 代码文件概览 |
| [../important-systems.md](../important-systems.md) | 重要系统说明 |

---

*文档版本: 2026-04-15*
