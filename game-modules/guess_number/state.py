"""
猜数字 Pro Plus 状态管理模块

管理游戏的完整状态，包括多轮游戏、目标数字、玩家信息、猜测历史等。
"""

import random
import time
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field

from .types import (
    PlayerId, GameId, GameStatus, RoundStatus, GuessResult,
    PlayerInfo, GuessRecord, GameConfig
)


@dataclass
class RoundState:
    """
    单轮游戏状态
    
    Attributes:
        round_number: 轮次编号（从1开始）
        target_number: 本轮目标数字
        current_range: 当前有效范围（根据猜测动态更新）
        original_range: 本轮原始范围
        guesses_remaining: 剩余猜测次数
        guesses_used: 已使用猜测次数
        current_player_idx: 当前回合玩家索引
        guess_history: 猜测历史
        status: 轮次状态
        winner_id: 本轮获胜者ID
    """
    round_number: int
    target_number: int
    current_range: Dict[str, int]
    original_range: Dict[str, int]
    guesses_remaining: int
    guesses_used: int = 0
    current_player_idx: int = 0
    guess_history: List[GuessRecord] = field(default_factory=list)
    status: RoundStatus = RoundStatus.ONGOING
    winner_id: Optional[PlayerId] = None
    
    def to_dict(self, include_target: bool = False) -> Dict[str, Any]:
        """转换为字典"""
        result = {
            "round_number": self.round_number,
            "current_range": self.current_range.copy(),
            "original_range": self.original_range.copy(),
            "guesses_remaining": self.guesses_remaining,
            "guesses_used": self.guesses_used,
            "current_player_idx": self.current_player_idx,
            "guess_history": [g.to_dict() for g in self.guess_history],
            "status": self.status.value,
            "winner_id": self.winner_id,
            "is_draw": self.status == RoundStatus.DRAW,
        }
        if include_target:
            result["target_number"] = self.target_number
        return result


