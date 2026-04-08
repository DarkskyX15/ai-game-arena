# Test Game 实现计划

## 概述

创建一个用于测试的简单游戏模块 `test_game`，包含完整的游戏逻辑和配套的 Python Renderer。该游戏用于验证后端游戏框架和 Python 客户端的集成功能。

## 游戏设计

### 游戏名称
**Number Guess** - 猜数字游戏

### 游戏规则
1. 系统随机生成一个 1-100 的数字
2. 两名玩家轮流猜测
3. 每次猜测后，系统提示"太大"或"太小"
4. 先猜中数字的玩家获胜

### 游戏状态结构
```json
{
    "game_id": "g_xxx",
    "status": "playing",
    "target_number": 42,
    "current_player": "p_xxx",
    "players": [
        {
            "player_id": "p_001",
            "nickname": "Player1",
            "guess_history": [50, 25],
            "is_winner": false
        },
        {
            "player_id": "p_002",
            "nickname": "Player2",
            "guess_history": [75],
            "is_winner": false
        }
    ],
    "turn_count": 3,
    "last_hint": "too_small",
    "winner": null
}
```

### 游戏事件类型

#### 1. `guess` - 提交猜测
**客户端发送:**
```json
{
    "type": "game_event",
    "payload": {
        "event_type": "guess",
        "data": {
            "number": 42
        }
    }
}
```

**服务器广播:**
```json
{
    "type": "game_event",
    "payload": {
        "event_type": "guess_result",
        "data": {
            "player_id": "p_001",
            "guess": 42,
            "result": "correct",
            "hint": "correct",
            "next_player": "p_002"
        }
    }
}
```

#### 2. `game_over` - 游戏结束
```json
{
    "type": "game_event",
    "payload": {
        "event_type": "game_over",
        "data": {
            "winner": "p_001",
            "target_number": 42,
            "total_turns": 5
        }
    }
}
```

## 文件结构

```
backend/games/test_game/
├── __init__.py              # 模块导出
├── game.py                  # 游戏核心逻辑
├── state.py                 # 游戏状态管理
├── actions.py               # 动作处理器
├── types.py                 # 类型定义
└── files/
    ├── renderer.py          # Python Renderer (供客户端下载)
    └── visualizer/          # Web 可视化器 (可选)
        ├── index.html
        ├── styles.css
        └── components.js
```

## 实现步骤

### Phase 1: 游戏核心模块

#### 1.1 types.py
定义游戏相关的类型和枚举：
- `GameStatus`: 游戏状态枚举 (waiting, playing, finished)
- `GuessResult`: 猜测结果枚举 (too_small, too_large, correct)
- `PlayerId`, `GameId`: 类型别名

#### 1.2 state.py
实现 `NumberGuessState` 类：
- 管理游戏状态（目标数字、玩家信息、回合数等）
- 提供 `to_dict()` 方法序列化状态
- 提供 `from_dict()` 方法反序列化
- 管理玩家加入和猜测历史

#### 1.3 actions.py
实现动作处理器：
- `GuessHandler`: 处理猜测逻辑
  - 验证猜测数字范围
  - 比较猜测与目标数字
  - 更新玩家猜测历史
  - 判断游戏是否结束

#### 1.4 game.py
实现 `NumberGuessGame` 类：
- 继承 `GameInterface`
- 实现 `get_state()`: 返回完整状态
- 实现 `get_player_state(player_id)`: 返回玩家视角状态
- 实现 `add_player()`: 添加玩家
- 实现 `on_game_event()`: 处理游戏事件
- 实现 `on_system_event()`: 处理系统事件

### Phase 2: Python Renderer

#### 2.1 renderer.py
实现 `NumberGuessRenderer` 类：
- 继承 `RendererBase`
- 实现 `on_game_event()`: 处理游戏事件
  - `guess_result`: 解析猜测结果，通知用户
  - `game_over`: 通知游戏结束
- 实现 `on_state_update()`: 处理状态更新
  - 解析游戏状态
  - 如果是当前玩家回合，通知用户行动
- 实现 `handle_client_event()`: 处理用户事件
  - `guess`: 验证并发送猜测到服务器

### Phase 3: 注册和配置

#### 3.1 注册游戏工厂
在 `app/games/__init__.py` 中：
```python
from app.core.game_manager import game_manager
from .test_game.game import NumberGuessGame

game_manager.register_game_factory("test_game", NumberGuessGame)
```

#### 3.2 创建 Manifest
创建 `backend/games/test_game/manifest.json`：
```json
{
    "game_type": "test_game",
    "version": 1,
    "files": [
        {
            "type": "renderer",
            "path": "files/renderer.py",
            "real_name": "renderer.py"
        }
    ]
}
```

### Phase 4: 测试

#### 4.1 单元测试
- 测试状态管理
- 测试猜测逻辑
- 测试游戏结束条件

#### 4.2 集成测试
- 使用 Python 客户端连接测试
- 测试完整游戏流程
- 测试状态同步

## 技术细节

### 游戏状态同步
- 每次猜测后触发全量状态更新
- 使用 `notify_state_changed(is_full=True)`

### 事件流
```
1. 玩家A连接 -> authenticated -> 等待玩家B
2. 玩家B连接 -> authenticated -> 游戏开始 -> state_full
3. 玩家A猜测 -> guess -> guess_result -> state_full
4. 玩家B猜测 -> guess -> guess_result -> state_full
5. 猜中 -> game_over -> state_full
```

### Renderer 事件处理
```python
async def on_game_event(self, event_type: str, data: dict) -> None:
    if event_type == "guess_result":
        # 显示猜测结果
        self.emit_client_event("guess_result", data)
        
    elif event_type == "game_over":
        # 显示游戏结束
        self.emit_client_event("game_over", data)

async def on_state_update(self, is_full: bool, state: dict, version: int) -> None:
    # 检查是否轮到当前玩家
    if state.get("current_player") == self.player_id:
        self.emit_client_event("your_turn", state)

async def handle_client_event(self, event_type: str, data: dict) -> None:
    if event_type == "guess":
        # 验证猜测范围
        number = data.get("number")
        if 1 <= number <= 100:
            await self.send_game_event("guess", {"number": number})
        else:
            self.emit_client_event("error", {"message": "Number must be 1-100"})
```

## 时间安排

| 阶段 | 预计时间 | 复杂度 |
|------|---------|--------|
| Phase 1: 游戏核心 | 2-3 小时 | 中 |
| Phase 2: Renderer | 1-2 小时 | 中 |
| Phase 3: 注册配置 | 0.5 小时 | 低 |
| Phase 4: 测试 | 1-2 小时 | 中 |
| **总计** | **5-7.5 小时** | - |

## 依赖关系

### 后端依赖
- `app.core.game_manager.GameInterface`
- `app.core.game_manager.GameSession`
- `app.models.messages.create_game_event_message`

### 客户端依赖
- `aiga_client.renderer.base.RendererBase`
- `aiga_client.core.client.AgentClientCore`

## 注意事项

1. **状态过滤**: Renderer 应该根据玩家视角过滤敏感信息（如目标数字）
2. **错误处理**: 游戏逻辑需要处理无效输入（如重复猜测、越界数字）
3. **并发安全**: 游戏状态修改需要考虑并发安全
4. **测试覆盖**: 需要覆盖正常流程和异常流程

## 后续扩展

- 支持不同难度（范围变化）
- 支持多人游戏（超过2人）
- 添加计时限制
- 添加排行榜
