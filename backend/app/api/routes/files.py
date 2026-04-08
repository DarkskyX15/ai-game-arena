"""
Files API

提供文件下载功能，使用哈希命名实现内容寻址。
"""

import json
import hashlib
from pathlib import Path

from fastapi import APIRouter, HTTPException, Response

from app.core.config import settings

router = APIRouter(prefix="/files", tags=["files"])


# 静态文件目录（从配置读取，支持绝对路径和相对路径）
FILES_DIR = settings.files_dir
MANIFEST_DIR = settings.manifest_dir


# MIME 类型映射
CONTENT_TYPES = {
    ".py": "text/x-python",
    ".js": "application/javascript",
    ".css": "text/css",
    ".html": "text/html",
    ".json": "application/json",
}


def get_content_type(file_path: Path) -> str:
    """根据扩展名获取 MIME 类型"""
    return CONTENT_TYPES.get(file_path.suffix, "application/octet-stream")


def lookup_real_name(hash_name: str) -> str:
    """
    根据哈希名查找原始文件名

    遍历所有 manifest 进行查找。
    """
    for manifest_file in MANIFEST_DIR.glob("*.json"):
        with open(manifest_file, "r", encoding="utf-8") as f:
            manifest = json.load(f)

        for file_info in manifest.get("files", []):
            if file_info["hash_name"] == hash_name:
                return file_info["real_path"]

    return None


@router.get("/{hash_name}")
async def download_file(hash_name: str):
    """
    下载文件

    文件以哈希命名存储，支持长期缓存。
    响应头包含原始文件名用于客户端重命名。
    """
    file_path = FILES_DIR / hash_name

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    # 从 manifest 中查找原始文件名
    real_name = lookup_real_name(hash_name)

    # 获取 Content-Type
    content_type = get_content_type(file_path)

    # 读取文件内容
    with open(file_path, "rb") as f:
        content = f.read()

    # 计算 ETag（前16位哈希）
    etag = hashlib.sha256(content).hexdigest()[:16]

    return Response(
        content=content,
        media_type=content_type,
        headers={
            "ETag": f'"{etag}"',
            "Cache-Control": "public, max-age=31536000, immutable",
            "X-Real-Filename": real_name or hash_name
        }
    )
