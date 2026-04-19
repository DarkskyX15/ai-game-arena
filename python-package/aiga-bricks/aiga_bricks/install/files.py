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
    file_type: str
    real_path: str
    hash_name: str
    hash_value: str
    size: int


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
            file_type=entry.file_type,
            real_path=entry.real_path,
            hash_name=file_info['hash_name'],
            hash_value=file_info['hash'],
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


def copy_client_file(
    source: Path,
    target: Path,
    hash_name: Optional[str] = None
) -> Path:
    """
    复制客户端文件

    Args:
        source: 源文件路径
        target: 目标目录
        hash_name: 哈希文件名（可选）

    Returns:
        目标文件路径
    """
    target.parent.mkdir(parents=True, exist_ok=True)

    if hash_name:
        dst = target.parent / hash_name
    else:
        dst = target

    if not dst.exists():
        shutil.copy2(source, dst)

    return dst
