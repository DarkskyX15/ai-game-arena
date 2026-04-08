"""
API Key Repository

封装 API Key 相关的数据库操作。
"""

import uuid
from typing import Optional, List
from datetime import datetime, timezone

from app.models.api_key import APIKey
from app.core.database import Database


class APIKeyRepository:
    """API Key 数据访问对象"""
    
    def __init__(self, db: Database):
        self.db = db
    
    async def get_by_api_key_id(self, api_key_id: str) -> Optional[APIKey]:
        """
        根据 api_key_id 获取 API Key
        
        Args:
            api_key_id: API Key ID
            
        Returns:
            Optional[APIKey]: API Key 对象，如果不存在返回 None
        """
        query = """
            SELECT api_key_id, user_id, key_hash, name, is_active, created_at, last_used_at
            FROM api_keys WHERE api_key_id = ?
        """
        result = await self.db.fetch_one(query, (api_key_id,))
        if result is None:
            return None
        
        last_used_at = result[6]
        if last_used_at is not None:
            last_used_at = datetime.fromisoformat(last_used_at)
        
        return APIKey(
            api_key_id=result[0],
            user_id=result[1],
            key_hash=result[2],
            name=result[3],
            is_active=bool(result[4]),
            created_at=datetime.fromisoformat(result[5]),
            last_used_at=last_used_at
        )
    
    async def count_by_user_id(self, user_id: str) -> int:
        """
        统计用户的 API Key 数量
        
        Args:
            user_id: 用户 ID
            
        Returns:
            int: API Key 数量
        """
        query = "SELECT COUNT(*) FROM api_keys WHERE user_id = ?"
        result = await self.db.fetch_one(query, (user_id,))
        return result[0] if result else 0
    
    async def list_by_user_id(self, user_id: str) -> List[APIKey]:
        """
        获取用户的所有 API Key
        
        Args:
            user_id: 用户 ID
            
        Returns:
            List[APIKey]: API Key 列表
        """
        query = """
            SELECT api_key_id, user_id, key_hash, name, is_active, created_at, last_used_at
            FROM api_keys WHERE user_id = ? ORDER BY created_at DESC
        """
        results = await self.db.fetch_all(query, (user_id,))
        
        keys = []
        for row in results:
            last_used_at = row[6]
            if last_used_at is not None:
                last_used_at = datetime.fromisoformat(last_used_at)
            
            keys.append(APIKey(
                api_key_id=row[0],
                user_id=row[1],
                key_hash=row[2],
                name=row[3],
                is_active=bool(row[4]),
                created_at=datetime.fromisoformat(row[5]),
                last_used_at=last_used_at
            ))
        
        return keys
    
    async def create(
        self,
        user_id: str,
        key_hash: str,
        name: str
    ) -> APIKey:
        """
        创建新 API Key
        
        Args:
            user_id: 用户 ID
            key_hash: API Key 哈希
            name: API Key 名称
            
        Returns:
            APIKey: 创建的 API Key 对象
        """
        api_key_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        query = """
            INSERT INTO api_keys (api_key_id, user_id, key_hash, name, is_active, created_at)
            VALUES (?, ?, ?, ?, 1, ?)
        """
        await self.db.execute(query, (api_key_id, user_id, key_hash, name, now))
        
        return APIKey(
            api_key_id=api_key_id,
            user_id=user_id,
            key_hash=key_hash,
            name=name,
            is_active=True,
            created_at=datetime.fromisoformat(now),
            last_used_at=None
        )
    
    async def delete(self, api_key_id: str) -> None:
        """
        删除 API Key
        
        Args:
            api_key_id: API Key ID
        """
        query = "DELETE FROM api_keys WHERE api_key_id = ?"
        await self.db.execute(query, (api_key_id,))
    
    async def update_last_used(self, api_key_id: str) -> None:
        """
        更新最后使用时间
        
        Args:
            api_key_id: API Key ID
        """
        now = datetime.now(timezone.utc).isoformat()
        query = "UPDATE api_keys SET last_used_at = ? WHERE api_key_id = ?"
        await self.db.execute(query, (now, api_key_id))
    
    async def get_by_key_hash(self, key_hash: str) -> Optional[APIKey]:
        """
        根据 key_hash 获取 API Key
        
        Args:
            key_hash: API Key 哈希值
            
        Returns:
            Optional[APIKey]: API Key 对象，如果不存在返回 None
        """
        query = """
            SELECT api_key_id, user_id, key_hash, name, is_active, created_at, last_used_at
            FROM api_keys WHERE key_hash = ?
        """
        result = await self.db.fetch_one(query, (key_hash,))
        if result is None:
            return None
        
        last_used_at = result[6]
        if last_used_at is not None:
            last_used_at = datetime.fromisoformat(last_used_at)
        
        return APIKey(
            api_key_id=result[0],
            user_id=result[1],
            key_hash=result[2],
            name=result[3],
            is_active=bool(result[4]),
            created_at=datetime.fromisoformat(result[5]),
            last_used_at=last_used_at
        )
