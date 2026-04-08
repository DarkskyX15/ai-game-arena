# 猜数字 Pro Plus 游戏设计文档

## 游戏概述

**游戏名称**: 猜数字 Pro Plus  
**游戏类型**: 双人回合制策略游戏  
**游戏人数**: 2人  
**游戏目标**: 率先赢得指定轮数，成为最终赢家

---

## 游戏规则

### 1. 游戏轮次

- 游戏总共进行 **N** 轮（由配置 `winner_judge.round` 决定）
- 率先赢得 **M** 轮的玩家获胜（由配置 `winner_judge.target` 决定）
- 如果所有轮次结束后，没有玩家达到目标胜场数，则比较双方胜场数，多者获胜；若相同则为平局

### 2. 单轮游戏流程

#### 2.1 随机数生成

- 每轮开始时，系统从区间 `[random_range.min, random_range.max]` 中随机生成一个目标数字
- 该数字对玩家保密，直到有人猜中或轮次结束

#### 2.2 轮流猜测

- 两位玩家轮流进行猜测
- 每次猜测后，系统会告知所有玩家猜测结果：
  - **偏大**: 猜测数字 > 目标数字
  - **偏小**: 猜测数字 < 目标数字
  - **正确**: 猜测数字 = 目标数字，该玩家赢得本轮
- 猜测结果（偏大/偏小）对所有玩家可见，帮助缩小范围

#### 2.3 最大猜测次数

- 每轮有最大猜测次数限制（由配置 `max_guess` 决定）
- **重要**: 最大猜测次数是两位玩家**共享**的
- 当总猜测次数达到 `max_guess` 时，若仍无人猜中，则本轮为**平局**，双方均不得分

#### 2.4 猜测超时

- 每位玩家有猜测超时时间（由配置 `guess_timeout` 决定，单位：秒）
- 超时未猜测视为放弃本轮机会，轮到对方玩家

### 3. 范围衰减机制

#### 3.1 启用条件

- 由配置 `range_decrease.enabled` 控制是否启用

#### 3.2 衰减规则

- 每轮结束后，随机数区间的**最大值**减小 `range_decrease.value`
- 新的区间为 `[random_range.min, random_range.max - k * range_decrease.value]`，其中 k 为已进行的轮数
- 注意：最小值保持不变

#### 3.3 示例

假设配置：
- `random_range.min = 1`, `random_range.max = 100`
- `range_decrease.enabled = true`, `range_decrease.value = 10`

则各轮次的随机数范围为：
- 第1轮: [1, 100]
- 第2轮: [1, 90]
- 第3轮: [1, 80]
- ...以此类推

---

## 游戏状态表示

### 全局游戏状态 (GameState)

```python
{
    # 游戏基本信息
    "game_id": str,                    # 游戏唯一ID
    "status": str,                     # 游戏状态: "waiting" | "playing" | "finished"
    
    # 玩家信息
    "players": [
        {
            "id": str,                 # 玩家ID（WebSocket连接ID）
            "user_id": str,            # 用户ID
            "nickname": str,           # 玩家昵称
            "wins": int,               # 已获胜轮数
            "is_current": bool         # 是否是当前回合玩家
        }
    ],
    
    # 游戏配置（创建时传入）
    "config": {
        "random_range": {
            "min": int,
            "max": int
        },
        "winner_judge": {
            "round": int,              # 总轮数
            "target": int              # 目标胜场数
        },
        "max_guess": int,              # 每轮最大猜测次数
        "guess_timeout": int,          # 猜测超时时间（秒）
        "range_decrease": {
            "enabled": bool,
            "value": int
        }
    },
    
    # 游戏进度
    "current_round": int,              # 当前轮次（从1开始）
    "total_rounds": int,               # 总轮数
    "target_wins": int,                # 目标胜场数
    
    # 当前轮次状态
    "round_state": {
        "round_number": int,           # 当前轮次编号
        "target_number": int,          # 本轮目标数字（游戏结束后揭示）
        "current_range": {             # 当前有效范围（根据猜测结果动态更新）
            "min": int,                # 当前最小可能值
            "max": int                 # 当前最大可能值
        },
        "original_range": {            # 本轮原始范围
            "min": int,
            "max": int
        },
        "guesses_remaining": int,      # 剩余猜测次数
        "guesses_used": int,           # 已使用猜测次数
        "current_player_idx": int,     # 当前回合玩家索引
        "guess_history": [             # 猜测历史记录
            {
                "player_id": str,      # 猜测玩家ID
                "player_nickname": str,# 猜测玩家昵称
                "number": int,         # 猜测的数字
                "result": str,         # 结果: "higher" | "lower" | "correct"
                "timestamp": float     # 猜测时间戳
            }
        ],
        "round_winner": str | None,    # 本轮获胜者ID（若有）
        "is_draw": bool                # 是否为平局
    },
    
    # 游戏结果
    "game_result": {
        "winner_id": str | None,       # 最终获胜者ID（若有）
        "winner_nickname": str | None, # 最终获胜者昵称
        "is_draw": bool,               # 是否为平局
        "final_scores": [              # 最终比分
            {
                "player_id": str,
                "nickname": str,
                "wins": int
            }
        ]
    }
}
```



