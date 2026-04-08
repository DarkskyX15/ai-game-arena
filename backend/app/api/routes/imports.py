"""
Imports API

提供游戏文件清单获取功能。
"""

import json
import time
from pathlib import Path
from typing import Dict, Optional

from fastapi import APIRouter, HTTPException

from app.core.config import settings
from app.api.routes.schemas import ImportManifest, VersionResponse, FileInfo

router = APIRouter(prefix="/imports", tags=["imports"])


# Manifest 缓存结构
class ManifestCache:
    """Manifest 缓存条目"""
    def __init__(self, data: Dict, mtime: float):
        self.data = data
        self.mtime = mtime
        self.cached_at = time.time()


# 内存缓存：game_type -> ManifestCache
_manifest_cache: Dict[str, ManifestCache] = {}

# 缓存有效期（秒）
CACHE_TTL = 60


def _get_manifest_path(game_type: str) -> Path:
    """获取 manifest 文件路径"""
    return settings.manifest_dir / f"{game_type}.json"


def _load_manifest_from_file(manifest_path: Path) -> Dict:
    """从文件加载 manifest"""
    with open(manifest_path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_manifest(game_type: str) -> Dict:
    """
    加载游戏 manifest（带缓存）

    缓存策略：
    1. 检查内存缓存是否在有效期内
    2. 检查文件修改时间是否变化
    3. 如果缓存失效或文件已修改，重新加载
    """
    manifest_path = _get_manifest_path(game_type)

    if not manifest_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Game type not found: {game_type}"
        )

    # 获取文件修改时间
    current_mtime = manifest_path.stat().st_mtime

    # 检查缓存
    cached = _manifest_cache.get(game_type)
    now = time.time()

    if cached:
        # 检查缓存是否在有效期内且文件未修改
        cache_valid = (now - cached.cached_at) < CACHE_TTL
        file_unchanged = cached.mtime == current_mtime

        if cache_valid and file_unchanged:
            return cached.data

    # 缓存失效或文件已修改，重新加载
    data = _load_manifest_from_file(manifest_path)
    _manifest_cache[game_type] = ManifestCache(data, current_mtime)

    return data


def get_cached_manifest(game_type: str) -> Optional[Dict]:
    """
    获取缓存的 manifest（如果存在且有效）

    用于内部快速访问，不触发文件加载
    """
    cached = _manifest_cache.get(game_type)
    if not cached:
        return None

    now = time.time()
    if (now - cached.cached_at) >= CACHE_TTL:
        return None

    return cached.data


def invalidate_cache(game_type: str) -> bool:
    """
    使指定 game_type 的缓存失效

    返回是否成功删除缓存
    """
    if game_type in _manifest_cache:
        del _manifest_cache[game_type]
        return True
    return False


def clear_all_cache():
    """清空所有缓存"""
    _manifest_cache.clear()


@router.get("/{game_type}", response_model=ImportManifest)
async def get_import_manifest(game_type: str):
    """
    获取游戏文件清单

    客户端应先调用此接口获取文件列表，
    然后根据需要下载文件。
    """
    manifest = load_manifest(game_type)

    # 转换为响应模型
    return ImportManifest(
        game_type=manifest["game_type"],
        version=manifest["version"],
        files=[FileInfo(**f) for f in manifest["files"]]
    )


@router.get("/{game_type}/version", response_model=VersionResponse)
async def get_game_version(game_type: str):
    """
    获取游戏版本号

    用于客户端快速检查是否需要更新。
    """
    manifest = load_manifest(game_type)
    return VersionResponse(
        game_type=game_type,
        version=manifest["version"]
    )
