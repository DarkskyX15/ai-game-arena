"""
API Key 缓存模块

提供 API Key 的缓存和验证功能，支持内存缓存和未来的 Redis 扩展。

设计原则:
1. 抽象基类定义统一接口
2. 内存实现用于开发和测试
3. 未来可无缝切换为 Redis 实现

使用示例:
    # 内存缓存（当前实现）
    cache = get_api_key_cache()
    
    # 验证 API Key
    result = await cache.validate(api_key)
    if result:
        print(f"Valid: user_id={result.user_id}")
    
    # 手动刷新缓存（通常不需要，会自动刷新）
    await cache.refresh()

未来切换到 Redis:
    # 只需修改工厂函数返回的实例
    cache = RedisAPIKeyCache(redis_client)
"""

import logging
import time
import hmac
import hashlib
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Dict, Protocol

from app.core.database import db
from app.core.config import settings
from app.repositories.api_key_repository import APIKeyRepository

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class APIKeyValidationResult:
    """API Key 验证结果"""
    api_key_id: str
    user_id: str


class APIKeyCache(ABC):
    """
    API Key 缓存抽象基类
    
    定义统一的缓存接口，支持内存和 Redis 等不同后端实现。
    
    子类需要实现:
    - _do_refresh(): 从数据库加载数据到缓存
    - _do_get(key_hash): 从缓存获取数据
    - _do_set(key_hash, entry): 设置缓存数据
    - _do_clear(): 清空缓存
    """
    
    def __init__(
        self,
        cache_ttl: int = 300,  # 5 分钟
        refresh_interval: int = 60  # 1 分钟
    ):
        self._cache_ttl = cache_ttl
        self._refresh_interval = refresh_interval
        self._last_refresh = 0.0
    
    @abstractmethod
    async def _do_refresh(self, entries: Dict[str, 'APIKeyCacheEntry']) -> None:
        """
        刷新缓存实现
        
        Args:
            entries: 从数据库加载的缓存条目字典 {key_hash: entry}
        """
        pass
    
    @abstractmethod
    async def _do_get(self, key_hash: str) -> Optional['APIKeyCacheEntry']:
        """
        获取缓存条目
        
        Args:
            key_hash: API Key 的哈希值
            
        Returns:
            缓存条目或 None
        """
        pass
    
    @abstractmethod
    async def _do_set(self, key_hash: str, entry: 'APIKeyCacheEntry') -> None:
        """
        设置缓存条目
        
        Args:
            key_hash: API Key 的哈希值
            entry: 缓存条目
        """
        pass
    
    @abstractmethod
    async def _do_clear(self) -> None:
        """清空缓存"""
        pass
    
    async def validate(self, api_key: str) -> Optional[APIKeyValidationResult]:
        """
        验证 API Key
        
        自动处理缓存刷新和过期检查。
        
        Args:
            api_key: API Key 字符串
            
        Returns:
            验证结果或 None（验证失败）
        """
        # 检查是否需要刷新缓存
        await self._check_and_refresh()
        
        # 计算哈希
        key_hash = self._hash_api_key(api_key)
        
        # 从缓存获取
        entry = await self._do_get(key_hash)
        
        if entry and not entry.is_expired(self._cache_ttl):
            # 验证成功，更新最后使用时间
            await self._update_last_used(entry.api_key_id)
            
            key_prefix = api_key[:8] if len(api_key) >= 8 else api_key
            logger.info(f"API Key validated from cache: {key_prefix}... -> user {entry.user_id[:8]}...")
            
            return APIKeyValidationResult(
                api_key_id=entry.api_key_id,
                user_id=entry.user_id
            )
        
        return None
    
    async def refresh(self) -> int:
        """
        手动刷新缓存
        
        Returns:
            加载的 key 数量
        """
        entries = await self._load_from_db()
        await self._do_refresh(entries)
        self._last_refresh = time.time()
        
        logger.info(f"API Key cache refreshed: {len(entries)} keys cached")
        return len(entries)
    
    async def invalidate(self, key_hash: str) -> None:
        """
        使特定 key 失效
        
        Args:
            key_hash: API Key 的哈希值
        """
        await self._do_clear()  # 简单实现：清空全部，子类可优化为单独删除
        logger.debug(f"Cache invalidated for key hash: {key_hash[:16]}...")
    
    async def clear(self) -> None:
        """清空缓存"""
        await self._do_clear()
        self._last_refresh = 0
        logger.info("API Key cache cleared")
    
    async def _check_and_refresh(self) -> None:
        """检查并刷新缓存（如果需要）"""
        now = time.time()
        if (now - self._last_refresh) >= self._refresh_interval:
            await self.refresh()
    
    async def _load_from_db(self) -> Dict[str, 'APIKeyCacheEntry']:
        """从数据库加载所有活跃的 API Keys"""
        query = """
            SELECT api_key_id, user_id, key_hash
            FROM api_keys WHERE is_active = 1
        """
        rows = await db.fetch_all(query)
        
        entries = {}
        for row in rows:
            api_key_id, user_id, key_hash = row
            entries[key_hash] = APIKeyCacheEntry(
                api_key_id=api_key_id,
                user_id=user_id,
                key_hash=key_hash
            )
        
        return entries
    
    async def _update_last_used(self, api_key_id: str) -> None:
        """更新 API Key 的最后使用时间"""
        try:
            repo = APIKeyRepository(db)
            await repo.update_last_used(api_key_id)
        except Exception as e:
            logger.warning(f"Failed to update last_used for {api_key_id}: {e}")
    
    @staticmethod
    def _hash_api_key(api_key: str) -> str:
        """
        使用 HMAC-SHA256 哈希 API Key
        
        与 auth.py 中的 hash_api_key 保持一致
        
        Args:
            api_key: 原始 API Key
            
        Returns:
            HMAC-SHA256 哈希值（hex 格式）
        """
        secret = settings.API_KEY_HMAC_SECRET or settings.JWT_SECRET_KEY
        return hmac.new(
            secret.encode(),
            api_key.encode(),
            hashlib.sha256
        ).hexdigest()


