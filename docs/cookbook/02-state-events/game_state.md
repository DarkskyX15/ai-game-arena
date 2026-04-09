# 游戏状态设计指南

> **阶段**: 2.1 状态与事件设计  
> **目标**: 设计游戏状态的完整数据结构，包括状态过滤规则

---

## 概述

游戏状态设计是 AIGA 游戏开发的核心环节。良好的状态设计能够：
- 支持完整的状态同步机制
- 实现玩家特定的状态视图（隐藏敏感信息）
- 便于 AI 理解和决策

---

## 核心概念

### 完整状态 vs 过滤状态

| 类型 | 说明 | 用途 |
|------|------|------|
| **完整状态** | 包含所有游戏数据，包括敏感信息 | 服务器内部使用 |
| **过滤状态** | 移除敏感信息后的状态 | 发送给客户端 |
| **玩家视图** | 针对特定玩家的过滤状态 | 发送给特定玩家 |

### 状态版本管理

AIGA 使用版本号管理状态同步：

- 每次状态变更，版本号 +1
- 支持增量同步（JSON Patch）
- 版本不一致时触发全量同步

---

## 文档结构模板

```markdown
# {游戏名称} 游戏状态设计

## 1. 完整状态结构

### 1.1 状态总览

```python
{
    "game_id": str,           # 游戏ID
    "status": str,            # 游戏状态
    "players": List[Player],  # 玩家列表
    "config": Config,         # 游戏配置
    "{游戏特定状态}": ...      # 游戏特定数据
}
```

### 1.2 子结构定义

#### Player（玩家）
```python
{
    "id": str,                # 玩家ID
    "nickname": str,          # 昵称
    "wins": int,              # 胜场数
    "is_connected": bool      # 是否在线
}
```

#### Config（配置）
```python
{
    "{配置项}": {类型}         # 配置项说明（来自 game.json 的可配置项）
}
```

**说明**: Config 中的字段对应 `game_rule.md` 中定义的可配置项，这些值在游戏创建时由用户设置，通过 `setup()` 方法传入游戏。

## 2. 敏感信息识别

### 2.1 需要隐藏的敏感信息

| 字段 | 说明 | 隐藏原因 |
|------|------|----------|
| {字段} | {说明} | {原因} |

### 2.2 过滤规则

```python
def filter_state(full_state: dict, player_id: str) -> dict:
    """状态过滤函数"""
    filtered = copy(full_state)
    
    # 移除敏感信息
    del filtered["{敏感字段}"]
    
    # 添加玩家特定信息
    filtered["{玩家视图字段}"] = ...
    
    return filtered
```

## 3. 玩家特定视图

### 3.1 当前玩家视图

当前玩家需要看到的信息：
- {信息1}
- {信息2}

### 3.2 其他玩家视图

其他玩家看到的信息差异：
- {差异1}
- {差异2}

## 4. 状态变更触发点

| 动作 | 状态变更 | 是否全量同步 |
|------|----------|--------------|
| {动作} | {变更} | {是/否} |
```

---

## 关键设计原则

### 1. 扁平化优先

状态结构应尽量扁平，避免过深的嵌套：

```python
# 推荐
{
    "player_a_score": 10,
    "player_b_score": 20
}

# 避免过深嵌套
{
    "players": {
        "a": {"score": {"value": 10}},
        "b": {"score": {"value": 20}}
    }
}
```

### 2. 明确的字段命名

使用清晰、自解释的字段名：

```python
# 推荐
"current_player_id": "p_xxx"
"guesses_remaining": 5

# 避免模糊命名
"cur": "p_xxx"
"left": 5
```

### 3. 敏感信息隔离

将敏感信息集中在特定字段，便于过滤：

```python
{
    "public": {          # 公开信息
        "players": [...],
        "round": 3
    },
    "secret": {          # 敏感信息（会被过滤）
        "target_number": 42
    }
}
```

---

## 示例：猜数字 Pro Plus 状态设计

