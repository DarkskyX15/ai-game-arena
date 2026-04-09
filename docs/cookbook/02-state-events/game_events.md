# 游戏事件设计指南

> **阶段**: 2.2 状态与事件设计  
> **目标**: 统计并命名所有游戏事件，定义事件结构

---

## 概述

游戏事件是游戏模块与客户端通信的载体。良好设计的事件系统能够：
- 清晰地传达游戏状态变化
- 支持 AI 理解和响应
- 便于前端展示游戏进程

---

## 事件分类

### 1. 按方向分类

| 方向 | 说明 | 示例 |
|------|------|------|
| **C2S** (Client to Server) | 客户端发送到服务器 | 玩家动作提交 |
| **S2C** (Server to Client) | 服务器发送到客户端 | 游戏事件通知 |

### 2. 按类型分类

| 类型 | 说明 | 示例 |
|------|------|------|
| **游戏事件** | 游戏逻辑相关的事件 | guess_result, round_end |
| **系统事件** | 系统控制相关的事件 | start_game, player_disconnect |

---

## 文档结构模板

```markdown
# {游戏名称} 游戏事件设计

## 1. 事件总览

### 1.1 C2S 事件（客户端 → 服务器）

| 事件名称 | 说明 | 触发时机 |
|----------|------|----------|
| {事件名} | {说明} | {触发时机} |

### 1.2 S2C 事件（服务器 → 客户端）

| 事件名称 | 说明 | 触发时机 |
|----------|------|----------|
| {事件名} | {说明} | {触发时机} |

## 2. 事件详细定义

### 2.1 C2S 事件

#### {事件名}
- **方向**: Client → Server
- **说明**: {说明}
- **数据结构**:
```python
{
    "{字段}": {类型}  # {说明}
}
```
- **处理逻辑**: {简要说明}

### 2.2 S2C 事件

#### {事件名}
- **方向**: Server → Client
- **说明**: {说明}
- **数据结构**:
```python
{
    "{字段}": {类型}  # {说明}
}
```
- **触发时机**: {说明}

## 3. 事件流程图

```
[触发条件] --{事件名}--> [处理] --{响应事件}--> [结果]
```

## 4. 系统事件处理

| 系统事件 | 处理逻辑 |
|----------|----------|
| start_game | {处理逻辑} |
| force_end | {处理逻辑} |
```

---

## 关键设计原则

### 1. 事件命名规范

- 使用小写字母和下划线
- 使用动词_名词或名词_动词格式
- 保持语义清晰

```python
# 推荐
guess_result    # 猜测结果
round_started   # 回合开始
game_ended      # 游戏结束

# 避免
guessResult     # 驼峰命名
GR              # 缩写
do_guess        # 动作命名用于C2S
```

### 2. 事件数据设计

- 包含足够的信息，避免客户端额外查询
- 使用明确的字段名
- 保持数据结构一致性

```python
# 推荐
guess_result: {
    "player_id": "p_xxx",
    "player_nickname": "Player1",
    "guess": 50,
    "result": "lower",  # 明确的结果值
    "remaining_guesses": 5
}

# 避免
{
    "pid": "p_xxx",
    "pn": "Player1",
    "g": 50,
    "r": "l"  # 模糊的缩写
}
```

### 3. 事件触发时机

明确每个事件的触发时机，避免重复触发或遗漏：

- **即时触发**: 动作完成后立即触发
- **状态变更触发**: 特定状态变化时触发
- **定时触发**: 按时间间隔触发

---

## 示例：猜数字 Pro Plus 事件设计