@dataclass
class APIKeyCacheEntry:
    """API Key 缓存条目"""
    api_key_id: str
    user_id: str
    key_hash: str
    cached_at: float = 0.0
    
    def __post_init__(self):
        if self.cached_at == 0.0:
            self.cached_at = time.time()
    
    def is_expired(self, ttl: int) -> bool:
        """检查是否过期"""
        return (time.time() - self.cached_at) >= ttl


class InMemoryAPIKeyCache(APIKeyCache):
    """
    内存中的 API Key 缓存实现
    
    使用 Python 字典存储，适用于单实例部署。
    多实例部署时应使用 Redis 实现。
    """
    
    def __init__(
        self,
        cache_ttl: int = 300,
        refresh_interval: int = 60
    ):
        super().__init__(cache_ttl, refresh_interval)
        self._cache: Dict[str, APIKeyCacheEntry] = {}
    
    async def _do_refresh(self, entries: Dict[str, APIKeyCacheEntry]) -> None:
        """刷新内存缓存"""
        self._cache.clear()
        self._cache.update(entries)
    
    async def _do_get(self, key_hash: str) -> Optional[APIKeyCacheEntry]:
        """从内存获取"""
        return self._cache.get(key_hash)
    
    async def _do_set(self, key_hash: str, entry: APIKeyCacheEntry) -> None:
        """设置内存缓存"""
        self._cache[key_hash] = entry
    
    async def _do_clear(self) -> None:
        """清空内存缓存"""
        self._cache.clear()
    
    def get_stats(self) -> Dict[str, int]:
        """获取缓存统计信息"""
        return {
            "size": len(self._cache),
            "ttl": self._cache_ttl,
            "refresh_interval": self._refresh_interval
        }


# 全局缓存实例（单例模式）
_cache_instance: Optional[APIKeyCache] = None


def get_api_key_cache() -> APIKeyCache:
    """
    获取全局 API Key 缓存实例
    
    工厂函数，返回配置好的缓存实例。
    当前返回内存实现，未来可配置为 Redis。
    
    Returns:
        APIKeyCache 实例
    """
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = InMemoryAPIKeyCache()
    return _cache_instance


def set_api_key_cache(cache: APIKeyCache) -> None:
    """
    设置全局缓存实例（用于测试或自定义实现）
    
    Args:
        cache: 自定义缓存实例
    """
    global _cache_instance
    _cache_instance = cache
    logger.info(f"API Key cache set to: {type(cache).__name__}")


# 便捷函数（向后兼容）
async def validate_api_key_with_cache(api_key: str) -> Optional[Dict[str, str]]:
    """
    验证 API Key（便捷函数）
    
    与旧的 _validate_api_key_with_cache 函数兼容。
    
    Args:
        api_key: API Key 字符串
        
    Returns:
        dict: 包含 api_key_id 和 user_id 的字典如果验证成功
        None: 验证失败
    """
    cache = get_api_key_cache()
    result = await cache.validate(api_key)
    
    if result:
        return {
            "api_key_id": result.api_key_id,
            "user_id": result.user_id
        }
    return None


async def refresh_api_key_cache() -> int:
    """
    刷新 API Key 缓存（便捷函数）
    
    Returns:
        加载的 key 数量
    """
    cache = get_api_key_cache()
    return await cache.refresh()