```markdown
# 猜数字 Pro Plus 游戏状态设计

## 1. 完整状态结构

### 1.1 状态总览

```python
{
    "game_id": str,              # 游戏ID
    "status": "WAITING" | "PLAYING" | "FINISHED",
    "players": List[PlayerInfo], # 玩家列表
    "config": GameConfig,        # 游戏配置
    "round_state": RoundState    # 当前回合状态
}
```

### 1.2 子结构定义

#### PlayerInfo（玩家信息）
```python
{
    "id": str,              # 玩家ID
    "user_id": str,         # 用户ID
    "nickname": str,        # 昵称
    "wins": int,            # 胜场数
    "is_connected": bool    # 是否在线
}
```

#### GameConfig（游戏配置）
```python
{
    "min_number": int,                 # 最小数字（来自 game.json 配置）
    "max_number": int,                 # 最大数字（来自 game.json 配置）
    "max_guesses": int,                # 最大猜测次数（来自 game.json 配置）
    "target_wins": int,                # 目标胜场（来自 game.json 配置）
    "range_decrease_enabled": bool,    # 是否启用范围衰减（来自 game.json 配置）
    "range_decrease_value": int        # 范围衰减值（来自 game.json 配置）
}
```

**说明**: GameConfig 中的字段对应 `game_rule.md` 中定义的可配置项，这些值在游戏创建时由用户通过前端界面设置，通过 `setup()` 方法传入游戏。

#### RoundState（回合状态）
```python
{
    "round_number": int,           # 当前轮次
    "target_number": int,          # 目标数字（敏感）
    "current_range": Range,        # 当前范围
    "guesses_remaining": int,      # 剩余次数
    "current_player_idx": int,     # 当前玩家索引
    "guess_history": List[Guess]   # 猜测历史
}
```

#### Range（范围）
```python
{
    "min": int,   # 最小值
    "max": int    # 最大值
}
```

#### Guess（猜测记录）
```python
{
    "player_id": str,      # 玩家ID
    "player_nickname": str,# 玩家昵称
    "number": int,         # 猜测数字
    "result": str,         # 结果: "higher" | "lower" | "correct"
    "timestamp": float     # 时间戳
}
```

## 2. 敏感信息识别

### 2.1 需要隐藏的敏感信息

| 字段 | 说明 | 隐藏原因 |
|------|------|----------|
| target_number | 目标数字 | 玩家不应该知道正确答案 |

### 2.2 过滤规则

```python
def filter_state(full_state: dict, player_id: str) -> dict:
    """状态过滤函数"""
    filtered = copy.deepcopy(full_state)
    
    # 移除敏感信息
    if "round_state" in filtered and "target_number" in filtered["round_state"]:
        del filtered["round_state"]["target_number"]
    
    # 添加玩家特定信息
    if "round_state" in filtered:
        round_state = filtered["round_state"]
        current_idx = round_state.get("current_player_idx", 0)
        players = filtered.get("players", [])
        
        if current_idx < len(players):
            current_player = players[current_idx]
            round_state["is_my_turn"] = (current_player["id"] == player_id)
            round_state["current_player_id"] = current_player["id"]
            round_state["current_player_nickname"] = current_player["nickname"]
    
    return filtered
```

## 3. 玩家特定视图

### 3.1 当前玩家视图

当前玩家看到：
- 当前范围（min/max）
- 剩余猜测次数
- 猜测历史
- **is_my_turn**: true（表示轮到该玩家）

### 3.2 其他玩家视图

其他玩家看到：
- 当前范围（min/max）
- 剩余猜测次数
- 猜测历史
- **is_my_turn**: false

## 4. 状态变更触发点

| 动作 | 状态变更 | 是否全量同步 |
|------|----------|--------------|
| guess | guesses_remaining--, 更新范围, 添加历史 | 否（增量） |
| round_start | 重置回合状态, 生成新目标数字 | 是 |
| game_end | status = FINISHED | 是 |
```

---

## 参考实现

### GameInterface.get_state()

源码: [game_interface.py](../../python-package/aiga-bricks/aiga_bricks/game_interface.py#L76-L82)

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

### 猜数字状态实现

源码: [guess_number/state.py](../../game-modules/guess_number/state.py)

---

## 下一步

完成状态设计后，进入 [game_events.md](./game_events.md) 进行游戏事件设计。

---

**参考**: [猜数字游戏状态文档](../../../game-modules/guess_number/docs/game.md#状态设计)
