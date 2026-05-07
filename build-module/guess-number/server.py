"""
猜数字 Pro Plus 游戏服务器实现

此模块实现 GameInterface 接口，供 AIGA 后端加载使用。
必须在 __init__.py 中暴露 game_factory 工厂函数。
"""
import random
import time
import logging
from dataclasses import dataclass, field, asdict
from typing import Dict, Any, List, Optional

from aiga_bricks import GameInterface
from aiga_bricks.utils import relog
from aiga_bricks.utils.markers import (
    mark_event_descriptor,
    mark_server_descriptor,
    mark_game_actions,
)

logger = relog(logging.getLogger(__name__), "server")

# ========== 调试标记注册 ==========

mark_event_descriptor({
    "initialized": ["Initialized:", "$player_id"],
    "state_update": ["State Version:", "$version"],
    "state_sync": ["State Sync:", "$version"],
    "your_turn": ["Range:", "$valid_range"],
    "round_started": ["Round", "$round_number", ":", "$first_player"],
    "guess_result":   ["Guess Result:", "$player_id", "$result"],
    "turn_switched":  ["Turn Switched:", "$current_player"],
    "round_ended":    ["Round Ended:", "$winner", "$target"],
    "game_ended":     ["Game Ended:", "$winner"],
})

mark_server_descriptor([
    ("round",        "当前回合"),
    ("status",       "游戏状态"),
    ("total_rounds", "总轮数"),
    ("target_wins",  "目标胜场"),
    ("max_guesses",  "最大猜测次数"),
])

mark_game_actions({
    "round_started": {"round_number": 1, "min_number": 1, "max_number": 100, "first_player": "player_1"},
    "guess_result":  {"player_id": "player_1", "guess": 50, "result": "too_low"},
    "turn_switched": {"current_player": "player_2"},
    "round_ended":   {"winner": "player_1", "target": 42, "round": 1},
    "game_ended":    {"winner": "player_1", "final_score": {"player_1": 2, "player_2": 0}},
})


@dataclass
class GameConfig:
    """游戏配置"""
    min_number: int = 1
    max_number: int = 100
    total_rounds: int = 3
    target_wins: int = 2
    max_guesses: int = 20
    guess_timeout: int = 120
    enable_decay: bool = True
    decay_value: int = 10

    @classmethod
    def from_dict(cls, config: Dict[str, Any]) -> 'GameConfig':
        """从配置字典创建 GameConfig 实例"""
        # 处理嵌套的 group 配置结构
        random_range = config.get("random_range", {})
        range_decay = config.get("range_decay", {})

        return cls(
            min_number=random_range.get("min", 1),
            max_number=random_range.get("max", 100),
            total_rounds=config.get("total_rounds", 3),
            target_wins=config.get("target_wins", 2),
            max_guesses=config.get("max_guesses", 20),
            guess_timeout=config.get("guess_timeout", 120),
            enable_decay=range_decay.get("enabled", True),
            decay_value=range_decay.get("value", 10)
        )

    def validate(self) -> None:
        """验证配置合法性"""
        if self.min_number < 0:
            raise ValueError("min_number must be >= 0")
        if self.max_number <= self.min_number:
            raise ValueError("max_number must be > min_number")
        if self.total_rounds < 1:
            raise ValueError("total_rounds must be >= 1")
        if self.target_wins < 1 or self.target_wins > self.total_rounds:
            raise ValueError("target_wins must be between 1 and total_rounds")
        if self.max_guesses < 2:
            raise ValueError("max_guesses must be >= 2")
        if self.guess_timeout < 10:
            raise ValueError("guess_timeout must be >= 10")
        if self.decay_value < 1:
            raise ValueError("decay_value must be >= 1")
        if self.decay_value >= (self.max_number - self.min_number):
            raise ValueError("decay_value must be less than number range")


@dataclass
class Player:
    """玩家信息"""
    id: str
    nickname: str
    wins: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Guess:
    """猜测记录"""
    player_id: str
    guess_number: int
    result: str  # "too_low", "too_high", "correct"
    timestamp: int

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Round:
    """轮次信息"""
    round_number: int
    min_number: int
    max_number: int
    target_number: int
    current_player: str
    guess_count: int = 0
    guess_history: List[Guess] = field(default_factory=list)
    winner: Optional[str] = None
    status: str = "playing"  # "playing", "finished"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "round_number": self.round_number,
            "min_number": self.min_number,
            "max_number": self.max_number,
            "target_number": self.target_number,
            "current_player": self.current_player,
            "guess_count": self.guess_count,
            "guess_history": [g.to_dict() for g in self.guess_history],
            "winner": self.winner,
            "status": self.status
        }


