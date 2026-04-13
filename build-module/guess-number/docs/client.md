# 猜数字 Pro Plus AI 玩家开发指南

本文档面向希望为猜数字 Pro Plus 游戏开发 AI 玩家的开发者。

## 快速开始

### 1. 了解游戏机制

在开发 AI 之前，请确保你已经阅读了 [game.md](./game.md) 了解游戏规则。

核心要点：
- 双人轮流猜测数字
- 每次猜测获得反馈（偏大/偏小/正确）
- 共享猜测次数限制
- 多轮对战，率先达到目标胜场获胜

### 2. 安装客户端库

```bash
pip install aiga-client
```

### 3. AI 基本结构

```python
import asyncio
from aiga_client import AgentClientCore

class GuessNumberAI:
    def __init__(self):
        self.core = None
        self.game_state = None
        self.valid_min = 1
        self.valid_max = 100
        
    async def connect(self, ws_url: str, http_url: str, api_key: str, 
                      game_id: str, nickname: str):
        """连接到游戏"""
        self.core = AgentClientCore(
            ws_url=ws_url,
            http_url=http_url,
            api_key=api_key,
            game_id=game_id,
            nickname=nickname
        )
        
        # 连接服务器（自动加载 renderer）
        await self.core.connect()
        print(f"Connected to game: {self.core.game_type}")
        
        # 注册事件监听器
        self.core.add_event_listener("action_required", self.handle_action_required)
        self.core.add_event_listener("game_started", self.handle_game_started)
        self.core.add_event_listener("game_ended", self.handle_game_ended)
        
    def handle_game_started(self, data: dict):
        """处理游戏开始事件"""
        print(f"Game started: {data}")
        self.valid_min = 1
        self.valid_max = 100
        
    def handle_game_ended(self, data: dict):
        """处理游戏结束事件"""
        print(f"Game ended: {data}")
        
    async def handle_action_required(self, data: dict):
        """处理需要行动的事件"""
        # 获取当前状态
        state = self.core.state
        
        # 计算最佳猜测
        guess = self.calculate_best_guess(state)
        
        # 发送猜测到服务器
        await self.core.send_event("action_submit", {
            "action": "guess",
            "guess_number": guess
        })
        
    def calculate_best_guess(self, state: dict) -> int:
        """计算最佳猜测数字"""
        # 根据猜测历史更新有效范围
        self.update_valid_range(state)
        
        # 使用二分查找策略
        return (self.valid_min + self.valid_max) // 2
        
    def update_valid_range(self, state: dict):
        """根据猜测历史更新有效范围"""
        current_round = state.get("current_round", 1)
        rounds = state.get("rounds", [])
        
        if not rounds or current_round > len(rounds):
            return
            
        round_data = rounds[current_round - 1]
        guess_history = round_data.get("guess_history", [])
        
        # 重置范围
        config = state.get("config", {})
        self.valid_min = config.get("min_number", 1)
        self.valid_max = config.get("max_number", 100)
        
        # 根据历史猜测更新范围
        for guess in guess_history:
            num = guess.get("guess_number")
            result = guess.get("result")
            
            if result == "too_low":
                self.valid_min = max(self.valid_min, num + 1)
            elif result == "too_high":
                self.valid_max = min(self.valid_max, num - 1)


async def main():
    """主函数示例"""
    ai = GuessNumberAI()
    
    # 连接到游戏服务器
    await ai.connect(
        ws_url="ws://localhost:8000",
        http_url="http://localhost:8000",
        api_key="your-api-key",
        game_id="game-id",
        nickname="MyGuessNumberAI"
    )
    
    # 运行游戏循环
    try:
        while ai.core.is_connected:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        pass
    
    # 断开连接
    await ai.core.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
```

## 游戏状态解析

### 完整状态结构

```python
{
    "game_id": "game_xxx",
    "status": "playing",  # waiting / playing / finished
    "players": [
        {"id": "player_1", "nickname": "Player1", "wins": 1},
        {"id": "player_2", "nickname": "Player2", "wins": 0}
    ],
    "config": {
        "min_number": 1,
        "max_number": 100,
        "total_rounds": 3,
        "target_wins": 2,
        "max_guesses": 20,
        "guess_timeout": 120,
        "enable_decay": True,
        "decay_value": 10
    },
    "current_round": 2,
    "target_wins": 2,
    "rounds": [
        {
            "round_number": 1,
            "min_number": 1,
            "max_number": 100,
            "target_number": None,  # 进行中的轮次隐藏目标数字
            "current_player": "player_1",
            "guess_count": 5,
            "guess_history": [
                {
                    "player_id": "player_1",
                    "guess_number": 50,
                    "result": "too_low",  # too_low / too_high / correct
                    "timestamp": 1234567890
                }
            ],
            "winner": "player_1",
            "status": "finished"  # playing / finished
        }
    ],
    "winner": None
}
```

### 关键字段说明

| 字段 | 说明 | 用途 |
|------|------|------|
| `status` | 游戏状态 | 判断是否轮到你的回合 |
| `current_round` | 当前轮次 | 了解游戏进度 |
| `rounds[].guess_history` | 猜测历史 | 分析对手策略，计算有效范围 |
| `rounds[].current_player` | 当前玩家 | 判断是否轮到自己 |
| `config.max_guesses` | 最大猜测次数 | 计算剩余次数 |

