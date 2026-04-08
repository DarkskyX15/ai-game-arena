"""
用户 Repository

封装用户相关的数据库操作。
"""

import uuid
from typing import Optional, List
from datetime import datetime, timezone

from app.core.database import Database
from app.models.user import User, UserRole


class UserRepository:
    """用户数据访问对象"""
    
    def __init__(self, db: Database):
        self.db = db
    
    async def get_by_user_id(self, user_id: str) -> Optional[User]:
        """
        根据 user_id 获取用户
        
        Args:
            user_id: 用户 ID
            
        Returns:
            Optional[User]: 用户对象，如果不存在返回 None
        """
        query = """
            SELECT user_id, username, email, hashed_password, role, is_active, created_at, updated_at
            FROM users WHERE user_id = ?
        """
        result = await self.db.fetch_one(query, (user_id,))
        if result is None:
            return None
        
        return User(
            user_id=result[0],
            username=result[1],
            email=result[2],
            hashed_password=result[3],
            role=result[4],
            is_active=bool(result[5]),
            created_at=datetime.fromisoformat(result[6]),
            updated_at=datetime.fromisoformat(result[7])
        )
    
    async def get_by_username(self, username: str) -> Optional[User]:
        """
        根据用户名获取用户
        
        Args:
            username: 用户名
            
        Returns:
            Optional[User]: 用户对象，如果不存在返回 None
        """
        query = """
            SELECT user_id, username, email, hashed_password, role, is_active, created_at, updated_at
            FROM users WHERE username = ?
        """
        result = await self.db.fetch_one(query, (username,))
        if result is None:
            return None
        
        return User(
            user_id=result[0],
            username=result[1],
            email=result[2],
            hashed_password=result[3],
            role=result[4],
            is_active=bool(result[5]),
            created_at=datetime.fromisoformat(result[6]),
            updated_at=datetime.fromisoformat(result[7])
        )
    
    async def get_by_email(self, email: str) -> Optional[User]:
        """
        根据邮箱获取用户
        
        Args:
            email: 邮箱
            
        Returns:
            Optional[User]: 用户对象，如果不存在返回 None
        """
        query = """
            SELECT user_id, username, email, hashed_password, role, is_active, created_at, updated_at
            FROM users WHERE email = ?
        """
        result = await self.db.fetch_one(query, (email,))
        if result is None:
            return None
        
        return User(
            user_id=result[0],
            username=result[1],
            email=result[2],
            hashed_password=result[3],
            role=result[4],
            is_active=bool(result[5]),
            created_at=datetime.fromisoformat(result[6]),
            updated_at=datetime.fromisoformat(result[7])
        )
    
    async def create(
        self,
        username: str,
        email: str,
        hashed_password: str,
        role: UserRole = UserRole.USER
    ) -> User:
        """
        创建新用户
        
        Args:
            username: 用户名
            email: 邮箱
            hashed_password: 密码哈希
            role: 角色，默认 user
            
        Returns:
            User: 创建的用户对象
        """
        user_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        query = """
            INSERT INTO users (user_id, username, email, hashed_password, role, is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 1, ?, ?)
        """
        await self.db.execute(query, (user_id, username, email, hashed_password, role, now, now))
        
        return User(
            user_id=user_id,
            username=username,
            email=email,
            hashed_password=hashed_password,
            role=role,
            is_active=True,
            created_at=datetime.fromisoformat(now),
            updated_at=datetime.fromisoformat(now)
        )
    
    async def update_role(self, user_id: str, role: UserRole) -> None:
        """
        更新用户角色
        
        Args:
            user_id: 用户 ID
            role: 新角色
        """
        now = datetime.now(timezone.utc).isoformat()
        query = "UPDATE users SET role = ?, updated_at = ? WHERE user_id = ?"
        await self.db.execute(query, (role, now, user_id))
    
    async def delete(self, user_id: str) -> None:
        """
        删除用户
        
        Args:
            user_id: 用户 ID
        """
        query = "DELETE FROM users WHERE user_id = ?"
        await self.db.execute(query, (user_id,))
    
    async def list_users(self, skip: int = 0, limit: int = 20) -> List[User]:
        """
        列出所有用户
        
        Args:
            skip: 跳过数量
            limit: 返回数量
            
        Returns:
            List[User]: 用户列表
        """
        query = """
            SELECT user_id, username, email, hashed_password, role, is_active, created_at, updated_at
            FROM users ORDER BY created_at DESC LIMIT ? OFFSET ?
        """
        results = await self.db.fetch_all(query, (limit, skip))
        
        return [
            User(
                user_id=row[0],
                username=row[1],
                email=row[2],
                hashed_password=row[3],
                role=row[4],
                is_active=bool(row[5]),
                created_at=datetime.fromisoformat(row[6]),
                updated_at=datetime.fromisoformat(row[7])
            )
            for row in results
        ]
    
    async def count_users(self) -> int:
        """
        获取用户总数
        
        Returns:
            int: 用户总数
        """
        query = "SELECT COUNT(*) FROM users"
        result = await self.db.fetch_one(query)
        return result[0] if result else 0
