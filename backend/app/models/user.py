"""
用户数据模型

定义用户实体的数据结构。
"""

from enum import Enum
from typing import Optional
from datetime import datetime
from dataclasses import dataclass


class UserRole(str, Enum):
    """用户角色枚举"""
    USER = "user"
    TRUSTED = "trusted"
    ADMIN = "admin"


@dataclass
class User:
    """用户实体"""
    user_id: str              # 用户唯一标识（UUID）
    username: str             # 用户名，唯一
    email: str                # 邮箱，唯一
    hashed_password: str     # 密码哈希
    role: UserRole            # 角色：user/trusted/admin
    is_active: bool           # 是否激活
    created_at: datetime      # 创建时间
    updated_at: datetime      # 更新时间
