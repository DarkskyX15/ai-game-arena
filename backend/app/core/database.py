"""
数据库连接模块

提供 SQLite 异步数据库连接，使用 aiosqlite。
遵循 Repository 模式，便于后续迁移到其他数据库。
"""

import aiosqlite
from typing import Any, Optional, List, Tuple
from contextlib import asynccontextmanager
import os

from app.core.config import settings


class Database:
    """数据库连接包装器"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
    
    @asynccontextmanager
    async def connection(self):
        """
        获取数据库连接
        
        Yields:
            aiosqlite.Connection: 数据库连接
        """
        async with aiosqlite.connect(self.db_path) as conn:
            conn.row_factory = aiosqlite.Row
            yield conn
    
    async def execute(self, query: str, params: Tuple[Any, ...] = ()) -> None:
        """
        执行 SQL 语句（INSERT/UPDATE/DELETE）
        
        Args:
            query: SQL 语句
            params: 参数
        """
        async with self.connection() as conn:
            await conn.execute(query, params)
            await conn.commit()
    
    async def fetch_one(self, query: str, params: Tuple[Any, ...] = ()) -> Optional[Tuple]:
        """
        获取单行结果
        
        Args:
            query: SQL 语句
            params: 参数
            
        Returns:
            Optional[Tuple]: 结果行，如果没有返回 None
        """
        async with self.connection() as conn:
            async with conn.execute(query, params) as cursor:
                return await cursor.fetchone()
    
    async def fetch_all(self, query: str, params: Tuple[Any, ...] = ()) -> List[Tuple]:
        """
        获取所有结果
        
        Args:
            query: SQL 语句
            params: 参数
            
        Returns:
            List[Tuple]: 结果行列表
        """
        async with self.connection() as conn:
            async with conn.execute(query, params) as cursor:
                return await cursor.fetchall()


# 全局数据库实例
db = Database(settings.DATABASE_PATH)


async def init_database() -> None:
    """
    初始化数据库，创建表结构
    
    需要创建：
    - users 表
    - api_keys 表
    """
    # 确保数据库目录存在
    os.makedirs(os.path.dirname(settings.DATABASE_PATH), exist_ok=True)
    
    async with db.connection() as conn:
        # 创建 users 表
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                hashed_password TEXT NOT NULL,
                role TEXT DEFAULT 'user' CHECK (role IN ('user', 'trusted', 'admin')),
                is_active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP NOT NULL,
                updated_at TIMESTAMP NOT NULL
            )
        """)
        
        # 创建 api_keys 表
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS api_keys (
                api_key_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                key_hash TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                is_active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP NOT NULL,
                last_used_at TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
            )
        """)
        
        # 创建 api_keys 索引
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_api_keys_user_id ON api_keys(user_id)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_api_keys_key_hash ON api_keys(key_hash)
        """)
        
        await conn.commit()
