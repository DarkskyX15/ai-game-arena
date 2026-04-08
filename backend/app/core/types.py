"""
核心类型定义模块

存放被多个核心模块共享的类型定义，避免循环导入。
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


@dataclass
class GamePlayer:
    """
    游戏中的玩家信息

    Attributes:
        player_id: 玩家唯一标识（p_xxx, v_xxx, a_xxx）
        user_id: 关联的用户 ID
        nickname: 玩家昵称
        is_connected: 是否已连接 WebSocket
        api_key_id: Agent 使用的 API Key ID（用于区分同一用户的不同 Agent）
        joined_at: 加入时间

    Note:
        房主身份通过 GameSession.host_user_id 判断，不在此字段中存储
    """
    player_id: str
    user_id: str
    nickname: str
    is_connected: bool
    api_key_id: Optional[str] = None
    joined_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
