"""
API Key 数据模型

定义 API Key 实体的数据结构。
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional


@dataclass
class APIKey:
    """API Key 实体"""
    api_key_id: str       # API Key 唯一标识（UUID）
    user_id: str          # 关联的用户 ID
    key_hash: str         # API Key 哈希
    name: str             # 用户自定义名称
    player_id: Optional[str] = None  # 关联的 player_id（用于 WebSocket 连接）
    is_active: bool = True             # 是否激活
    created_at: datetime = None        # 创建时间
    last_used_at: Optional[datetime] = None  # 最后使用时间

    def __post_init__(self):
        """初始化默认值"""
        if self.created_at is None:
            self.created_at = datetime.now(timezone.utc)