@dataclass
class GameState:
    """游戏状态"""
    game_id: str
    status: str  # "waiting", "playing", "finished"
    players: List[Player]
    config: Dict[str, Any]
    current_round: int
    target_wins: int
    rounds: List[Round]
    winner: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "game_id": self.game_id,
            "status": self.status,
            "players": [p.to_dict() for p in self.players],
            "config": self.config,
            "current_round": self.current_round,
            "target_wins": self.target_wins,
            "rounds": [r.to_dict() for r in self.rounds],
            "winner": self.winner
        }

    def get_current_round(self) -> Optional[Round]:
        """获取当前轮次"""
        if 1 <= self.current_round <= len(self.rounds):
            return self.rounds[self.current_round - 1]
        return None


class GuessNumberGame(GameInterface):
    """猜数字游戏主类"""

    def __init__(self, game_id: str) -> None:
        """
        初始化游戏接口
        
        Args:
            game_id: 游戏唯一ID
        """
        super().__init__(game_id)
        self.config: Optional[GameConfig] = None
        self.state: Optional[GameState] = None
        self.players: List[Player] = []

    def setup(self, config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        设置游戏配置
        
        Args:
            config: 配置字典（嵌套结构）
            
        Returns:
            None 表示成功，Dict 表示失败信息
        """
        try:
            self.config = GameConfig.from_dict(config)
            self.config.validate()
            return None
        except (ValueError, TypeError) as e:
            logger.error("Invalid config: %s", str(e))
            return {"field": "config", "error": str(e)}

    async def initialize(self) -> bool:
        """
        初始化游戏
        
        Returns:
            bool: 是否成功初始化
        """
        self.state = GameState(
            game_id=self.game_id,
            status="waiting",
            players=[],
            config=asdict(self.config) if self.config else {},
            current_round=0,
            target_wins=self.config.target_wins if self.config else 2,
            rounds=[],
            winner=None
        )
        logger.info("Game %s initialized", self.game_id)
        return True

    def get_state(self) -> Dict[str, Any]:
        """
        获取当前游戏状态
        
        Returns:
            游戏状态字典（隐藏进行中的目标数字）
        """
        if not self.state:
            return {}
            
        state_dict = self.state.to_dict()
        
        # 隐藏进行中的轮次的目标数字
        current_round = self.state.get_current_round()
        if current_round and current_round.status == "playing":
            for round_data in state_dict.get("rounds", []):
                if round_data.get("status") == "playing":
                    round_data["target_number"] = None
        
        return state_dict

    async def on_game_event(self, player_id: str, event_type: str, data: Dict[str, Any]) -> None:
        """
        处理游戏事件
        
        Args:
            player_id: 玩家ID
            event_type: 事件类型
            data: 事件数据
        """
        if event_type == "guess":
            await self._handle_guess(player_id, data)

    async def on_system_event(self, event_type: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理系统事件
        
        Args:
            event_type: 事件类型
            data: 事件数据
            
        Returns:
            Dict[str, Any]: 处理结果
        """
        if event_type == "start_game":
            return await self._handle_start_game(data)
        elif event_type == "add_player":
            return await self._handle_add_player(data)
        elif event_type == "player_disconnect":
            return await self._handle_player_disconnect(data)
        elif event_type == "force_end":
            return await self._handle_force_end(data)
        elif event_type == "force_stop":
            return await self._handle_force_stop(data)
        else:
            return {"success": False, "message": f"Unknown system event: {event_type}"}

    def is_game_over(self) -> bool:
        """检查游戏是否结束"""
        return self.state is not None and self.state.status == "finished"

    def is_full(self) -> bool:
        """检查游戏是否满员"""
        return len(self.players) >= 2

    # ==================== 事件处理方法 ====================

    async def _handle_guess(self, player_id: str, data: Dict[str, Any]) -> None:
        """处理猜测事件"""
        # 验证游戏状态
        if not self.state or self.state.status != "playing":
            return

        # 验证轮到该玩家
        current_round = self.state.get_current_round()
        if not current_round or current_round.current_player != player_id:
            return

        # 处理猜测
        guess_number = data.get("guess_number")
        if not self._is_valid_guess(guess_number, current_round):
            return

        logger.debug("Player %s guessed %d", player_id, guess_number)

        # 处理猜测
        result = self._process_guess(player_id, guess_number, current_round)

        # 检查是否猜中
        if result == "correct":
            await self._end_round(player_id)
        else:
            # 检查是否达到最大次数
            if current_round.guess_count >= self.config.max_guesses:
                await self._end_round(None)  # 平局
            else:
                # 切换玩家
                await self._switch_player()

        # 通知状态变更（必须在发送游戏事件之前）
        await self.notify_state_changed(True)

        # 广播猜测结果
        await self._emit_guess_result(player_id, guess_number, result)

    async def _handle_start_game(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理开始游戏事件"""
        # 验证状态
        if not self.state or self.state.status != "waiting":
            return {"success": False, "message": "Game is not in waiting status"}

        # 验证玩家数量
        if len(self.players) < 2:
            return {"success": False, "message": "Not enough players"}

        # 初始化第1轮
        self.state.status = "playing"
        logger.info("Game started with %d players", len(self.players))
        await self._start_round(1)

        # 通知状态变更
        await self.notify_state_changed(True)
        
        return {"success": True, "message": "Game started"}

    async def _handle_add_player(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理添加玩家事件"""
        player_id = data.get("player_id")
        nickname = data.get("nickname", "Unknown")
        
        if not player_id:
            return {"success": False, "message": "player_id is required"}
        
        if len(self.players) >= 2:
            return {"success": False, "message": "Game is full"}
        
        # 检查是否已存在
        for p in self.players:
            if p.id == player_id:
                return {"success": False, "message": "Player already exists"}
        
        self.players.append(Player(id=player_id, nickname=nickname))
        if self.state:
            self.state.players.append(Player(id=player_id, nickname=nickname))
        
        logger.info("Player %s (%s) joined", player_id, nickname)
        await self.notify_state_changed(True)
        return {"success": True, "message": f"Player {nickname} added"}

    async def _handle_player_disconnect(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理玩家断线事件"""
        disconnected_player = data.get("player_id")
        logger.warning("Player %s disconnected", disconnected_player)

        # 找到对方玩家
        winner = None
        for player in self.players:
            if player.id != disconnected_player:
                winner = player.id
                break

        # 结束游戏
        if self.state:
            self.state.status = "finished"
            self.state.winner = winner

        # 通知状态变更（必须在发送游戏事件之前）
        await self.notify_state_changed(True)

        # 发送游戏结束事件
        await self._emit_game_ended("player_disconnected")

        return {"success": True, "message": "Player disconnected handled"}

    async def _handle_force_end(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理强制结束事件"""
        if self.state:
            self.state.status = "finished"

            # 根据当前比分确定胜者
            if self.state.players:
                max_wins = max(p.wins for p in self.state.players)
                winners = [p.id for p in self.state.players if p.wins == max_wins]
                self.state.winner = winners[0] if len(winners) == 1 else None

            # 通知状态变更（必须在发送游戏事件之前）
            await self.notify_state_changed(True)
            await self._emit_game_ended("force_end")

        return {"success": True, "message": "Game force ended"}

    async def _handle_force_stop(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理强制停止事件"""
        logger.warning("Game force stopped by admin")
        if self.state:
            self.state.status = "finished"
            await self.notify_state_changed(True)
        
        return {"success": True, "message": "Game force stopped"}

    # ==================== 辅助方法 ====================

    def _is_valid_guess(self, guess_number: int, current_round: Round) -> bool:
        """验证猜测是否合法"""
        return (
            isinstance(guess_number, int) and
            current_round.min_number <= guess_number <= current_round.max_number
        )

    def _process_guess(self, player_id: str, guess_number: int, current_round: Round) -> str:
        """处理猜测，返回结果"""
        target = current_round.target_number

        if guess_number == target:
            result = "correct"
        elif guess_number < target:
            result = "too_low"
        else:
            result = "too_high"

        # 记录猜测
        current_round.guess_history.append(Guess(
            player_id=player_id,
            guess_number=guess_number,
            result=result,
            timestamp=int(time.time())
        ))
        current_round.guess_count += 1

        return result

    async def _end_round(self, winner: Optional[str]) -> None:
        """结束当前轮次"""
        current_round = self.state.get_current_round()
        if not current_round:
            return

        current_round.winner = winner
        current_round.status = "finished"

        # 更新胜场数
        if winner:
            for player in self.state.players:
                if player.id == winner:
                    player.wins += 1
                    break

        logger.info("Round %d ended, winner: %s", current_round.round_number, winner or "none")

        # 检查游戏是否结束
        if self._check_game_over():
            # 通知状态变更（必须在发送游戏事件之前）
            await self.notify_state_changed(True)
            # 发送轮次结束事件
            await self._emit_round_ended(current_round)
            return

        # 游戏继续，开始下一轮
        if self.state.current_round < self.config.total_rounds:
            # 通知状态变更（必须在发送游戏事件之前）
            await self.notify_state_changed(True)
            # 发送轮次结束事件
            await self._emit_round_ended(current_round)
            # 开始新轮（需要发送 round_started 事件）
            await self._start_round(self.state.current_round + 1, send_event=True)

    async def _start_round(self, round_number: int, send_event: bool = True) -> None:
        """开始新轮次

        Args:
            round_number: 轮次编号
            send_event: 是否发送 round_started 事件（仅内部调用时可为 False）
        """
        # 计算数字范围
        min_num = self.config.min_number
        max_num = self.config.max_number

        if self.config.enable_decay and round_number > 1:
            decay = (round_number - 1) * self.config.decay_value
            max_num = max(min_num + 1, max_num - decay)

        # 生成目标数字
        target = random.randint(min_num, max_num)

        # 确定首位玩家
        if round_number == 1:
            first_player = random.choice([p.id for p in self.players])
        else:
            # 上轮胜者先猜，平局则交替
            prev_round = self.state.rounds[-1]
            if prev_round.winner:
                first_player = prev_round.winner
            else:
                prev_first = prev_round.current_player
                first_player = [p.id for p in self.players if p.id != prev_first][0]

        # 创建轮次
        new_round = Round(
            round_number=round_number,
            min_number=min_num,
            max_number=max_num,
            target_number=target,
            current_player=first_player,
            guess_count=0,
            guess_history=[],
            winner=None,
            status="playing"
        )

        self.state.rounds.append(new_round)
        self.state.current_round = round_number

        logger.info("Round %d started (range: %d-%d)", round_number, min_num, max_num)

        # 发送轮次开始事件
        if send_event:
            await self.notify_state_changed(True)
            await self._emit_round_started(new_round)

    def _check_game_over(self) -> bool:
        """检查游戏是否结束，返回是否结束"""
        # 检查是否达到目标胜场
        for player in self.state.players:
            if player.wins >= self.config.target_wins:
                self.state.status = "finished"
                self.state.winner = player.id
                return True

        # 检查是否完成所有轮次
        if self.state.current_round >= self.config.total_rounds:
            self.state.status = "finished"

            # 确定胜者
            max_wins = max(p.wins for p in self.state.players)
            winners = [p.id for p in self.state.players if p.wins == max_wins]
            self.state.winner = winners[0] if len(winners) == 1 else None

            return True

        if self.state.status == "finished":
            logger.info("Game over, winner: %s", self.state.winner)

        return False

    async def _switch_player(self) -> None:
        """切换当前玩家"""
        current_round = self.state.get_current_round()
        if not current_round:
            return

        current_player = current_round.current_player

        # 切换到另一位玩家
        for player in self.players:
            if player.id != current_player:
                current_round.current_player = player.id
                break

        # 通知状态变更（必须在发送游戏事件之前）
        await self.notify_state_changed(True)

        # 发送回合切换事件
        await self._emit_turn_switched(current_player, current_round.current_player, "guess_made")

    # ==================== 事件发送方法 ====================

    async def _emit_round_started(self, round_data: Round) -> None:
        """发送轮次开始事件"""
        for player in self.players:
            await self.emit_game_event(player.id, "round_started", {
                "round_number": round_data.round_number,
                "min_number": round_data.min_number,
                "max_number": round_data.max_number,
                "first_player": round_data.current_player
            })

    async def _emit_guess_result(self, player_id: str, guess_number: int, result: str) -> None:
        """发送猜测结果事件"""
        current_round = self.state.get_current_round()
        remaining = self.config.max_guesses - current_round.guess_count

        for player in self.players:
            await self.emit_game_event(player.id, "guess_result", {
                "player_id": player_id,
                "guess_number": guess_number,
                "result": result,
                "remaining_guesses": remaining
            })

    async def _emit_turn_switched(self, previous: str, current: str, reason: str) -> None:
        """发送回合切换事件"""
        for player in self.players:
            await self.emit_game_event(player.id, "turn_switched", {
                "previous_player": previous,
                "current_player": current,
                "reason": reason
            })

    async def _emit_round_ended(self, round_data: Round) -> None:
        """发送轮次结束事件"""
        reason = "correct_guess" if round_data.winner else "max_guesses_reached"

        for player in self.players:
            await self.emit_game_event(player.id, "round_ended", {
                "round_number": round_data.round_number,
                "winner": round_data.winner,
                "target_number": round_data.target_number,
                "reason": reason
            })

    async def _emit_game_ended(self, reason: str) -> None:
        """发送游戏结束事件"""
        final_scores = {p.id: p.wins for p in self.state.players}

        for player in self.players:
            await self.emit_game_event(player.id, "game_ended", {
                "winner": self.state.winner,
                "final_scores": final_scores,
                "reason": reason
            })


# 工厂函数 - AIGA 后端通过此函数创建游戏实例
def game_factory(game_id: str) -> GuessNumberGame:
    """
    创建猜数字游戏实例的工厂函数
    
    Args:
        game_id: 游戏唯一标识符
        
    Returns:
        GuessNumberGame: 游戏实例
    """
    return GuessNumberGame(game_id)
