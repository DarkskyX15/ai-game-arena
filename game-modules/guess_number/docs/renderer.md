# 猜数字游戏 Renderer 开发文档

本文档详细说明猜数字游戏（guess-number-pro）的 Renderer 实现，包括状态过滤、事件处理和客户端事件定义。

## 目录

1. [Renderer 概述](#renderer-概述)
2. [游戏状态结构](#游戏状态结构)
3. [状态过滤策略](#状态过滤策略)
4. [游戏事件处理](#游戏事件处理)
5. [客户端事件定义](#客户端事件定义)
6. [完整实现示例](#完整实现示例)
7. [AI 玩家使用指南](#ai-玩家使用指南)

---

## Renderer 概述

猜数字游戏的 Renderer 负责：

1. **状态过滤**：移除目标数字等敏感信息，计算当前有效范围
2. **自然语言渲染**：将游戏状态转换为 AI 可理解的文本描述
3. **事件处理**：处理游戏事件并转换为客户端事件
4. **动作验证**：验证猜测数字的合法性

### 文件位置

```
game-modules/guess_number/
├── docs/
│   ├── game.md          # 游戏规则文档
│   └── renderer.md      # 本文档
├── renderer.py          # Renderer 实现（新建）
└── game.py              # 游戏逻辑
```

---

## 游戏状态结构

### 完整状态（服务器 → Renderer）

```python
{
    # 游戏基本信息
    "game_id": str,                    # 游戏唯一ID
    "status": str,                     # "waiting" | "playing" | "finished"
    
    # 玩家信息
    "players": [
        {
            "player_id": str,          # 玩家ID
            "user_id": str,            # 用户ID
            "nickname": str,           # 玩家昵称
            "wins": int,               # 已获胜轮数
            "is_connected": bool       # 是否在线
        }
    ],
    
    # 游戏配置
    "config": {
        "random_range": {"min": int, "max": int},
        "winner_judge": {"round": int, "target": int},
        "max_guess": int,
        "guess_timeout": int,
        "range_decrease": {"enabled": bool, "value": int}
    },
    
    # 游戏进度
    "current_round": int,              # 当前轮次（从1开始）
    "total_rounds": int,
    "target_wins": int,
    
    # 当前轮次状态（关键部分）
    "round_state": {
        "round_number": int,
        "target_number": int,          # ⚠️ 目标数字（需要过滤！）
        "current_range": {"min": int, "max": int},  # 当前有效范围
        "original_range": {"min": int, "max": int},
        "guesses_remaining": int,      # 剩余猜测次数
        "guesses_used": int,
        "current_player_idx": int,
        "guess_history": [             # 猜测历史
            {
                "player_id": str,
                "player_nickname": str,
                "number": int,
                "result": str,         # "higher" | "lower" | "correct"
                "timestamp": float
            }
        ],
        "round_winner": str | None,
        "is_draw": bool,
        "status": str                  # "ongoing" | "finished" | "draw"
    },
    
    # 游戏结果
    "game_result": {
        "winner_id": str | None,
        "winner_nickname": str | None,
        "is_draw": bool,
        "final_scores": [...]
    }
}
```

---

## 状态过滤策略

### 过滤后的状态（Renderer → AI）

```python
{
    "game_id": str,
    "status": str,
    "players": [...],                  # 保留所有玩家信息
    "current_round": int,
    "total_rounds": int,
    "target_wins": int,
    "my_player_id": str,               # 添加：当前AI玩家ID
    "my_nickname": str,                # 添加：当前AI玩家昵称
    "my_wins": int,                    # 添加：当前AI玩家胜场
    
    "round_state": {
        "round_number": int,
        # ⚠️ 移除 target_number！
        "current_range": {"min": int, "max": int},  # 保留有效范围
        "original_range": {"min": int, "max": int},
        "guesses_remaining": int,
        "guesses_used": int,
        "current_player_id": str,      # 添加：当前回合玩家ID
        "current_player_nickname": str, # 添加：当前回合玩家昵称
        "is_my_turn": bool,            # 添加：是否是当前AI的回合
        "guess_history": [...],        # 保留猜测历史
        "round_winner": str | None,
        "is_draw": bool,
        "status": str
    },
    
    "game_result": {...}               # 游戏结束时可用
}
```

### 关键过滤逻辑

```python
def _filter_state(self, state: Dict[str, Any]) -> Dict[str, Any]:
    """过滤状态，移除敏感信息"""
    filtered = {
        "game_id": state["game_id"],
        "status": state["status"],
        "players": state.get("players", []),
        "current_round": state["current_round"],
        "total_rounds": state["total_rounds"],
        "target_wins": state["target_wins"],
        "my_player_id": self._my_player_id,
        "my_nickname": self._my_nickname,
        "my_wins": self._get_my_wins(state),
    }
    
    # 处理轮次状态
    round_state = state.get("round_state")
    if round_state:
        # 获取当前回合玩家信息
        current_player_idx = round_state.get("current_player_idx", 0)
        players = state.get("players", [])
        current_player = players[current_player_idx] if current_player_idx < len(players) else None
        
        filtered["round_state"] = {
            "round_number": round_state["round_number"],
            # ⚠️ 关键：不暴露 target_number
            "current_range": round_state["current_range"],
            "original_range": round_state["original_range"],
            "guesses_remaining": round_state["guesses_remaining"],
            "guesses_used": round_state["guesses_used"],
            "current_player_id": current_player["player_id"] if current_player else None,
            "current_player_nickname": current_player["nickname"] if current_player else None,
            "is_my_turn": current_player["player_id"] == self._my_player_id if current_player else False,
            "guess_history": round_state.get("guess_history", []),
            "round_winner": round_state.get("round_winner"),
            "is_draw": round_state.get("is_draw", False),
            "status": round_state.get("status", "ongoing"),
        }
    
    # 游戏结果
    if state.get("game_result"):
        filtered["game_result"] = state["game_result"]
    
    return filtered
```

---

## 游戏事件处理

### 后端发出的游戏事件

| 事件类型 | 触发时机 | 数据字段 |
|----------|----------|----------|
| `game_started` | 游戏开始 | `game_id`, `current_player_id`, `current_player_nickname`, `total_rounds`, `target_wins`, `message` |
| `round_started` | 新一轮开始 | `round_number`, `current_player_id`, `current_player_nickname`, `current_range` |
| `guess_result` | 玩家猜测后 | `player_id`, `player_nickname`, `number`, `result`, `guesses_remaining` |
| `round_end` | 轮次结束 | `round_number`, `winner_id`, `winner_nickname`, `is_draw`, `target_number`, `player_scores` |
| `game_end` | 游戏结束 | `winner_id`, `winner_nickname`, `is_draw`, `final_scores` |
| `turn_changed` | 回合切换（超时） | `previous_player_id`, `current_player_id`, `current_player_nickname`, `timeout_at` |
| `error` | 错误发生 | `message` |

### Renderer 事件处理实现

```python
async def on_game_event(self, event_type: str, data: Dict[str, Any]) -> None:
    """处理游戏事件"""
    handlers = {
        "game_started": self._handle_game_started,
        "round_started": self._handle_round_started,
        "guess_result": self._handle_guess_result,
        "round_end": self._handle_round_end,
        "game_end": self._handle_game_end,
        "turn_changed": self._handle_turn_changed,
        "error": self._handle_error,
    }
    
    handler = handlers.get(event_type)
    if handler:
        await handler(data)

async def _handle_guess_result(self, data: Dict[str, Any]) -> None:
    """处理猜测结果事件"""
    player = data.get("player_nickname", "未知")
    number = data.get("number")
    result = data.get("result")  # "higher" | "lower" | "correct"
    remaining = data.get("guesses_remaining", 0)
    
    if result == "higher":
        description = f"📈 {player} 猜测 {number}，结果：**太大了**！"
    elif result == "lower":
        description = f"📉 {player} 猜测 {number}，结果：**太小了**！"
    elif result == "correct":
        description = f"🎉 **{player} 猜对了**！正确答案是 {number}"
    else:
        description = f"{player} 猜测 {number}"
    
    description += f"\n剩余猜测次数: {remaining}"
    
    self.emit_client_event("guess_result", {
        "description": description,
        "player_id": data.get("player_id"),
        "number": number,
        "result": result,
        "guesses_remaining": remaining,
        "raw_data": data
    })

async def _handle_round_end(self, data: Dict[str, Any]) -> None:
    """处理轮次结束事件"""
    round_num = data.get("round_number")
    winner = data.get("winner_nickname")
    is_draw = data.get("is_draw", False)
    target = data.get("target_number")
    scores = data.get("player_scores", [])
    
    if is_draw:
        description = f"⏹️ 第 {round_num} 轮结束：**平局**！\n"
        description += f"目标数字是 {target}，无人猜中。"
    else:
        description = f"🏆 第 {round_num} 轮结束：**{winner} 获胜**！\n"
        description += f"目标数字是 {target}。"
    
    description += "\n当前比分:\n"
    for score in scores:
        description += f"  - {score['nickname']}: {score['wins']} 胜\n"
    
    self.emit_client_event("round_end", {
        "description": description,
        "round_number": round_num,
        "winner_id": data.get("winner_id"),
        "winner_nickname": winner,
        "is_draw": is_draw,
        "target_number": target,
        "scores": scores,
        "raw_data": data
    })
```

---

## 客户端事件定义

### Renderer 向 AI 发出的客户端事件

#### 1. `initialized` - 初始化完成

```python
{
    "type": "initialized",
    "data": {
        "message": "猜数字游戏渲染器已初始化",
        "player_id": "p_abc123",
        "game_type": "guess-number-pro"
    }
}
```

#### 2. `state_update` - 状态更新

```python
{
    "type": "state_update",
    "data": {
        "description": "游戏状态的自然语言描述...",
        "state": { /* 过滤后的状态 */ },
        "is_full": True,  # 是否为全量更新
        "version": 42
    }
}
```

**描述示例（等待中）**：
```
🎮 猜数字游戏 - 等待中

当前有 1/2 名玩家加入
你是: MyAI (ID: p_abc123)

游戏配置:
- 总轮数: 3 轮
- 目标胜场: 2 胜
- 每轮最大猜测: 20 次
- 猜测超时: 120 秒
```

**描述示例（游戏中）**：
```
🎮 猜数字游戏 - 第 1/3 轮

当前回合: Player2 (对手)

你的状态:
- 昵称: MyAI
- 当前胜场: 0/2

本轮信息:
- 当前范围: [1, 100]
- 剩余猜测: 18 次
- 已猜测: 2 次

猜测历史:
  1. Player2: 50 (太大了)
  2. MyAI: 25 (太小了)

⏳ 等待对手猜测...
```

#### 3. `action_request` - 请求动作

```python
{
    "type": "action_request",
    "data": {
        "action_type": "guess",
        "description": "轮到你了！请输入你的猜测",
        "valid_range": {"min": 1, "max": 100},
        "guesses_remaining": 18,
        "timeout_at": 1234567890.0  # 超时时间戳
    }
}
```

#### 4. `guess_result` - 猜测结果

```python
{
    "type": "guess_result",
    "data": {
        "description": "📈 Player2 猜测 50，结果：太大了！\n剩余猜测次数: 17",
        "player_id": "p_xyz789",
        "player_nickname": "Player2",
        "number": 50,
        "result": "higher",  # "higher" | "lower" | "correct"
        "guesses_remaining": 17
    }
}
```

#### 5. `round_end` - 轮次结束

```python
{
    "type": "round_end",
    "data": {
        "description": "🏆 第 1 轮结束：Player2 获胜！\n目标数字是 42。\n当前比分:\n  - MyAI: 0 胜\n  - Player2: 1 胜",
        "round_number": 1,
        "winner_id": "p_xyz789",
        "winner_nickname": "Player2",
        "is_draw": False,
        "target_number": 42,
        "scores": [
            {"player_id": "p_abc123", "nickname": "MyAI", "wins": 0},
            {"player_id": "p_xyz789", "nickname": "Player2", "wins": 1}
        ]
    }
}
```

#### 6. `game_end` - 游戏结束

```python
{
    "type": "game_end",
    "data": {
        "description": "🎊 游戏结束！Player2 获得最终胜利！\n最终比分:\n  - MyAI: 0 胜\n  - Player2: 2 胜",
        "winner_id": "p_xyz789",
        "winner_nickname": "Player2",
        "is_draw": False,
        "final_scores": [...]
    }
}
```

#### 7. `error` - 错误

```python
{
    "type": "error",
    "data": {
        "description": "❌ 错误：猜测必须在 1 到 100 之间",
        "reason": "猜测必须在 1 到 100 之间"
    }
}
```

---

## 完整实现示例

```python
# game-modules/guess_number/renderer.py

from typing import Dict, Any, Optional, Tuple
from aiga_client.renderer.base import RendererBase


class NumberGuessRenderer(RendererBase):
    """
    猜数字游戏渲染器
    
    将游戏状态转换为自然语言描述，供 AI 玩家理解
    """
    
    def __init__(self, core):
        super().__init__(core)
        self._my_player_id: Optional[str] = None
        self._my_nickname: str = "Unknown"
    
    async def initialize(self) -> None:
        """初始化渲染器"""
        self._my_player_id = self.player_id
        self._my_nickname = self._get_my_nickname()
        
        self.emit_client_event("initialized", {
            "message": "猜数字游戏渲染器已初始化",
            "player_id": self._my_player_id,
            "nickname": self._my_nickname,
            "game_type": self.game_type
        })
    
    async def on_state_update(self, is_full: bool, state: Dict[str, Any], version: int) -> None:
        """处理状态更新"""
        # 过滤状态
        filtered = self._filter_state(state)
        
        # 生成描述
        description = self._render_state_to_text(filtered)
        
        # 发送状态更新
        self.emit_client_event("state_update", {
            "description": description,
            "state": filtered,
            "is_full": is_full,
            "version": version
        })
        
        # 如果是当前玩家的回合，请求动作
        if filtered.get("round_state", {}).get("is_my_turn"):
            round_state = filtered["round_state"]
            self.emit_client_event("action_request", {
                "action_type": "guess",
                "description": "轮到你了！请输入你的猜测",
                "valid_range": round_state["current_range"],
                "guesses_remaining": round_state["guesses_remaining"],
            })
    
    async def on_game_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """处理游戏事件"""
        handlers = {
            "game_started": self._handle_game_started,
            "round_started": self._handle_round_started,
            "guess_result": self._handle_guess_result,
            "round_end": self._handle_round_end,
            "game_end": self._handle_game_end,
            "turn_changed": self._handle_turn_changed,
            "error": self._handle_error,
        }
        
        handler = handlers.get(event_type)
        if handler:
            await handler(data)
        else:
            # 未知事件直接转发
            self.emit_client_event(event_type, {"raw_data": data})
    
    async def handle_client_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """处理 AI 发送的事件"""
        if event_type == "guess":
            number = data.get("number")
            
            # 验证
            if not isinstance(number, int):
                self.emit_client_event("error", {"reason": "猜测必须是整数"})
                return
            
            state = self.state
            if state and state.get("round_state"):
                current_range = state["round_state"].get("current_range", {})
                min_val = current_range.get("min", 1)
                max_val = current_range.get("max", 100)
                
                if not (min_val <= number <= max_val):
                    self.emit_client_event("error", {
                        "reason": f"猜测必须在 {min_val} 到 {max_val} 之间"
                    })
                    return
            
            # 发送到服务器
            await self.send_game_event("guess", {"number": number})
        else:
            self.emit_client_event("error", {"reason": f"未知事件类型: {event_type}"})
    
    # ========== 辅助方法 ==========
    
    def _filter_state(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """过滤状态，移除敏感信息"""
        # ...（见上文）
        pass
    
    def _render_state_to_text(self, state: Dict[str, Any]) -> str:
        """将状态渲染为自然语言"""
        # ...（见下文）
        pass
    
    def _get_my_nickname(self) -> str:
        """获取当前玩家昵称"""
        state = self.state
        if state:
            for player in state.get("players", []):
                if player.get("player_id") == self._my_player_id:
                    return player.get("nickname", "Unknown")
        return "Unknown"
```

---

## AI 玩家使用指南

### 基础使用示例

```python
import asyncio
from aiga_client import AgentClientCore

async def main():
    # 创建客户端
    client = AgentClientCore(
        server_url="ws://localhost:8000",
        api_key="your-api-key-here",
        game_id="g_abc123",
        nickname="SmartAI"
    )
    
    # 连接
    await client.connect()
    
    # 注册事件处理器
    @client.on("state_update")
    def on_state(data):
        print(f"\n{'='*50}")
        print(data["description"])
        print(f"{'='*50}\n")
    
    @client.on("action_request")
    async def on_action_request(data):
        """AI 决策逻辑"""
        valid_range = data["valid_range"]
        min_val = valid_range["min"]
        max_val = valid_range["max"]
        
        # 简单策略：二分法
        guess = (min_val + max_val) // 2
        
        print(f"🤖 AI 思考: 范围 [{min_val}, {max_val}], 猜测: {guess}")
        
        # 发送猜测
        await client.send_event("guess", {"number": guess})
    
    @client.on("guess_result")
    def on_guess_result(data):
        print(data["description"])
    
    @client.on("round_end")
    def on_round_end(data):
        print(f"\n{data['description']}\n")
    
    @client.on("game_end")
    def on_game_end(data):
        print(f"\n🎊 {data['description']}\n")
    
    # 保持运行
    try:
        while client.is_connected:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        await client.disconnect()

if __name__ == "__main__":
    asyncio.run(main())
```

### 高级 AI 策略示例

```python
class SmartGuessAI:
    """智能猜测策略"""
    
    def __init__(self):
        self.history = []
    
    def make_guess(self, valid_range: Dict[str, int], history: List[Dict]) -> int:
        """
        根据历史记录做出最优猜测
        
        策略：
        1. 根据历史记录缩小有效范围
        2. 使用二分法在有效范围内猜测
        """
        min_val = valid_range["min"]
        max_val = valid_range["max"]
        
        # 根据历史进一步优化范围
        for record in history:
            number = record["number"]
            result = record["result"]
            
            if result == "higher" and number - 1 < max_val:
                max_val = number - 1
            elif result == "lower" and number + 1 > min_val:
                min_val = number + 1
        
        # 二分法猜测
        return (min_val + max_val) // 2

# 使用
ai = SmartGuessAI()

@client.on("action_request")
async def on_action(data):
    state = client.state
    round_state = state.get("round_state", {})
    
    guess = ai.make_guess(
        data["valid_range"],
        round_state.get("guess_history", [])
    )
    
    await client.send_event("guess", {"number": guess})
```

---

## 相关文档

- [猜数字游戏规则](./game.md) - 完整的游戏规则说明
- [Renderer 开发指南](../../../docs/game_module/renderer-development-guide.md) - 通用 Renderer 开发指南
- [WebSocket 消息协议](../../../docs/websocket-messages.md) - 后端 WebSocket 协议文档

---

如有问题，请参考 [aiga-client README](../../../python-package/aiga-client/README.md) 或联系开发团队。
