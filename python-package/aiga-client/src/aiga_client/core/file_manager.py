"""
文件管理模块

负责从服务器下载文件和管理本地缓存
"""

import json
import hashlib
from pathlib import Path
from typing import Dict, Any, Optional
import aiohttp
import logging

from aiga_client.exceptions import FileDownloadError

logger = logging.getLogger(__name__)


class FileManager:
    """
    文件管理器
    
    职责：
    - 从服务器下载文件
    - 哈希验证
    
    注意：缓存元数据管理由 RendererLoader 负责（cache.json）
    """
    
    def __init__(self, http_url: str):
        self.http_url = http_url.rstrip('/')
        self._session: Optional[aiohttp.ClientSession] = None
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """获取或创建 HTTP 会话"""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
        return self._session
    
    async def close(self) -> None:
        """关闭 HTTP 会话"""
        if self._session and not self._session.closed:
            await self._session.close()
            self._session = None
    
    async def fetch_manifest(self, game_type: str) -> Dict[str, Any]:
        """
        获取文件清单

        GET /imports/{game_type}

        Args:
            game_type: 游戏类型

        Returns:
            Manifest 字典
            {
                "game_type": "buckshot",
                "version": "1.0.0",
                "files": [
                    {
                        "type": "renderer",
                        "hash_name": "a1b2c3d4.py",
                        "real_path": "renderer.py",
                        "hash": "sha256:xxxxxxxx"
                    }
                ]
            }
        """
        session = await self._get_session()
        url = f"{self.http_url}/imports/{game_type}"

        try:
            async with session.get(url) as response:
                if response.status == 404:
                    raise FileNotFoundError(f"Game type not found: {game_type}")
                response.raise_for_status()
                return await response.json()
        except aiohttp.ClientError as e:
            logger.exception(f"Failed to fetch manifest for {game_type}: {e}")
            raise FileDownloadError(f"Failed to fetch manifest: {e}")

    async def download_file(
        self,
        hash_name: str,
        target_path: Path
    ) -> None:
        """
        下载文件到指定路径

        GET /files/{hash_name}

        Args:
            hash_name: 文件哈希名
            target_path: 目标路径
        """
        session = await self._get_session()
        url = f"{self.http_url}/files/{hash_name}"
        
        try:
            async with session.get(url) as response:
                if response.status == 404:
                    raise FileNotFoundError(f"File not found: {hash_name}")
                response.raise_for_status()
                
                # 确保目录存在
                target_path.parent.mkdir(parents=True, exist_ok=True)
                
                # 写入文件
                content = await response.read()
                target_path.write_bytes(content)
                
                logger.debug(f"Downloaded file {hash_name} to {target_path}")
        except aiohttp.ClientError as e:
            logger.exception(f"Failed to download file {hash_name}: {e}")
            raise FileDownloadError(f"Failed to download file: {e}")
    
    def verify_hash(self, file_path: Path, expected_hash: str) -> bool:
        """
        验证文件哈希（SHA256）
        
        Args:
            file_path: 文件路径
            expected_hash: 期望的哈希值
            
        Returns:
            是否匹配
        """
        if not file_path.exists():
            return False
        
        actual_hash = self._calculate_hash(file_path)
        return actual_hash == expected_hash
    
    def _calculate_hash(self, file_path: Path) -> str:
        """计算文件 SHA256 哈希"""
        sha256 = hashlib.sha256()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(8192), b''):
                sha256.update(chunk)
        return sha256.hexdigest()
