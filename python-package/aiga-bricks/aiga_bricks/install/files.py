"""文件操作工具"""

import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any, List, Optional

from .hash import calculate_file_info


@dataclass
class FileEntry:
    """文件条目"""
    source_path: Path      # 源文件路径
    real_path: str         # 实际路径（用于 manifest）
    file_type: str         # 文件类型
    prefix: str = ""       # 路径前缀


@dataclass
class HashedFile:
    """已计算哈希的文件"""
    type: str          # 文件类型（与 FileInfo.type 对应）
    hash_name: str     # 哈希文件名
    real_path: str     # 原始文件路径
    hash: str          # 文件哈希值（与 FileInfo.hash 对应）
    size: int          # 文件大小（字节）


def process_file_entry(
    game_path: Path,
    file_entry: Dict[str, str]
) -> Optional[FileEntry]:
    """
    处理文件条目

    Args:
        game_path: 游戏包路径
        file_entry: {"path": str, "type": str, "prefix": str}

    Returns:
        FileEntry 或 None（如果文件不存在）
    """
    file_path = file_entry.get("path")
    file_type = file_entry.get("type", "unknown")
    prefix = file_entry.get("prefix", "")

    if not file_path:
        return None

    source_path = game_path / file_path
    if not source_path.exists():
        return None

    # 计算 real_path
    if prefix and file_path.startswith(prefix):
        real_path = file_path[len(prefix):]
    else:
        real_path = file_path

    return FileEntry(
        source_path=source_path,
        real_path=real_path,
        file_type=file_type,
        prefix=prefix
    )


def process_client_files(
    game_path: Path,
    client_files: List[Dict[str, str]]
) -> List[FileEntry]:
    """
    处理客户端文件列表

    Args:
        game_path: 游戏包路径
        client_files: 客户端文件配置列表

    Returns:
        FileEntry 列表
    """
    entries = []
    for file_entry in client_files:
        entry = process_file_entry(game_path, file_entry)
        if entry:
            entries.append(entry)
    return entries


def hash_client_files(
    entries: List[FileEntry],
    static_files_dir: Optional[Path] = None
) -> List[HashedFile]:
    """
    处理客户端文件，计算哈希并复制到静态目录

    Args:
        entries: FileEntry 列表
        static_files_dir: 静态文件目标目录，为 None 时不复制文件

    Returns:
        HashedFile 列表
    """
    if static_files_dir is not None:
        static_files_dir.mkdir(parents=True, exist_ok=True)

    hashed_files = []

    for entry in entries:
        # 计算文件信息
        file_info = calculate_file_info(entry.source_path)

        # 复制文件到静态目录（使用哈希名）
        if static_files_dir is not None:
            dst = static_files_dir / file_info['hash_name']
            if not dst.exists():
                shutil.copy2(entry.source_path, dst)

        hashed_files.append(HashedFile(
            type=entry.file_type,
            hash_name=file_info['hash_name'],
            real_path=entry.real_path,
            hash=file_info['hash'],
            size=file_info['size']
        ))

    return hashed_files


def copy_backend_files(
    game_path: Path,
    backend_files: List[str],
    target_dir: Path
) -> List[Path]:
    """
    复制后端文件

    Args:
        game_path: 游戏包路径
        backend_files: 后端文件列表
        target_dir: 目标目录

    Returns:
        复制的文件路径列表
    """
    target_dir.mkdir(parents=True, exist_ok=True)
    copied = []

    for file_path in backend_files:
        src = game_path / file_path
        if not src.exists():
            continue

        dst = target_dir / file_path
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied.append(dst)

    return copied


def remove_client_files(
    files: List[HashedFile],
    static_files_dir: Path
) -> int:
    """
    移除客户端文件

    Args:
        files: HashedFile 列表
        static_files_dir: 静态文件目录

    Returns:
        成功删除的文件数量
    """
    removed = 0
    for f in files:
        file_path = static_files_dir / f.hash_name
        if file_path.exists():
            file_path.unlink()
            removed += 1
    return removed


def remove_backend_files(target_dir: Path) -> bool:
    """
    移除后端文件目录

    Args:
        target_dir: 后端文件目录路径

    Returns:
        是否成功删除
    """
    if target_dir.exists():
        shutil.rmtree(target_dir)
        return True
    return False
