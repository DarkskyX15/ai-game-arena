# 游戏模块实现指南

> **阶段**: 4. 实现阶段  
> **目标**: 将设计文档转化为实际代码

---

## 概述

本指南帮助你根据前面阶段的设计文档，实际编写游戏模块的代码。我们将按照文件组织结构和编码规范，逐步实现各个组件。

---

## 文件结构

游戏模块的标准文件结构：

```
game-modules/{game_name}/
├── __init__.py              # 模块初始化
├── game.json                # 游戏配置文件
├── game.py                  # 游戏主类（实现 GameInterface）
├── state.py                 # 状态管理
├── actions.py               # 动作处理
├── types.py                 # 类型定义
├── docs/                    # 游戏文档
│   ├── game.md              # 游戏规则
│   ├── game-events.md       # 游戏事件
│   └── renderer.md          # Renderer 文档
└── files/                   # 前端文件
    ├── __init__.py          # Renderer 包初始化
    └── renderer.py          # Python Renderer
    └── visualizer.js        # 前端 Visualizer
```

---

## 实现顺序

建议按照以下顺序实现：

```
1. types.py      → 定义类型和枚举
2. state.py      → 实现状态管理
3. actions.py    → 实现动作处理
4. game.py       → 实现 GameInterface
5. files/renderer.py    → 实现 Renderer
6. files/visualizer.js  → 实现 Visualizer
7. game.json     → 编写配置文件
8. docs/         → 编写游戏文档
```

---

## 1. types.py - 类型定义

### 职责
定义游戏中使用的所有类型、枚举和数据类。

### 可能的内容

```python
from enum import Enum
from dataclasses import dataclass
from typing import Dict, Any, List, Optional

# 游戏状态枚举
class GameStatus(str, Enum):
    WAITING = "waiting"
    PLAYING = "playing"
    FINISHED = "finished"

# 回合状态枚举（如果需要）
class RoundStatus(str, Enum):
    THINKING = "thinking"
    RESULT = "result"

# 玩家信息数据类
@dataclass
class PlayerInfo:
    id: str
    user_id: str
    nickname: str
    wins: int = 0
    is_connected: bool = True
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "nickname": self.nickname,
            "wins": self.wins,
            "is_connected": self.is_connected
        }

# 游戏配置数据类
@dataclass
class GameConfig:
    """游戏配置 - 对应 game_rule.md 中定义的可配置项"""
    # 随机数范围配置
    min_number: int = 1
    max_number: int = 100
    # 游戏流程配置
    max_guesses: int = 20
    target_wins: int = 3
    # 范围衰减配置
    range_decrease_enabled: bool = True
    range_decrease_value: int = 10
    
    @classmethod
    def from_dict(cls, config: Dict[str, Any]) -> "GameConfig":
        """从字典创建配置对象 - 使用 game.json 中的默认值"""
        return cls(
            min_number=config.get("min_number", 1),
            max_number=config.get("max_number", 100),
            max_guesses=config.get("max_guesses", 20),
            target_wins=config.get("target_wins", 3),
            range_decrease_enabled=config.get("range_decrease_enabled", True),
            range_decrease_value=config.get("range_decrease_value", 10)
        )
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "min_number": self.min_number,
            "max_number": self.max_number,
            "max_guesses": self.max_guesses,
            "target_wins": self.target_wins,
            "range_decrease_enabled": self.range_decrease_enabled,
            "range_decrease_value": self.range_decrease_value
        }
    
    def validate(self) -> None:
        """验证配置合法性 - 对应 game_logic.md 中的配置验证规则"""
        if self.min_number >= self.max_number:
            raise ValueError("min_number must be less than max_number")
        if self.max_guesses < 1:
            raise ValueError("max_guesses must be at least 1")
        if self.target_wins < 1:
            raise ValueError("target_wins must be at least 1")
        if self.range_decrease_value >= (self.max_number - self.min_number) // 2:
            raise ValueError("range_decrease_value is too large")
```

### 参考实现

[guess_number/types.py](../../game-modules/guess_number/types.py)

---

## 2. state.py - 状态管理

### 职责
管理游戏状态的存储、更新和序列化。

### 实现模板