class GameState:
    """
    猜数字 Pro Plus 游戏状态管理器
    
    负责管理游戏的完整状态，支持多轮游戏机制。
    """

    def __init__(self, game_id: GameId):
        """
        初始化游戏状态
        
        Args:
            game_id: 游戏唯一ID
        """
        self.game_id: GameId = game_id
        self.status: GameStatus = GameStatus.WAITING
        self.players: List[PlayerInfo] = []
        self.config: GameConfig = GameConfig()
        
        # 游戏进度
        self.current_round: int = 1
        self.round_results: Dict[int, Optional[PlayerId]] = {}  # 轮次 -> 获胜者
        
        # 当前轮次状态
        self.round_state: Optional[RoundState] = None
        
        # 游戏结果
        self.game_winner_id: Optional[PlayerId] = None
        self.is_draw: bool = False

    def setup(self, config: GameConfig) -> None:
        """
        设置游戏配置
        
        Args:
            config: 游戏配置
        """
        self.config = config

    def add_player(self, player_id: PlayerId, user_id: str, nickname: str) -> bool:
        """
        添加玩家到游戏
        
        Args:
            player_id: 玩家ID
            user_id: 用户ID
            nickname: 玩家昵称
            
        Returns:
            bool: 是否成功添加
        """
        # 检查是否已满（固定2人）
        if len(self.players) >= 2:
            return False
        
        # 检查是否已存在
        if any(p.player_id == player_id for p in self.players):
            return False
        
        # 添加玩家
        player = PlayerInfo(
            player_id=player_id,
            user_id=user_id,
            nickname=nickname,
            wins=0
        )
        self.players.append(player)
        
        return True

    def remove_player(self, player_id: PlayerId) -> bool:
        """
        从游戏中移除玩家
        
        Args:
            player_id: 玩家ID
            
        Returns:
            bool: 是否成功移除
        """
        original_len = len(self.players)
        self.players = [p for p in self.players if p.player_id != player_id]
        return len(self.players) < original_len

    def get_player(self, player_id: PlayerId) -> Optional[PlayerInfo]:
        """
        获取指定玩家
        
        Args:
            player_id: 玩家ID
            
        Returns:
            Optional[PlayerInfo]: 玩家信息
        """
        for player in self.players:
            if player.player_id == player_id:
                return player
        return None

    def get_player_by_idx(self, idx: int) -> Optional[PlayerInfo]:
        """
        通过索引获取玩家
        
        Args:
            idx: 玩家索引
            
        Returns:
            Optional[PlayerInfo]: 玩家信息
        """
        if 0 <= idx < len(self.players):
            return self.players[idx]
        return None

    def get_current_player(self) -> Optional[PlayerInfo]:
        """
        获取当前回合玩家
        
        Returns:
            Optional[PlayerInfo]: 当前玩家
        """
        if not self.round_state:
            return None
        return self.get_player_by_idx(self.round_state.current_player_idx)

    def start_new_round(self) -> bool:
        """
        开始新一轮游戏
        
        Returns:
            bool: 是否成功开始
        """
        if self.current_round > self.config.total_rounds:
            return False
        
        # 计算本轮的随机数范围（应用范围衰减）
        round_idx = self.current_round - 1  # 0-based
        if self.config.range_decrease_enabled and round_idx > 0:
            decrease = round_idx * self.config.range_decrease_value
            max_val = max(
                self.config.random_min + 1,  # 确保范围有效
                self.config.random_max - decrease
            )
        else:
            max_val = self.config.random_max
        
        min_val = self.config.random_min
        
        # 创建新的轮次状态
        self.round_state = RoundState(
            round_number=self.current_round,
            target_number=random.randint(min_val, max_val),
            current_range={"min": min_val, "max": max_val},
            original_range={"min": min_val, "max": max_val},
            guesses_remaining=self.config.max_guesses,
            current_player_idx=0,  # 第一轮由第一个玩家开始
        )
        
        return True

    def make_guess(self, player_id: PlayerId, number: int) -> Tuple[GuessResult, str]:
        """
        处理玩家猜测
        
        Args:
            player_id: 玩家ID
            number: 猜测的数字
            
        Returns:
            Tuple[GuessResult, str]: (猜测结果, 消息)
        """
        if not self.round_state:
            raise ValueError("Round not started")
        
        if self.round_state.status != RoundStatus.ONGOING:
            raise ValueError("Round already finished")
        
        player = self.get_player(player_id)
        if not player:
            raise ValueError(f"Player {player_id} not found")
        
        # 检查猜测次数
        if self.round_state.guesses_remaining <= 0:
            self.round_state.status = RoundStatus.DRAW
            return GuessResult.TOO_SMALL, "猜测次数已用完，本轮平局"
        
        # 记录猜测
        target = self.round_state.target_number
        
        if number < target:
            result = GuessResult.TOO_SMALL
            result_str = "lower"
            # 更新范围
            self.round_state.current_range["min"] = max(
                self.round_state.current_range["min"],
                number + 1
            )
        elif number > target:
            result = GuessResult.TOO_LARGE
            result_str = "higher"
            # 更新范围
            self.round_state.current_range["max"] = min(
                self.round_state.current_range["max"],
                number - 1
            )
        else:
            result = GuessResult.CORRECT
            result_str = "correct"
            # 本轮结束
            self.round_state.status = RoundStatus.FINISHED
            self.round_state.winner_id = player_id
            player.wins += 1
            self.round_results[self.current_round] = player_id
        
        # 记录历史
        self.round_state.guess_history.append(GuessRecord(
            player_id=player_id,
            player_nickname=player.nickname,
            number=number,
            result=result_str,
            timestamp=time.time()
        ))
        
        # 更新计数
        self.round_state.guesses_used += 1
        self.round_state.guesses_remaining -= 1
        
        # 检查是否平局（次数用完且未猜中）
        if (result != GuessResult.CORRECT and 
            self.round_state.guesses_remaining <= 0):
            self.round_state.status = RoundStatus.DRAW
            self.round_results[self.current_round] = None  # 平局无获胜者
        else:
            # 切换玩家
            self.round_state.current_player_idx = (
                self.round_state.current_player_idx + 1
            ) % len(self.players)
        
        return result, result_str

    def end_round(self) -> bool:
        """
        结束当前轮次，进入下一轮或结束游戏
        
        Returns:
            bool: 是否还有下一轮
        """
        # 检查是否有玩家达到目标胜场数
        for player in self.players:
            if player.wins >= self.config.target_wins:
                self.game_winner_id = player.player_id
                self.status = GameStatus.FINISHED
                return False
        
        # 检查是否还有剩余轮次
        if self.current_round >= self.config.total_rounds:
            # 游戏结束，比较胜场数
            self._determine_game_winner()
            self.status = GameStatus.FINISHED
            return False
        
        # 进入下一轮
        self.current_round += 1
        return True

    def _determine_game_winner(self) -> None:
        """
        判定游戏最终获胜者（当所有轮次结束时）
        """
        if not self.players:
            self.is_draw = True
            return
        
        # 按胜场数排序
        sorted_players = sorted(
            self.players,
            key=lambda p: p.wins,
            reverse=True
        )
        
        # 检查是否平局
        if len(sorted_players) >= 2 and sorted_players[0].wins == sorted_players[1].wins:
            self.is_draw = True
            self.game_winner_id = None
        else:
            self.is_draw = False
            self.game_winner_id = sorted_players[0].player_id

    def to_dict(self) -> Dict[str, Any]:
        """
        将游戏状态转换为字典
        
        Returns:
            Dict[str, Any]: 游戏状态字典
        """
        current_player = self.get_current_player()
        
        return {
            "game_id": self.game_id,
            "status": self.status.value,
            "players": [p.to_dict() for p in self.players],
            "config": {
                "random_range": {
                    "min": self.config.random_min,
                    "max": self.config.random_max,
                },
                "winner_judge": {
                    "round": self.config.total_rounds,
                    "target": self.config.target_wins,
                },
                "max_guess": self.config.max_guesses,
                "guess_timeout": self.config.guess_timeout,
                "range_decrease": {
                    "enabled": self.config.range_decrease_enabled,
                    "value": self.config.range_decrease_value,
                },
            },
            "current_round": self.current_round,
            "total_rounds": self.config.total_rounds,
            "target_wins": self.config.target_wins,
            "round_state": self.round_state.to_dict(
                include_target=self.status == GameStatus.FINISHED
            ) if self.round_state else None,
            "game_result": {
                "winner_id": self.game_winner_id,
                "winner_nickname": self.get_player(
                    self.game_winner_id
                ).nickname if self.game_winner_id else None,
                "is_draw": self.is_draw,
                "final_scores": [
                    {"player_id": p.player_id, "nickname": p.nickname, "wins": p.wins}
                    for p in self.players
                ],
            } if self.status == GameStatus.FINISHED else None,
        }