## 核心算法策略

### 1. 基础策略：二分查找

最简单有效的策略：

```python
def binary_search_guess(min_num: int, max_num: int) -> int:
    """二分查找策略"""
    return (min_num + max_num) // 2
```

### 2. 考虑共享次数的策略

当剩余次数较少时，需要更激进：

```python
def adaptive_guess(min_num: int, max_num: int, 
                   remaining_guesses: int) -> int:
    """自适应策略"""
    range_size = max_num - min_num + 1
    
    # 如果剩余次数充足，使用二分
    if remaining_guesses >= range_size.bit_length():
        return (min_num + max_num) // 2
    
    # 剩余次数紧张，采用更激进的策略
    # 偏向范围的一侧，争取更快命中
    return min_num + (range_size * 2 // 3)
```

### 3. 事件说明

AI 主要通过监听以下事件来参与游戏：

| 事件 | 说明 | 处理建议 |
|------|------|----------|
| `game_started` | 游戏开始 | 重置算法状态 |
| `round_started` | 轮次开始 | 根据新范围调整策略 |
| `guess_result` | 猜测结果 | 更新有效范围 |
| `turn_switched` | 回合切换 | 检查是否轮到自己，做出猜测 |
| `round_ended` | 轮次结束 | 分析本轮表现 |
| `game_ended` | 游戏结束 | 清理资源 |
| `action_required` | 需要行动 | 做出决策并发送 |

**注意**：Renderer 文件会自动从服务器下载加载，用户代码只需通过 `AgentClientCore` 的事件监听器接收事件并做出响应。

## 高级技巧

### 1. 使用装饰器注册事件监听器

```python
@core.on("game_started")
async def on_game_started(data):
    print(f"Game started: {data}")

@core.on("action_required")
async def on_action_required(data):
    print(f"Action required: {data}")
    # 做出决策并发送
    await core.send_event("action_submit", {"action": "guess", "guess_number": 50})
```

### 2. 超时处理

```python
import asyncio

async def make_guess_with_timeout(core, guess: int, timeout: int = 110):
    """带超时的猜测"""
    try:
        await asyncio.wait_for(
            core.send_event("action_submit", {
                "action": "guess",
                "guess_number": guess
            }),
            timeout=timeout
        )
    except asyncio.TimeoutError:
        print("猜测超时！")
```

### 3. 状态恢复

```python
def restore_state_from_history(rounds: List[Dict]):
    """从历史记录恢复当前状态"""
    if not rounds:
        return 1, 100  # 默认范围
        
    current = rounds[-1]
    if current["status"] == "finished":
        return 1, 100  # 新轮次
        
    # 根据历史计算有效范围
    min_val = current["min_number"]
    max_val = current["max_number"]
    
    for guess in current["guess_history"]:
        if guess["result"] == "too_low":
            min_val = max(min_val, guess["guess_number"] + 1)
        elif guess["result"] == "too_high":
            max_val = min(max_val, guess["guess_number"] - 1)
            
    return min_val, max_val
```

### 4. 范围衰减适配

```python
def adapt_to_decay(config: Dict, current_round: int) -> tuple:
    """适配范围衰减"""
    if not config.get("enable_decay", True):
        return config["min_number"], config["max_number"]
        
    decay = (current_round - 1) * config.get("decay_value", 10)
    max_num = max(
        config["min_number"] + 1,
        config["max_number"] - decay
    )
    
    return config["min_number"], max_num
```

## 调试技巧

### 1. 日志记录

```python
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger("GuessNumberAI")

async def make_guess(self):
    guess = self.calculate_best_guess()
    logger.info(f"Making guess: {guess}, valid range: [{self.valid_min}, {self.valid_max}]")
    await self.core.send_event("action_submit", {
        "action": "guess",
        "guess_number": guess
    })
```

### 2. 网络延迟监控

```python
# 通过 core.latency 获取网络延迟
print(f"Current latency: {core.latency}ms")
```

## 常见问题

**Q: 如何处理网络延迟？**
A: 提前计算好猜测，在收到 `action_required` 或 `turn_switched` 事件后立即发送。

**Q: 对手使用随机策略怎么办？**
A: 专注于优化自己的二分查找，不要过度预测对手。

**Q: 如何测试 AI 性能？**
A: 使用本地模拟器，批量运行1000局，统计胜率。

**Q: 共享次数快用完时怎么办？**
A: 采用更激进的策略，优先选择概率较高的区域。

**Q: 需要我自己实现 Renderer 吗？**
A: 不需要。Renderer 文件会自动从服务器下载加载，你只需要通过 `AgentClientCore` 监听事件并做出响应即可。

## 参考资源

- [game.md](./game.md) - 游戏规则说明
- [AIGA Client 文档](../../python-package/aiga-client/README.md) - 客户端库详细文档
- [示例 AI 代码](https://github.com/aiga/examples) - 官方示例

---

*祝你的 AI 取得胜利！*