```python
import logging
from typing import Dict, Any, List, Optional

from .types import GameStatus, PlayerInfo, GameConfig

logger = logging.getLogger(__name__)


class GameState:
    """游戏状态管理类"""
    
    def __init__(self, game_id: str):
        self.game_id = game_id
        self.status = GameStatus.WAITING
        self.players: List[PlayerInfo] = []
        self.config: Optional[GameConfig] = None
        # 添加游戏特定的状态...
    
    def setup(self, config: GameConfig) -> None:
        """设置游戏配置"""
        self.config = config
        logger.info(f"Game {self.game_id} configured: {config}")
    
    def add_player(self, player_id: str, user_id: str, nickname: str) -> bool:
        """添加玩家"""
        if len(self.players) >= 2:  # 根据游戏调整
            return False
        
        player = PlayerInfo(
            id=player_id,
            user_id=user_id,
            nickname=nickname
        )
        self.players.append(player)
        return True
    
    def to_dict(self) -> Dict[str, Any]:
        """序列化为字典"""
        return {
            "game_id": self.game_id,
            "status": self.status.value,
            "players": [p.to_dict() for p in self.players],
            "config": self.config.to_dict() if self.config else None,
            # 添加游戏特定的状态...
        }
```

### 参考实现

[guess_number/state.py](../../game-modules/guess_number/state.py)

---

## 3. actions.py - 动作处理

### 职责
处理游戏特定的玩家动作。

### 实现模板

```python
import logging
from typing import Dict, Any, Tuple

from .state import GameState

logger = logging.getLogger(__name__)


class ActionHandler:
    """动作处理器基类"""
    
    def __init__(self, state: GameState):
        self.state = state


class GuessHandler(ActionHandler):
    """猜测动作处理器"""
    
    def validate(self, player_id: str, number: int) -> Tuple[bool, str]:
        """验证猜测是否合法"""
        # 检查是否轮到该玩家
        # 检查数字范围
        # 返回 (是否合法, 错误信息)
        pass
    
    def execute(self, player_id: str, number: int) -> Dict[str, Any]:
        """执行猜测"""
        # 比较数字
        # 更新状态
        # 返回结果
        pass
```

### 参考实现

[guess_number/actions.py](../../game-modules/guess_number/actions.py)

---

## 4. game.py - 游戏主类

### 职责
实现 `GameInterface` 接口，整合状态管理和动作处理。

### 实现模板

```python
import logging
from typing import Dict, Any

from aiga_bricks import GameInterface

from .types import GameStatus, GameConfig
from .state import GameState
from .actions import GuessHandler

logger = logging.getLogger(__name__)


class MyGame(GameInterface):
    """游戏主类"""
    
    def __init__(self, game_id: str):
        super().__init__(game_id)
        self.state = GameState(game_id)
        self.guess_handler = GuessHandler(self.state)
    
    def setup(self, config: Dict[str, Any]) -> None:
        """设置游戏配置"""
        game_config = GameConfig.from_dict(config)
        # 验证游戏配置 ...
        self.state.setup(game_config)
    
    def get_state(self) -> Dict[str, Any]:
        """获取游戏状态"""
        return self.state.to_dict()
    
    async def initialize(self) -> bool:
        """初始化游戏"""
        self.state.status = GameStatus.WAITING
        return True
    
    def is_game_over(self) -> bool:
        """检查游戏是否结束"""
        return self.state.status == GameStatus.FINISHED
    
    def is_full(self) -> bool:
        """检查是否满员"""
        return len(self.state.players) >= 2
    
    async def on_game_event(self, player_id: str, event_type: str, 
                           data: Dict[str, Any]) -> None:
        """处理游戏事件"""
        if event_type == "guess":
            await self._handle_guess(player_id, data)
        else:
            logger.warning(f"Unknown event type: {event_type}")
    
    async def _handle_guess(self, player_id: str, data: Dict[str, Any]) -> None:
        """处理猜测事件"""
        number = data.get("number")
        
        # 验证
        valid, error = self.guess_handler.validate(player_id, number)
        if not valid:
            await self.emit_game_event(player_id, "error", {"message": error})
            return
        
        # 执行
        result = self.guess_handler.execute(player_id, number)
        
        # 广播结果
        await self.emit_game_event("*", "guess_result", result)
        
        # 触发状态同步
        await self.notify_state_changed()
    
    async def on_system_event(self, event_type: str, 
                             data: Dict[str, Any]) -> Dict[str, Any]:
        """处理系统事件"""
        handlers = {
            "start_game": self._handle_start_game,
            "force_end": self._handle_force_end,
            "add_player": self._handle_add_player,
        }
        
        handler = handlers.get(event_type)
        if handler:
            return await handler(data)
        
        return {"success": False, "message": f"Unknown event: {event_type}"}
    
    async def _handle_start_game(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理开始游戏"""
        if len(self.state.players) < 2:
            return {"success": False, "message": "Not enough players"}
        
        self.state.status = GameStatus.PLAYING
        # 初始化游戏...
        
        await self.notify_state_changed(is_full=True)
        await self.emit_game_event("*", "game_started", {...})
        
        return {"success": True, "message": "Game started"}
```

