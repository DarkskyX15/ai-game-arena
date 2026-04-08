# 猜数字游戏 - 服务端事件文档

本文档详细说明猜数字游戏（guess-number-pro）服务端通过 `emit_game_event` 发出的所有游戏事件类型及其数据格式。

## 目录

1. [事件概览](#事件概览)
2. [事件详细说明](#事件详细说明)
3. [事件触发流程](#事件触发流程)
4. [数据类型定义](#数据类型定义)

---

## 事件概览

| 事件类型 | 触发时机 | 接收者 | 关键数据 |
|----------|----------|--------|----------|
| `game_started` | 游戏开始 | 所有玩家 (`*`) | 当前玩家、总轮数、目标胜场 |
| `round_started` | 新一轮开始 | 所有玩家 (`*`) | 轮次号、当前玩家、当前范围 |
| `guess_result` | 玩家猜测后 | 所有玩家 (`*`) | 猜测玩家、数字、结果、剩余次数 |
| `round_end` | 轮次结束 | 所有玩家 (`*`) | 获胜者、目标数字、比分 |
| `game_end` | 游戏结束 | 所有玩家 (`*`) | 最终获胜者、最终比分 |
| `turn_changed` | 回合超时切换 | 所有玩家 (`*`) | 前一玩家、当前玩家、超时时间 |
| `error` | 猜测失败 | 特定玩家 | 错误消息 |

---

## 事件详细说明

### 1. `game_started` - 游戏开始

**触发时机**：房主调用 `start_game` 成功，游戏正式开始时

**代码位置**：`game.py:220`

**数据格式**：

```python
{
    "game_id": str,                    # 游戏唯一ID，如 "g_abc123"
    "current_player_id": str | None,   # 当前回合玩家ID
    "current_player_nickname": str | None,  # 当前回合玩家昵称
    "total_rounds": int,               # 总轮数
    "target_wins": int,                # 目标胜场数
    "message": str                     # 提示消息，如 "游戏开始！"
}
```

**示例**：

```json
{
    "game_id": "g_rt21cuhisza0",
    "current_player_id": "p_abc123",
    "current_player_nickname": "Player1",
    "total_rounds": 3,
    "target_wins": 2,
    "message": "游戏开始！"
}
```

---

### 2. `round_started` - 轮次开始

**触发时机**：
- 游戏开始时的第一轮
- 上一轮结束后进入下一轮

**代码位置**：`game.py:304`

**数据格式**：

```python
{
    "round_number": int,               # 当前轮次（从1开始）
    "current_player_id": str | None,   # 当前回合玩家ID
    "current_player_nickname": str | None,  # 当前回合玩家昵称
    "current_range": {                 # 当前有效猜测范围
        "min": int,
        "max": int
    }
}
```

**示例**：

```json
{
    "round_number": 1,
    "current_player_id": "p_abc123",
    "current_player_nickname": "Player1",
    "current_range": {
        "min": 1,
        "max": 100
    }
}
```

---

### 3. `guess_result` - 猜测结果

**触发时机**：玩家发送 `guess` 事件并猜测成功时（无论猜对猜错）

**代码位置**：`game.py:336`, `actions.py:140-170`

**数据格式**：

```python
{
    "player_id": str,                  # 猜测玩家ID
    "player_nickname": str,            # 猜测玩家昵称
    "number": int,                     # 猜测的数字
    "result": str,                     # 结果: "higher" | "lower" | "correct"
    "guesses_remaining": int,          # 剩余猜测次数
    "guesses_used": int,               # 已使用猜测次数
    "current_range": {                 # 更新后的有效范围
        "min": int,
        "max": int
    },
    "next_player_id": str | None,      # 下一位玩家ID
    "next_player_nickname": str | None, # 下一位玩家昵称
    # 本轮结束时额外包含：
    "round_winner_id": str | None,     # 本轮获胜者ID（可选）
    "round_winner_nickname": str | None, # 本轮获胜者昵称（可选）
    "target_number": int,              # 目标数字（可选，本轮结束时）
    "is_draw": bool                    # 是否平局（可选）
}
```

**示例 - 普通猜测**：

```json
{
    "player_id": "p_abc123",
    "player_nickname": "Player1",
    "number": 50,
    "result": "higher",
    "guesses_remaining": 18,
    "guesses_used": 2,
    "current_range": {
        "min": 1,
        "max": 49
    },
    "next_player_id": "p_xyz789",
    "next_player_nickname": "Player2"
}
```

**示例 - 猜中（本轮结束）**：

```json
{
    "player_id": "p_abc123",
    "player_nickname": "Player1",
    "number": 42,
    "result": "correct",
    "guesses_remaining": 17,
    "guesses_used": 3,
    "current_range": {
        "min": 42,
        "max": 42
    },
    "next_player_id": null,
    "next_player_nickname": null,
    "round_winner_id": "p_abc123",
    "round_winner_nickname": "Player1",
    "target_number": 42
}
```

---

### 4. `round_end` - 轮次结束

**触发时机**：
- 有玩家猜中数字
- 猜测次数用尽且无人猜中（平局）

**代码位置**：`game.py:352`, `actions.py:182-206`

**数据格式**：

```python
{
    "round_number": int,               # 结束的轮次号
    "winner_id": str | None,           # 获胜者ID（平局时为null）
    "winner_nickname": str | None,     # 获胜者昵称（平局时为null）
    "is_draw": bool,                   # 是否平局
    "target_number": int,              # 本轮目标数字
    "player_scores": [                 # 玩家比分列表
        {
            "player_id": str,
            "nickname": str,
            "wins": int                # 当前胜场数
        }
    ]
}
```

**示例 - 有获胜者**：

```json
{
    "round_number": 1,
    "winner_id": "p_abc123",
    "winner_nickname": "Player1",
    "is_draw": false,
    "target_number": 42,
    "player_scores": [
        {"player_id": "p_abc123", "nickname": "Player1", "wins": 1},
        {"player_id": "p_xyz789", "nickname": "Player2", "wins": 0}
    ]
}
```

**示例 - 平局**：

```json
{
    "round_number": 2,
    "winner_id": null,
    "winner_nickname": null,
    "is_draw": true,
    "target_number": 73,
    "player_scores": [
        {"player_id": "p_abc123", "nickname": "Player1", "wins": 1},
        {"player_id": "p_xyz789", "nickname": "Player2", "wins": 0}
    ]
}
```

---

### 5. `game_end` - 游戏结束

**触发时机**：
- 有玩家达到目标胜场数
- 所有轮次结束
- 强制结束游戏

**代码位置**：`game.py:253`, `game.py:281`, `game.py:358`, `actions.py:208-225`

**数据格式**：

```python
{
    "winner_id": str | None,           # 最终获胜者ID（平局时为null）
    "winner_nickname": str | None,     # 最终获胜者昵称（平局时为null）
    "is_draw": bool,                   # 是否平局
    "final_scores": [                  # 最终比分
        {
            "player_id": str,
            "nickname": str,
            "wins": int
        }
    ],
    "total_rounds": int                # 总共进行了多少轮
}
```

**示例**：

```json
{
    "winner_id": "p_abc123",
    "winner_nickname": "Player1",
    "is_draw": false,
    "final_scores": [
        {"player_id": "p_abc123", "nickname": "Player1", "wins": 2},
        {"player_id": "p_xyz789", "nickname": "Player2", "wins": 0}
    ],
    "total_rounds": 2
}
```

---

### 6. `turn_changed` - 回合切换

**触发时机**：玩家回合超时，自动切换到下一个玩家

**代码位置**：`game.py:407`

**数据格式**：

```python
{
    "previous_player_id": str,         # 超时玩家ID
    "current_player_id": str,          # 新当前玩家ID
    "current_player_nickname": str,    # 新当前玩家昵称
    "timeout_at": float                # 新的超时时间戳（Unix时间）
}
```

**示例**：

```json
{
    "previous_player_id": "p_abc123",
    "current_player_id": "p_xyz789",
    "current_player_nickname": "Player2",
    "timeout_at": 1712345678.901234
}
```

---

### 7. `error` - 错误

**触发时机**：玩家猜测验证失败时（仅发送给该玩家）

**代码位置**：`game.py:362`

**数据格式**：

```python
{
    "message": str                     # 错误消息
}
```

**常见错误消息**：

- `"游戏尚未开始"` - 游戏未开始时就尝试猜测
- `"游戏已结束"` - 游戏已结束时尝试猜测
- `"当前轮次未开始"` - 轮次未初始化
- `"当前轮次已结束"` - 轮次已结束时尝试猜测
- `"不是你的回合"` - 在非自己回合时尝试猜测
- `"玩家不存在"` - 玩家ID无效
- `"猜测必须在 X 到 Y 之间"` - 猜测数字超出当前有效范围
- `"猜测次数已用完"` - 本轮猜测次数已耗尽

**示例**：

```json
{
    "message": "猜测必须在 1 到 49 之间"
}
```

---

## 事件触发流程

### 正常游戏流程

```
1. 游戏开始
   └── game_started
   └── round_started (第1轮)

2. 玩家猜测循环
   └── guess_result (每次猜测)
   └── [如果猜中或次数用完]
       └── round_end
       └── [如果游戏未结束]
           └── round_started (下一轮)
       └── [如果游戏结束]
           └── game_end

3. 回合超时
   └── turn_changed
```

### 强制结束

```
force_end 事件
└── game_end
```

---

## 数据类型定义

### 范围对象 (Range)

```python
{
    "min": int,    # 最小值（包含）
    "max": int     # 最大值（包含）
}
```

### 玩家比分对象 (PlayerScore)

```python
{
    "player_id": str,    # 玩家ID
    "nickname": str,     # 玩家昵称
    "wins": int          # 胜场数
}
```

### 猜测结果 (GuessResult)

```python
"higher"    # 猜测数字大于目标数字
"lower"     # 猜测数字小于目标数字
"correct"   # 猜测正确
```

---

## Renderer 处理建议

对于每个事件，Renderer 应该：

1. **game_started**: 初始化游戏状态，显示游戏开始信息
2. **round_started**: 更新轮次信息，重置猜测历史
3. **guess_result**: 
   - 更新猜测历史
   - 更新有效范围
   - 显示猜测结果
   - 如果是当前玩家的回合，触发 `action_request` 客户端事件
4. **round_end**: 
   - 显示本轮结果和目标数字
   - 更新比分
5. **game_end**: 
   - 显示最终获胜者和比分
   - 结束游戏循环
6. **turn_changed**: 
   - 更新当前玩家
   - 如果是当前玩家的回合，触发 `action_request` 客户端事件
7. **error**: 
   - 显示错误信息给 AI
   - 如果是当前玩家的回合，重新触发 `action_request`

---

## 相关文档

- [猜数字游戏规则](./game.md) - 完整的游戏规则说明
- [Renderer 开发文档](./renderer.md) - Renderer 实现指南
- [通用 Renderer 开发指南](../../../docs/game_module/renderer-development-guide.md) - 通用 Renderer 开发指南
