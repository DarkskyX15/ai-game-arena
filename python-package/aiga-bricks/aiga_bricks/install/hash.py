"""哈希计算工具"""

import hashlib
from pathlib import Path
from typing import Dict, Any


def calculate_sha256(file_path: Path) -> str:
    """
    计算文件的 SHA256 哈希

    Args:
        file_path: 文件路径

    Returns:
        sha256:xxxxx 格式的哈希值
    """
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hasher.update(chunk)
    return f"sha256:{hasher.hexdigest()}"


def get_short_hash(full_hash: str, length: int = 16) -> str:
    """
    获取短哈希值

    Args:
        full_hash: 完整哈希值（sha256:xxxxx 格式）
        length: 短哈希长度

    Returns:
        短哈希值
    """
    hash_value = full_hash.split(":")[1]
    return hash_value[:length]


def generate_hash_name(file_path: Path, full_hash: str) -> str:
    """
    生成哈希文件名

    格式：前16位哈希 + 原扩展名

    Args:
        file_path: 原文件路径
        full_hash: 完整哈希值

    Returns:
        哈希文件名
    """
    short_hash = get_short_hash(full_hash, 16)
    return f"{short_hash}{file_path.suffix}"


def calculate_file_info(file_path: Path) -> Dict[str, Any]:
    """
    计算文件信息

    Args:
        file_path: 文件路径

    Returns:
        {
            'hash': 'sha256:xxxxx',
            'size': 1234,
            'hash_name': 'xxxxxxxxxxxxxxxx.py'
        }
    """
    file_hash = calculate_sha256(file_path)
    return {
        'hash': file_hash,
        'size': file_path.stat().st_size,
        'hash_name': generate_hash_name(file_path, file_hash)
    }
