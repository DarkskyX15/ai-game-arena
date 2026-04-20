"""
安装工具子包

提供游戏模块安装相关的工具函数。
"""

from .config import (
    REQUIRED_FIELDS,
    GameConfigError,
    GameMeta,
    load_game_config,
    validate_game_config,
    get_backend_files,
    get_client_files,
    extract_game_metadata,
)

from .hash import (
    calculate_sha256,
    get_short_hash,
    generate_hash_name,
    calculate_file_info,
)

from .files import (
    FileEntry,
    HashedFile,
    process_file_entry,
    process_client_files,
    hash_client_files,
    copy_backend_files,
    remove_client_files,
    remove_backend_files,
)

from .registry import (
    Registry,
    Manifest,
    generate_manifest,
    write_manifest,
    read_manifest,
    remove_manifest,
)

__all__ = [
    # 配置
    'REQUIRED_FIELDS',
    'GameConfigError',
    'GameMeta',
    'load_game_config',
    'validate_game_config',
    'get_backend_files',
    'get_client_files',
    'extract_game_metadata',
    # 哈希
    'calculate_sha256',
    'get_short_hash',
    'generate_hash_name',
    'calculate_file_info',
    # 文件
    'FileEntry',
    'HashedFile',
    'process_file_entry',
    'process_client_files',
    'hash_client_files',
    'copy_backend_files',
    'remove_client_files',
    'remove_backend_files',
    # 注册表
    'Registry',
    # Manifest
    'Manifest',
    'generate_manifest',
    'write_manifest',
    'read_manifest',
    'remove_manifest',
]
