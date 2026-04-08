"""
猜数字 Pro Plus 动作处理模块

处理玩家猜测动作，包括验证、执行和结果生成。
"""

from typing import Dict, Any, Optional, Tuple
from dataclasses import dataclass
import time

from .types import (
    PlayerId, GuessResult, ErrorCode, GameStatus, RoundStatus
)
from .state import GameState


@dataclass
class ActionResult:
    """
    动作结果数据类
    
    Attributes:
        success: 动作是否成功
        result: 猜测结果（成功时）
        error_code: 错误代码（失败时）
        error_message: 错误消息（失败时）
        data: 附加数据
    """
    success: bool
    result: Optional[GuessResult] = None
    error_code: Optional[ErrorCode] = None
    error_message: Optional[str] = None
    data: Dict[str, Any] = None

    def __post_init__(self):
        if self.data is None:
            self.data = {}


class GuessHandler:
    """
    猜测动作处理器
    
    负责处理玩家的猜测动作，包括：
    - 验证猜测的合法性
    - 执行猜测逻辑
    - 生成猜测结果
    """

    def __init__(self, state: GameState):
        """
        初始化处理器
        
        Args:
            state: 游戏状态对象
        """
        self.state = state

    def validate(self, player_id: PlayerId, number: int) -> ActionResult:
        """
        验证猜测动作是否合法
        
        Args:
            player_id: 玩家ID
            number: 猜测数字
            
        Returns:
            ActionResult: 验证结果
        """
        # 检查游戏状态
        if self.state.status == GameStatus.WAITING:
            return ActionResult(
                success=False,
                error_code=ErrorCode.GAME_NOT_STARTED,
                error_message="游戏尚未开始"
            )
        
        if self.state.status == GameStatus.FINISHED:
            return ActionResult(
                success=False,
                error_code=ErrorCode.GAME_ALREADY_FINISHED,
                error_message="游戏已结束"
            )
        
        # 检查轮次状态
        if not self.state.round_state:
            return ActionResult(
                success=False,
                error_code=ErrorCode.GAME_NOT_STARTED,
                error_message="当前轮次未开始"
            )
        
        if self.state.round_state.status != RoundStatus.ONGOING:
            return ActionResult(
                success=False,
                error_code=ErrorCode.GAME_ALREADY_FINISHED,
                error_message="当前轮次已结束"
            )
        
        # 检查是否是当前玩家的回合
        current_player = self.state.get_current_player()
        if not current_player or current_player.player_id != player_id:
            return ActionResult(
                success=False,
                error_code=ErrorCode.NOT_YOUR_TURN,
                error_message="不是你的回合"
            )
        
        # 检查数字范围
        current_range = self.state.round_state.current_range
        if not current_range["min"] <= number <= current_range["max"]:
            return ActionResult(
                success=False,
                error_code=ErrorCode.INVALID_NUMBER_RANGE,
                error_message=f"数字必须在 {current_range['min']} 到 {current_range['max']} 之间"
            )
        
        return ActionResult(success=True)

    def execute(self, player_id: PlayerId, number: int) -> ActionResult:
        """
        执行猜测动作
        
        Args:
            player_id: 玩家ID
            number: 猜测数字
            
        Returns:
            ActionResult: 执行结果
        """
        # 先验证
        validation = self.validate(player_id, number)
        if not validation.success:
            return validation
        
        # 执行猜测
        try:
            result, result_str = self.state.make_guess(player_id, number)
            
            # 获取当前状态信息
            round_state = self.state.round_state
            current_player = self.state.get_current_player()
            
            # 构建结果数据
            data = {
                "player_id": player_id,
                "player_nickname": self.state.get_player(player_id).nickname,
                "number": number,
                "result": result_str,
                "guesses_remaining": round_state.guesses_remaining,
                "guesses_used": round_state.guesses_used,
                "current_range": round_state.current_range.copy(),
                "next_player_id": current_player.player_id if current_player else None,
                "next_player_nickname": current_player.nickname if current_player else None,
            }
            
            # 如果本轮结束，添加轮次结果
            if round_state.status == RoundStatus.FINISHED:
                data["round_winner_id"] = round_state.winner_id
                data["round_winner_nickname"] = (
                    self.state.get_player(round_state.winner_id).nickname
                    if round_state.winner_id else None
                )
                data["target_number"] = round_state.target_number
            elif round_state.status == RoundStatus.DRAW:
                data["is_draw"] = True
                data["target_number"] = round_state.target_number
            
            return ActionResult(
                success=True,
                result=result,
                data=data
            )
            
        except Exception as e:
            return ActionResult(
                success=False,
                error_code=ErrorCode.INVALID_GUESS,
                error_message=f"猜测处理失败: {str(e)}"
            )

    def get_round_end_data(self) -> Dict[str, Any]:
        """
        获取轮次结束数据
        
        Returns:
            Dict[str, Any]: 轮次结束信息
        """
        round_state = self.state.round_state
        if not round_state:
            return {}
        
        return {
            "round_number": round_state.round_number,
            "winner_id": round_state.winner_id,
            "winner_nickname": (
                self.state.get_player(round_state.winner_id).nickname
                if round_state.winner_id else None
            ),
            "is_draw": round_state.status == RoundStatus.DRAW,
            "target_number": round_state.target_number,
            "player_scores": [
                {"player_id": p.player_id, "nickname": p.nickname, "wins": p.wins}
                for p in self.state.players
            ],
        }

    def get_game_end_data(self) -> Dict[str, Any]:
        """
        获取游戏结束数据
        
        Returns:
            Dict[str, Any]: 游戏结束信息
        """
        return {
            "winner_id": self.state.game_winner_id,
            "winner_nickname": (
                self.state.get_player(self.state.game_winner_id).nickname
                if self.state.game_winner_id else None
            ),
            "is_draw": self.state.is_draw,
            "final_scores": [
                {"player_id": p.player_id, "nickname": p.nickname, "wins": p.wins}
                for p in self.state.players
            ],
            "total_rounds": self.state.current_round,
        }
