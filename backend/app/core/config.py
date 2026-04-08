"""
配置模块

从环境变量读取配置，提供全局配置对象。
"""

import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """应用配置"""
    
    # 数据库
    DATABASE_PATH: str = "data/buckshot.db"
    
    # JWT
    JWT_SECRET_KEY: str
    
    # API Key HMAC（用于高性能验证，32字节随机密钥）
    API_KEY_HMAC_SECRET: str = ""
    
    # CORS
    CORS_ORIGINS: str = "*"
    
    # 调试
    DEBUG: bool = True
    
    # 静态文件路径（支持绝对路径或相对于 backend 目录的相对路径）
    # 注意：路径是相对于 backend 目录，backend 目录包含 app/ 子目录
    STATIC_FILES_DIR: str = "static/files"
    STATIC_MANIFEST_DIR: str = "static/manifest"
    
    # 游戏模块配置
    GAMES_REGISTRY_PATH: str = "games.json"  # 游戏注册表路径
    GAMES_BACKEND_DIR: str = "app/games"     # 游戏后端模块目录
    
    # API Key 配置
    API_KEY_MAX_PER_USER: int = 6  # 每个用户最多可创建的 API Key 数量
    
    class Config:
        env_file = ".env"
        case_sensitive = True
    
    def _resolve_path(self, path_str: str) -> Path:
        """
        解析路径，支持绝对路径和相对路径
        
        如果是相对路径，则相对于 backend 目录解析
        """
        path = Path(path_str)
        if path.is_absolute():
            return path
        # 相对于 backend 目录（即包含 app/ 的目录）
        backend_dir = Path(__file__).parent.parent
        return (backend_dir / path).resolve()
    
    @property
    def files_dir(self) -> Path:
        """静态文件目录"""
        return self._resolve_path(self.STATIC_FILES_DIR)
    
    @property
    def manifest_dir(self) -> Path:
        """清单文件目录"""
        return self._resolve_path(self.STATIC_MANIFEST_DIR)
    
    @property
    def games_registry_path(self) -> Path:
        """游戏注册表文件路径"""
        return self._resolve_path(self.GAMES_REGISTRY_PATH)
    
    @property
    def games_backend_dir(self) -> Path:
        """游戏后端模块目录"""
        return self._resolve_path(self.GAMES_BACKEND_DIR)


settings = Settings()
