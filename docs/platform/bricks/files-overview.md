# aiga-bricks 文件概览

> 代码文件目录、功能说明和文件间引用关系

---

## 文件目录总览

```
python-package/aiga-bricks/
├── aiga_bricks/
│   ├── __init__.py          # 包初始化，导出公共接口
│   └── game_interface.py    # GameInterface 抽象基类定义
├── setup.py                 # 包配置
└── README.md                # 包说明
```

---

## 核心文件

### game_interface.py

**路径**: `aiga_bricks/game_interface.py`

**功能**: 定义 `GameInterface` 抽象基类，是游戏模块和后端之间的接口契约。

**主要内容**:

| 定义 | 类型 | 说明 |
|------|------|------|
| `GameInterface` | 抽象基类 | 游戏模块必须实现的接口 |
| `StateChangedCallback` | 类型别名 | 状态变化回调函数类型 |
| `GameEventCallback` | 类型别名 | 游戏事件回调函数类型 |
| `SystemEventCallback` | 类型别名 | 系统事件回调函数类型 |
| `SendGameEventMethod` | 类型别名 | 发送游戏事件方法类型 |

**核心方法**:

- `setup(config)` - 设置游戏配置
- `get_state()` - 获取当前游戏状态
- `on_game_event(player_id, event_type, data)` - 处理游戏事件
- `on_system_event(event_type, data)` - 处理系统事件
- `initialize()` - 初始化游戏
- `is_game_over()` - 检查游戏是否结束
- `is_full()` - 检查是否满员

**回调属性**:

- `on_state_changed` - 状态变化回调（由 GameSession 注入）
- `send_game_event` - 发送游戏事件方法（由 GameSession 注入）
- `on_remove_player` - 移除玩家回调（由 GameSession 注入）

**辅助方法**:

- `notify_state_changed(is_full)` - 通知状态变化
- `emit_game_event(player_id, event_type, data)` - 发送游戏事件
- `notify_remove_player(player_id)` - 通知移除玩家

---

### __init__.py

**路径**: `aiga_bricks/__init__.py`

**功能**: 包初始化文件，导出公共接口。

**导出内容**:

```python
__all__ = [
    "GameInterface", "RendererBase", "CoreProtocol",
    "StateChangedCallback", "GameEventCallback",
    "SystemEventCallback", "SendGameEventMethod",
    "install",
]
```

**说明**:
- 从 `game_interface.py` 导入所有公共接口
- 提供统一的包入口
- 版本号 `__version__ = "0.1.0"`

---

### setup.py

**路径**: `setup.py`

**功能**: 包的安装配置。

**主要配置**:
- 包名: `aiga-bricks`
- 版本: `0.1.0`
- 依赖: Python 3.10+
- 包含模块: `aiga_bricks`

---

## 文件引用关系

```
┌─────────────────────────────────────────────────────────┐
│                     文件引用关系                         │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  ┌─────────────────┐                                    │
│  │   __init__.py   │                                    │
│  │                 │                                    │
│  │ 导入并导出:      │                                    │
│  │ - GameInterface │                                    │
│  │ - 回调类型       │                                    │
│  └────────┬────────┘                                    │
│           │ 导入                                         │
│           ▼                                              │
│  ┌─────────────────┐                                    │
│  │ game_interface  │                                    │
│  │     .py         │                                    │
│  │                 │                                    │
│  │ 定义:           │                                    │
│  │ - GameInterface │                                    │
│  │ - 回调类型别名   │                                    │
│  │ - 抽象方法       │                                    │
│  └─────────────────┘                                    │
│                                                          │
│  使用方:                                                  │
│  ┌─────────────────┐  ┌─────────────────┐               │
│  │    游戏模块      │  │    后端服务      │               │
│  │  (Game Module)  │  │  (GameSession)  │               │
│  │                 │  │                 │               │
│  │ 实现接口        │  │ 调用接口        │               │
│  └─────────────────┘  └─────────────────┘               │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

---

## 使用场景

### 游戏模块开发

游戏模块导入 `GameInterface` 并实现：

```python
from aiga_bricks import GameInterface

class MyGame(GameInterface):
    def setup(self, config):
        pass
    
    def get_state(self):
        return {}
    
    # ... 实现其他抽象方法
```

### 后端服务使用

后端导入 `GameInterface` 并调用：

```python
from aiga_bricks import GameInterface

# 加载游戏模块
game = load_game(game_type)(game_id)

# 调用接口方法
game.setup(config)
state = game.get_state()
```

---

## 相关文档

| 文档 | 说明 |
|------|------|
| [README.md](./README.md) | 模块概览 |
| [important-systems.md](./important-systems.md) | 重要系统说明 |
| [systems/game-interface.md](./systems/game-interface.md) | GameInterface 详细文档 |

---

*文档版本: 2026-04-06*