### 参考实现

[guess_number/game.py](../../game-modules/guess_number/game.py)

---

## 5. files/renderer.py - Python Renderer

### 职责
实现 `RendererBase`，处理状态过滤和自然语言渲染。

### 实现模板

```python
from typing import Dict, Any, Optional
from aiga_client.renderer.base import RendererBase


class MyGameRenderer(RendererBase):
    """游戏渲染器"""
    
    def __init__(self, core):
        super().__init__(core)
        self._my_player_id = None
    
    async def initialize(self) -> None:
        """初始化"""
        self._my_player_id = self.player_id
        await self.emit_client_event("initialized", {
            "player_id": self._my_player_id
        })
    
    async def on_state_update(self, is_full: bool, state: Dict[str, Any], 
                             version: int) -> None:
        """处理状态更新"""
        # 过滤状态
        filtered = self._filter_state(state)
        
        # 生成描述
        description = self._render_to_text(filtered)
        
        # 发送事件
        await self.emit_client_event("state_update", {
            "description": description,
            "state": filtered,
            "version": version
        })
        
        # 检查是否需要动作
        if self._is_my_turn(filtered):
            await self.emit_client_event("action_request", {
                "action_type": "guess",
                "description": "轮到你了！"
            })
    
    async def on_game_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """处理游戏事件"""
        handlers = {
            "game_started": self._on_game_started,
            "guess_result": self._on_guess_result,
        }
        
        handler = handlers.get(event_type)
        if handler:
            await handler(data)
    
    async def handle_client_event(self, event_type: str, 
                                 data: Dict[str, Any]) -> None:
        """处理客户端事件"""
        if event_type == "guess":
            await self._handle_guess(data)
        else:
            await self.emit_client_event("error", {
                "message": f"Unknown event: {event_type}"
            })
    
    def _filter_state(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """过滤状态"""
        import copy
        filtered = copy.deepcopy(state)
        
        # 移除敏感信息
        if "secret" in filtered:
            del filtered["secret"]
        
        # 添加玩家特定信息
        # ...
        
        return filtered
    
    def _render_to_text(self, state: Dict[str, Any]) -> str:
        """渲染为自然语言"""
        lines = ["游戏状态:"]
        # ...
        return "\n".join(lines)
```

### 参考实现

[guess_number/files/renderer.py](../../game-modules/guess_number/files/renderer.py)

---

## 6. files/visualizer.js - 前端 Visualizer

### 职责
实现游戏的可视化界面。

### 实现模板

```javascript
class MyGameVisualizer {
  constructor() {
    this.container = null;
    this.context = null;
    this.gameState = null;
    this.elements = {};
  }

  initialize(container, context) {
    this.container = container;
    this.context = context;
    this.createUI();
    this.bindEvents();
    
    const { state, version } = context.getState();
    if (state) {
      this.onStateUpdate(true, state, version);
    }
  }

  cleanup() {
    if (this.container) {
      this.container.innerHTML = '';
    }
    this.elements = {};
    this.gameState = null;
  }

  onStateUpdate(isFull, state, version) {
    this.gameState = state;
    this.updateUI();
  }

  onGameEvent(eventType, data) {
    console.log(`[Game] Event: ${eventType}`, data);
    
    switch (eventType) {
      case 'game_started':
        this.showGameStarted(data);
        break;
      case 'guess_result':
        this.showGuessResult(data);
        break;
    }
  }

  createUI() {
    this.container.innerHTML = `
      <div class="my-game">
        <header>游戏标题</header>
        <div class="game-area"></div>
        <div class="input-area"></div>
      </div>
    `;
  }

  bindEvents() {
    // 绑定事件监听
  }

  updateUI() {
    if (!this.gameState) return;
    // 更新 UI
  }

  async sendAction(actionType, data) {
    await this.context.sendGameEvent(actionType, data);
  }
}

// 导出
if (typeof module !== 'undefined' && module.exports) {
  module.exports = MyGameVisualizer;
}
```

