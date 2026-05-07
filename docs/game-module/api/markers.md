# Markers — 调试标记注册

> 向 DevTool 前端声明游戏模块的调试配置：事件预览、状态速查、动作模拟。

## 概述

Marker 系统提供一组声明式函数，在游戏模块顶层调用即可注册调试信息。DevTool 前端通过 HTTP API 读取这些注册信息，用于：

- **事件预览**：在事件历史列表中显示副标题（如 `"Round 2 | Sub-round 1 | Shells: 4"`）
- **状态速查**：在状态面板中高显关键字段（如当前回合玩家、阶段）
- **动作模拟**：在 DevTool 中一键发送模拟游戏事件或客户端动作

## 设计原则

- **零侵入**：不注册的模块不受影响，前端回退到默认行为
- **声明式**：在模块顶层调用 `mark_xxx()`，`import` 时自动注册
- **热重载兼容**：`reset_markers()` 清空旧数据

## API 参考

::: aiga_bricks.utils.markers

## 使用位置

| 注册函数 | 推荐调用位置 | 用途 |
|----------|-------------|------|
| `mark_event_descriptor` | `__init__.py`（顶层） | 定义 S2C 事件的副标题提取规则 |
| `mark_server_descriptor` | `__init__.py`（顶层） | 定义服务端 GameState 的速查字段 |
| `mark_game_actions` | `__init__.py`（顶层） | 定义 DevTool 可模拟的服务端游戏事件 |
| `mark_renderer_descriptor` | `__init__.py`（顶层） | 定义 Renderer 过滤视图的速查字段 |
| `mark_client_actions` | `__init__.py`（顶层） | 定义 DevTool 可模拟的客户端动作 |
| `mark_visualizer_descriptor` | `__init__.py`（顶层） | 定义 Visualizer 状态的速查字段 |

> **推荐在 `{game_module}/__init__.py` 顶层统一注册所有标记**，方便集中管理。当然也可以在 `server.py` 和 `renderer/renderer.py` 顶层分别注册，游戏模块被 `aiga run` 导入时，`mark_xxx()` 在模块顶层自动执行，无需额外的初始化步骤。

## 完整示例

### \_\_init\_\_.py（推荐：统一注册）

```python
from aiga_bricks.utils.markers import (
    mark_event_descriptor,
    mark_server_descriptor,
    mark_game_actions,
    mark_renderer_descriptor,
    mark_client_actions,
    mark_visualizer_descriptor,
)

# 事件副标题：匹配字典键的事件会从消息包体中取出对应列表中以 "$" 开头的字段值，
# 并用字段值替换 "$" 开头的字段名。以空格分隔后显示为副标题预览。
mark_event_descriptor({
    "round_started":  ["Round", "$round_number", ":", "$first_player"],
    "guess_result":   ["Guess:", "$player_id", "$result"],
    "game_ended":     ["Winner:", "$winner"],
})

# 状态速查：(state_key, display_label)
mark_server_descriptor([
    ("round",        "当前回合"),
    ("status",       "游戏状态"),
    ("total_rounds", "总轮数"),
])

# 可模拟服务端事件：{event_type: example_payload}
mark_game_actions({
    "round_started": {"round_number": 1, "first_player": "player_1"},
    "guess_result":  {"player_id": "player_1", "guess": 50, "result": "too_low"},
    "game_ended":    {"winner": "player_1"},
})

# 渲染器视图速查：(state_key, display_label)
mark_renderer_descriptor([
    ("is_my_turn",        "是否我方回合"),
    ("remaining_guesses", "剩余猜测次数"),
])

# 客户端可发送动作：{action_name: (group, example_payload)}
# group: "game"（游戏动作）或 "system"（系统动作）
mark_client_actions({
    "guess": ("game",   {"guess_number": 50}),
    "ready": ("system", {}),
})

# Visualizer 状态速查：(state_key, display_label)
mark_visualizer_descriptor([
    ("current_view", "当前视图"),
    ("animations",   "动画列表"),
])
```

### event_descriptor 字段提取规则

`$field_name` 从事件数据的对应字段取值：

```python
# 若事件数据为 {"round_number": 2, "sub_round_number": 1, "total_shells": 4}
# 配置：["Round", "$round_number", "Sub-round", "$sub_round_number", "Shells", "$total_shells"]
# 显示：Round 2 Sub-round 1 Shells 4

# 若某字段不存在，保留字段名原文：
# 配置：["Winner:", "$winner"]
# 若数据中无 winner → 显示：Winner: $winner
```
