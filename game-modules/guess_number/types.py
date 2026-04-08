"""
猜数字 Pro Plus 类型定义模块

定义游戏相关的类型、枚举和常量。
"""

from enum import Enum
from typing import TypeAlias, Dict, Any
from dataclasses import dataclass, field
from typing import List, Optional


class GameStatus(Enum):
    """
    游戏状态枚举
    
    Attributes:
        WAITING: 等待玩家加入
        PLAYING: 游戏进行中
        FINISHED: 游戏已结束
    """
    WAITING = "waiting"
    PLAYING = "playing"
    FINISHED = "finished"


class RoundStatus(Enum):
    """
    轮次状态枚举
    
    Attributes:
        ONGOING: 进行中
        FINISHED: 已结束（有人获胜）
        DRAW: 平局（次数用完无人获胜）
    """
    ONGOING = "ongoing"
    FINISHED = "finished"
    DRAW = "draw"


class GuessResult(Enum):
    """
    猜测结果枚举
    
    Attributes:
        TOO_SMALL: 猜测数字太小
        TOO_LARGE: 猜测数字太大
        CORRECT: 猜测正确
    """
    TOO_SMALL = "lower"      # 使用 lower/higher 与前端保持一致
    TOO_LARGE = "higher"
    CORRECT = "correct"


class ErrorCode(Enum):
    """
    错误代码枚举
    """
    INVALID_GUESS = "invalid_guess"
    NOT_YOUR_TURN = "not_your_turn"
    GAME_NOT_STARTED = "game_not_started"
    GAME_ALREADY_FINISHED = "game_already_finished"
    INVALID_NUMBER_RANGE = "invalid_number_range"
    MAX_GUESSES_REACHED = "max_guesses_reached"


# 类型别名
PlayerId: TypeAlias = str
"""玩家ID类型"""

GameId: TypeAlias = str
"""游戏ID类型"""

UserId: TypeAlias = str
"""用户ID类型"""


@dataclass
class PlayerInfo:
    """
    玩家信息数据类
    
    Attributes:
        player_id: 玩家唯一ID（WebSocket连接ID）
        user_id: 用户ID
        nickname: 玩家昵称
        wins: 已获胜轮数
    """
    player_id: PlayerId
    user_id: str
    nickname: str
    wins: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.player_id,
            "user_id": self.user_id,
            "nickname": self.nickname,
            "wins": self.wins,
        }


@dataclass
class GuessRecord:
    """
    猜测记录数据类
    
    Attributes:
        player_id: 猜测玩家ID
        player_nickname: 猜测玩家昵称
        number: 猜测的数字
        result: 猜测结果
        timestamp: 猜测时间戳
    """
    player_id: PlayerId
    player_nickname: str
    number: int
    result: str  # "higher" | "lower" | "correct"
    timestamp: float
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "player_id": self.player_id,
            "player_nickname": self.player_nickname,
            "number": self.number,
            "result": self.result,
            "timestamp": self.timestamp,
        }


@dataclass
class GameConfig:
    """
    游戏配置数据类
    
    对应 game.json 中的 config 配置
    """
    # 随机范围
    random_min: int = 1
    random_max: int = 100
    
    # 胜利判定
    total_rounds: int = 3
    target_wins: int = 2
    
    # 猜测限制
    max_guesses: int = 20
    guess_timeout: int = 120
    
    # 范围衰减
    range_decrease_enabled: bool = True
    range_decrease_value: int = 10
    
    @classmethod
    def from_dict(cls, config: Dict[str, Any]) -> "GameConfig":
        """从配置字典创建"""
        random_range = config.get("random_range", {})
        winner_judge = config.get("winner_judge", {})
        range_decrease = config.get("range_decrease", {})
        
        return cls(
            random_min=random_range.get("min", 1),
            random_max=random_range.get("max", 100),
            total_rounds=winner_judge.get("round", 3),
            target_wins=winner_judge.get("target", 2),
            max_guesses=config.get("max_guess", 20),
            guess_timeout=config.get("guess_timeout", 120),
            range_decrease_enabled=range_decrease.get("enabled", True),
            range_decrease_value=range_decrease.get("value", 10),
        )
