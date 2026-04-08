"""
猜数字 Pro Plus 游戏模块

双人回合制猜数字游戏，支持多轮对战、范围衰减等机制。
"""

from .game import NumberGuessGame
from .types import (
    GameStatus,
    RoundStatus,
    GuessResult,
    ErrorCode,
    PlayerInfo,
    GuessRecord,
    GameConfig,
)
from .state import GameState, RoundState
from .actions import GuessHandler, ActionResult

__all__ = [
    # 游戏类
    "NumberGuessGame",
    # 类型和枚举
    "GameStatus",
    "RoundStatus",
    "GuessResult",
    "ErrorCode",
    "PlayerInfo",
    "GuessRecord",
    "GameConfig",
    # 状态类
    "GameState",
    "RoundState",
    # 动作类
    "GuessHandler",
    "ActionResult",
]

__version__ = "0.1.0"
__game_type__ = "guess-number-pro"

# 游戏工厂函数
def game_factory(game_id: str) -> NumberGuessGame:
    """
    创建游戏实例的工厂函数
    
    Args:
        game_id: 游戏唯一ID
        
    Returns:
        NumberGuessGame: 游戏实例
    """
    return NumberGuessGame(game_id)