```markdown
# 猜数字 Pro Plus 游戏事件设计

## 1. 事件总览

### 1.1 C2S 事件（客户端 → 服务器）

| 事件名称 | 说明 | 触发时机 |
|----------|------|----------|
| guess | 提交猜测 | 玩家输入数字并提交 |

### 1.2 S2C 事件（服务器 → 客户端）

| 事件名称 | 说明 | 触发时机 |
|----------|------|----------|
| game_started | 游戏开始 | 游戏从 WAITING 进入 PLAYING |
| round_started | 回合开始 | 新回合开始时 |
| guess_result | 猜测结果 | 玩家猜测后 |
| turn_changed | 回合切换 | 当前玩家变更时 |
| round_end | 回合结束 | 回合结束时 |
| game_end | 游戏结束 | 有玩家达到目标胜场 |
| error | 错误 | 发生错误时 |

## 2. 事件详细定义

### 2.1 C2S 事件

#### guess
- **方向**: Client → Server
- **说明**: 玩家提交猜测数字
- **数据结构**:
```python
{
    "number": int  # 猜测的数字
}
```
- **处理逻辑**:
  1. 验证数字在有效范围内
  2. 比较数字与目标数字
  3. 更新游戏状态
  4. 广播 guess_result 事件
  5. 检查回合/游戏结束条件

### 2.2 S2C 事件

#### game_started
- **方向**: Server → Client
- **说明**: 游戏开始通知
- **数据结构**:
```python
{
    "game_id": str,
    "current_player_id": str,
    "current_player_nickname": str,
    "total_rounds": int,
    "target_wins": int
}
```
- **触发时机**: 游戏从 WAITING 状态进入 PLAYING 状态时

#### round_started
- **方向**: Server → Client
- **说明**: 新回合开始通知
- **数据结构**:
```python
{
    "round_number": int,
    "current_range": {"min": int, "max": int},
    "guesses_remaining": int,
    "current_player_id": str,
    "current_player_nickname": str
}
```
- **触发时机**: 新回合开始时

#### guess_result
- **方向**: Server → Client
- **说明**: 猜测结果通知
- **数据结构**:
```python
{
    "player_id": str,
    "player_nickname": str,
    "guess": int,
    "result": "higher" | "lower" | "correct",
    "remaining_guesses": int,
    "new_range": {"min": int, "max": int}
}
```
- **触发时机**: 玩家提交猜测后

#### turn_changed
- **方向**: Server → Client
- **说明**: 当前玩家变更通知
- **数据结构**:
```python
{
    "previous_player_id": str,
    "current_player_id": str,
    "current_player_nickname": str
}
```
- **触发时机**: 当前行动玩家变更时

#### round_end
- **方向**: Server → Client
- **说明**: 回合结束通知
- **数据结构**:
```python
{
    "round_number": int,
    "winner_id": str | None,  # None 表示平局
    "winner_nickname": str | None,
    "target_number": int,  # 揭晓目标数字
    "player_wins": {
        "player_id": {"wins": int}
    }
}
```
- **触发时机**: 回合结束时（猜中或次数耗尽）

#### game_end
- **方向**: Server → Client
- **说明**: 游戏结束通知
- **数据结构**:
```python
{
    "winner_id": str,
    "winner_nickname": str,
    "final_wins": {
        "player_id": {"wins": int}
    },
    "total_rounds": int
}
```
- **触发时机**: 有玩家达到目标胜场时

#### error
- **方向**: Server → Client
- **说明**: 错误通知
- **数据结构**:
```python
{
    "code": str,
    "message": str
}
```
- **触发时机**: 发生错误时（如非法操作）

## 3. 事件流程图

### 3.1 游戏开始流程

```
[start_game 系统事件]
    ↓
[初始化游戏状态]
    ↓
[emit_game_event("*", "game_started", {...})]
    ↓
[开始第一轮]
    ↓
[emit_game_event("*", "round_started", {...})]
```

### 3.2 猜测流程

```
[玩家提交 guess]
    ↓
[验证猜测合法性]
    ↓
[比较数字]
    ↓
[更新状态]
    ↓
[emit_game_event("*", "guess_result", {...})]
    ↓
[检查是否猜中]
    ├── 是 → [emit_game_event("*", "round_end", {...})]
    │           ↓
    │       [检查是否达到目标胜场]
    │           ├── 是 → [emit_game_event("*", "game_end", {...})]
    │           └── 否 → [开始新回合]
    └── 否 → [检查剩余次数]
                ├── 次数耗尽 → [emit_game_event("*", "round_end", {...})]
                └── 还有次数 → [切换玩家]
                                    ↓
                              [emit_game_event("*", "turn_changed", {...})]
```

## 4. 系统事件处理

| 系统事件 | 处理逻辑 |
|----------|----------|
| start_game | 1. 检查玩家数量<br>2. 初始化游戏状态<br>3. 发送 game_started 事件<br>4. 开始第一轮 |
| force_end | 1. 设置状态为 FINISHED<br>2. 清理资源<br>3. 发送 game_end 事件 |
| next_round | 1. 应用范围衰减<br>2. 重置回合状态<br>3. 发送 round_started 事件 |
| add_player | 1. 添加玩家到列表<br>2. 检查是否满员 |
| player_disconnect | 1. 标记玩家离线<br>2. 可选择暂停游戏 |
```

---

## 参考实现

### GameInterface.on_game_event()

源码: [game_interface.py](../../python-package/aiga-bricks/aiga_bricks/game_interface.py#L84-L95)

```python
@abstractmethod
async def on_game_event(self, player_id: str, event_type: str, data: Dict[str, Any]) -> None:
    """
    处理游戏事件 (RPC)
    
    Args:
        player_id: 发送事件的玩家ID
        event_type: 事件类型
        data: 事件数据
    """
    pass
```

### GameInterface.emit_game_event()

源码: [game_interface.py](../../python-package/aiga-bricks/aiga_bricks/game_interface.py#L157-L168)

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

### 猜数字事件实现

源码: [guess_number/game.py](../../game-modules/guess_number/game.py)

---

## 下一步

完成事件设计后，进入 [03-interface-design/server.md](../03-interface-design/server.md) 进行服务器接口设计。

---

**参考**: [猜数字游戏事件文档](../../../game-modules/guess_number/docs/game-events.md)
