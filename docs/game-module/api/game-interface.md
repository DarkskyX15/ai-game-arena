# GameInterface

> 所有游戏模块必须实现的抽象基类。定义游戏服务器端的标准行为契约。

::: aiga_bricks.game_interface.GameInterface
    options:
      members:
        - setup
        - get_state
        - on_game_event
        - on_system_event
        - initialize
        - is_game_over
        - is_full
        - notify_state_changed
        - emit_game_event
        - notify_remove_player

---

## 回调机制

`GameInterface` 通过三个回调函数与 AIGA 后端（`GameSession`）交互，这些回调在游戏实例化后由后端注入：

| 回调 | 类型 | 注入者 | 用途 |
|------|------|--------|------|
| `on_state_changed` | `StateChangedCallback` | GameSession | 状态变化时触发同步 |
| `send_game_event` | `SendGameEventMethod` | GameSession | 发送游戏事件到指定玩家 |
| `on_remove_player` | `Callable` | GameSession | 通知移除玩家 |

### 回调类型定义

```python
StateChangedCallback = Callable[[bool], Awaitable[None]]
"""状态变化回调：通过 game.get_state() 自动获取最新状态"""

GameEventCallback = Callable[[str, str, Dict[str, Any]], Awaitable[None]]
"""游戏事件回调：(player_id, event_type, data)"""

SendGameEventMethod = Callable[[str, str, Dict[str, Any]], Awaitable[None]]
"""发送游戏事件方法：(player_id, event_type, data)"""
```

---

## 生命周期

```mermaid
stateDiagram-v2
    [*] --> Created: 实例化 GameInterface(game_id)
    Created --> Configured: setup()
    Configured --> Waiting: add_player
    Waiting --> Playing: start_game / initialize()
    state Playing {
        AwaitInput --> Processing: on_game_event()
        Processing --> Syncing: notify_state_changed()
        Syncing --> AwaitInput
    }
    Playing --> Finished: is_game_over() == True
    Finished --> [*]
```

---

## 系统事件

`on_system_event()` 接收后端 REST API 发送的系统控制事件：

| 事件类型 | 说明 | data 内容 |
|---------|------|----------|
| `add_player` | 添加玩家 | `{"player_id": str, "player_name": str}` |
| `start_game` | 开始游戏 | `{}` |
| `force_pause` | 强制暂停 | `{}` |
| `force_stop` | 强制停止 | `{}` |
| `kick_player` | 踢出玩家 | `{"player_id": str}` |
| `update_config` | 更新配置 | `{"config": Dict}` |

返回值格式：

```python
{"success": True, "message": "操作成功"}
# 或
{"success": False, "message": "错误原因"}
```
