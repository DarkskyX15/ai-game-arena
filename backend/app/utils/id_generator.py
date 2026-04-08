"""
ID 生成工具

提供各种 ID 生成函数，统一生成规则。
"""

import string
import secrets

from app.core.constants import GameConstants


def generate_player_id(prefix: str, length: int = GameConstants.PLAYER_ID_RANDOM_LENGTH) -> str:
    """
    生成 player_id
    
    Args:
        prefix: 前缀 (p_/v_/a_)
        length: 随机部分长度
        
    Returns:
        str: 生成的 ID，如 "p_a3f7b2d1"
    """
    random_part = ''.join(
        secrets.choice(string.ascii_lowercase + string.digits)
        for _ in range(length)
    )
    return f"{prefix}{random_part}"


def generate_game_id() -> str:
    """
    生成 game_id
    
    Returns:
        str: 生成的 ID，如 "g_a1b2c3d4e5f6"
    """
    random_part = ''.join(
        secrets.choice(string.ascii_lowercase + string.digits)
        for _ in range(GameConstants.GAME_ID_RANDOM_LENGTH)
    )
    return f"{GameConstants.GAME_ID_PREFIX}{random_part}"