### 游戏事件 (GameEvent)

#### 玩家发送的事件

**猜测事件** (`guess`)
```python
{
    "type": "guess",
    "data": {
        "number": int                  # 猜测的数字
    }
}
```

#### 服务器发送的事件

**猜测结果** (`guess_result`)
```python
{
    "type": "guess_result",
    "data": {
        "player_id": str,              # 猜测玩家ID
        "player_nickname": str,        # 猜测玩家昵称
        "number": int,                 # 猜测的数字
        "result": str,                 # "higher" | "lower" | "correct"
        "guesses_remaining": int       # 剩余猜测次数
    }
}
```

**轮次结束** (`round_end`)
```python
{
    "type": "round_end",
    "data": {
        "round_number": int,           # 结束的轮次
        "winner_id": str | None,       # 获胜者ID（平局时为null）
        "winner_nickname": str | None, # 获胜者昵称
        "is_draw": bool,               # 是否为平局
        "target_number": int,          # 本轮目标数字（揭示）
        "player_scores": [             # 当前比分
            {
                "player_id": str,
                "nickname": str,
                "wins": int
            }
        ]
    }
}
```

**游戏结束** (`game_end`)
```python
{
    "type": "game_end",
    "data": {
        "winner_id": str | None,
        "winner_nickname": str | None,
        "is_draw": bool,
        "final_scores": [...]
    }
}
```

**回合切换** (`turn_changed`)
```python
{
    "type": "turn_changed",
    "data": {
        "previous_player_id": str,
        "current_player_id": str,
        "current_player_nickname": str,
        "timeout_at": float            # 超时时间戳
    }
}
```

---

## 游戏流程图

```
[游戏创建]
    │
    ▼
[等待玩家加入] ──► [满2人] ──► [调用 initialize()]
    │                              │
    │                              ▼
    │                         [游戏初始化]
    │                              │
    │                              ▼
    │                    [等待 start_game 系统事件]
    │                              │
    │                              ▼
    │                         [第1轮开始]
    │                              │
    │                              ▼
    │                    [生成随机数，重置范围]
    │                              │
    │                              ▼
    │                    [玩家1回合] ──► [猜测] ──► [判断结果]
    │                              │                    │
    │                              │                    ├── 正确 ──► [该玩家得1分] ──► [检查是否达到目标胜场]
    │                              │                    │                                           │
    │                              │                    │                                           ├── 是 ──► [游戏结束]
    │                              │                    │                                           │
    │                              │                    │                                           └── 否 ──► [下一轮]
    │                              │                    │
    │                              │                    ├── 偏大/偏小 ──► [更新范围] ──► [切换玩家]
    │                              │                    │
    │                              │                    └── 次数用完 ──► [平局] ──► [下一轮]
    │                              │
    │                              ▼
    │                    [玩家2回合] (同上)
    │                              │
    │                              ▼
    │                         [...循环直到本轮结束...]
    │                              │
    │                              ▼
    │                    [检查是否还有剩余轮次]
    │                              │
    │                              ├── 有 ──► [应用范围衰减] ──► [下一轮开始]
    │                              │
    │                              └── 无 ──► [比较比分] ──► [游戏结束]
    │
    ▼
[游戏结束]
```

---

## 配置说明

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `random_range.min` | int | 1 | 随机数下限 |
| `random_range.max` | int | 100 | 随机数上限 |
| `winner_judge.round` | int | 3 | 总轮数 |
| `winner_judge.target` | int | 2 | 目标胜场数 |
| `max_guess` | int | 20 | 每轮最大猜测次数（共享） |
| `guess_timeout` | int | 120 | 每次猜测超时时间（秒） |
| `range_decrease.enabled` | bool | true | 是否启用范围衰减 |
| `range_decrease.value` | int | 10 | 每轮范围衰减值 |

---

## 边界情况处理

1. **范围衰减导致范围无效**: 如果衰减后的最大值小于最小值，则保持最小值+1作为最大值
2. **玩家断开连接**: 视为放弃游戏，对方玩家获胜
3. **同时猜中**: 理论上不会发生，若发生则先发送猜测请求的玩家获胜
4. **超时处理**: 超时视为放弃本轮机会，轮到对方玩家