### 参考实现

[guess_number/files/visualizer.js](../../game-modules/guess_number/files/visualizer.js)

---

## 7. game.json - 配置文件

### 职责
定义游戏的基本信息和配置项。

### 配置模板

```json
{
    "type": "my-game",
    "name": "我的游戏",
    "description": "游戏描述",
    "module": "my_game",
    "version": "1.0.0",
    
    "extra": {
        "author": "Your Name",
        "license": "MIT",
        "tags": ["策略", "多人"]
    },
    
    "config": {
        "random_range": {
            "type": "group",
            "name": "随机范围",
            "description": "随机数的范围。",
            "values": {
                "min_number": {
                    "type": "int",
                    "name": "最小值",
                    "description": "随机数的下限。",
                    "default": 1
                },
                "max_number": {
                    "type": "int",
                    "name": "最大值",
                    "description": "随机数的上限。",
                    "default": 100
                }
            }
        },
        "max_guesses": {
            "type": "int",
            "name": "最大猜测次数",
            "description": "单轮中最多的猜测次数。",
            "default": 20
        },
        "target_wins": {
            "type": "int",
            "name": "目标胜场",
            "description": "需要赢得多少轮才能获胜。",
            "default": 3
        },
        "range_decrease": {
            "type": "group",
            "name": "范围衰减",
            "description": "每次轮后，范围减少的设置。",
            "values": {
                "enabled": {
                    "type": "bool",
                    "name": "是否启用",
                    "description": "是否启用范围衰减。",
                    "default": true
                },
                "value": {
                    "type": "int",
                    "name": "减少值",
                    "description": "范围减少的值。",
                    "default": 10
                }
            }
        }
    },
    
    "files": {
        "client": [
            {"path": "files/renderer.py", "type": "renderer"},
            {"path": "files/__init__.py", "type": "renderer"}
        ],
        "backend": [
            "__init__.py",
            "actions.py",
            "game.py",
            "state.py",
            "types.py"
        ]
    }
}
```

### 参考文档

[游戏配置规范](../../shared/game-config.md)

---

## 8. __init__.py - 模块初始化

### 游戏模块 __init__.py

```python
"""我的游戏模块"""

from .game import MyGame

__all__ = ["MyGame"]
```

### Renderer __init__.py

```python
"""Renderer 包"""

from .renderer import MyGameRenderer

__all__ = ["MyGameRenderer"]
```

---

## 编码规范

### Python 代码规范

1. **类型注解**: 使用类型注解提高代码可读性
2. **文档字符串**: 为类和方法编写文档字符串
3. **日志记录**: 使用 logging 模块记录重要事件
4. **错误处理**: 合理处理异常，提供有用的错误信息

### JavaScript 代码规范

1. **类定义**: 使用 ES6 类语法
2. **方法命名**: 使用驼峰命名法
3. **事件处理**: 使用 async/await 处理异步操作

---

## 调试技巧

### 后端调试

```python
# 启用调试日志
import logging
logging.basicConfig(level=logging.DEBUG)

# 在关键位置添加日志
logger.debug(f"Current state: {self.state}")
```

### 前端调试

```javascript
// 在 Visualizer 中添加日志
console.log('[Visualizer] State updated:', state);

// 查看发送的事件
console.log('[Visualizer] Sending event:', eventType, data);
```

---

## 测试检查清单

在提交游戏模块前，请确保：

- [ ] 游戏可以正常创建
- [ ] 玩家可以加入游戏
- [ ] 游戏可以正常开始
- [ ] 玩家动作可以正常处理
- [ ] 状态同步正常
- [ ] 游戏事件正常发送和接收
- [ ] Renderer 可以正确过滤状态
- [ ] Visualizer 可以正确显示
- [ ] 游戏可以正常结束

---

## 参考资源

| 资源 | 链接 |
|------|------|
| 猜数字完整实现 | [guess_number/](../../game-modules/guess_number/) |
| GameInterface 文档 | [game-interface.md](../../bricks/systems/game-interface.md) |
| RendererBase 源码 | [base.py](../../python-package/aiga-client/src/aiga_client/renderer/base.py) |
| Visualizer 类型 | [visualizer.ts](../../npm-package/aiga/types/src/visualizer.ts) |
| 游戏配置规范 | [game-config.md](../../shared/game-config.md) |

---

**最后更新**: 2026-04-09
