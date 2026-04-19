"""
安装工具子包

提供游戏模块安装相关的工具函数。
"""

from .config import (
    REQUIRED_FIELDS,
    GameConfigError,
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
    copy_client_file,
)

from .registry import (
    RegistryEntry,
    Registry,
    write_manifest,
)

__all__ = [
    # 配置
    'REQUIRED_FIELDS',
    'GameConfigError',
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
    'copy_client_file',
    # 注册表
    'RegistryEntry',
    'Registry',
    'write_manifest',
]
