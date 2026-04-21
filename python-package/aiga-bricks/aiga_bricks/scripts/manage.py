#!/usr/bin/env python3
"""
CLI 管理命令实现

提供 install、list、uninstall 子命令的实现。
功能从 backend/scripts/aiga.py 迁移而来。

使用方式：
    from aiga_bricks.scripts.manage import install_game, list_games, uninstall_game
"""

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from ..install import (
    # 配置
    load_game_config,
    validate_game_config,
    get_backend_files,
    get_client_files,
    extract_game_metadata,
    GameConfigError,
    GameMeta,
    # 文件
    process_client_files,
    hash_client_files,
    copy_backend_files,
    remove_client_files,
    remove_backend_files,
    # 注册表
    Registry,
    Manifest,
    generate_manifest,
    write_manifest,
    read_manifest,
    remove_manifest,
)

# 配置日志
logger = logging.getLogger(__name__)


def _get_default_paths():
    """获取默认路径（基于当前工作目录）"""
    cwd = Path.cwd()

    # 尝试找到 backend 目录
    backend_dir = None
    if (cwd / "app" / "games.json").exists():
        backend_dir = cwd
    elif (cwd / "backend" / "app" / "games.json").exists():
        backend_dir = cwd / "backend"
    else:
        # 默认使用当前目录
        backend_dir = cwd

    return {
        "registry_path": backend_dir / "app" / "games.json",
        "backend_dir": backend_dir / "app" / "games",
        "static_files_dir": backend_dir / "app" / "static" / "files",
        "manifest_dir": backend_dir / "app" / "static" / "manifest",
    }


def _check_registry_exists(registry_path: Path) -> bool:
    """
    检查注册表文件是否存在，如果不存在则提示用户

    Args:
        registry_path: 注册表文件路径

    Returns:
        True 表示存在，False 表示不存在
    """
    if registry_path.exists():
        return True

    print(f"⚠️  Cannot find games.json at: {registry_path}")
    print()
    print("These commands should be run from the backend directory.")
    print()
    print("Please try one of the following:")
    print("  1. cd /path/to/backend && aiga <command>")
    print("  2. aiga <command> --registry /path/to/backend/app/games.json")
    print()
    return False


@dataclass
class InstallResult:
    """安装结果"""
    success: bool
    game_type: Optional[str] = None
    error: Optional[str] = None


class GameInstaller:
    """
    游戏模块安装器

    使用 aiga_bricks.install 子包实现所有功能。
    """

    def __init__(
        self,
        registry_path: Path,
        backend_dir: Path,
        static_files_dir: Path,
        manifest_dir: Path
    ):
        self.registry_path = registry_path
        self.backend_dir = backend_dir
        self.static_files_dir = static_files_dir
        self.manifest_dir = manifest_dir
        self._registry: Optional[Registry] = None

    @property
    def registry(self) -> Registry:
        """延迟加载注册表"""
        if self._registry is None:
            self._registry = Registry(self.registry_path).load()
        return self._registry

    def install(self, game_package_path: Path) -> InstallResult:
        """
        安装游戏模块

        使用 install 子包的函数组合实现。
        如果游戏已存在，先自动卸载再安装（覆盖安装）。
        """
        logger.info(f"Installing game from: {game_package_path}")

        # 1. 加载并验证配置
        try:
            config = load_game_config(game_package_path)
        except GameConfigError as e:
            return InstallResult(success=False, error=str(e))

        valid, error = validate_game_config(config)
        if not valid:
            return InstallResult(success=False, error=error)

        # 提取元数据
        meta = extract_game_metadata(config)
        game_type = meta.type
        module_name = meta.module

        logger.info(f"Game type: {game_type}, Module: {module_name}, "
                    f"Version: {meta.version}")

        # 检查是否已存在，如果存在则先卸载（覆盖安装）
        if self.registry.get(game_type) is not None:
            logger.info(f"Game {game_type} already exists, uninstalling first...")
            uninstall_result = self.uninstall(game_type)
            if not uninstall_result.success:
                logger.warning(f"Failed to uninstall existing game: {uninstall_result.error}")
                # 继续安装，不中断流程

        try:
            # 2. 复制后端文件
            backend_files = get_backend_files(config)
            if backend_files:
                target_dir = self.backend_dir / module_name
                copy_backend_files(game_package_path, backend_files, target_dir)
                logger.info(f"Copied {len(backend_files)} backend files")

            # 3. 处理客户端文件
            client_files_config = get_client_files(config)
            if client_files_config:
                # 处理文件条目
                entries = process_client_files(game_package_path, client_files_config)
                # 计算哈希并复制到静态目录
                hashed_files = hash_client_files(entries, self.static_files_dir)
                logger.info(f"Processed {len(hashed_files)} client files")

                # 4. 生成并写入 manifest
                manifest = generate_manifest(
                    game_type=game_type,
                    version=meta.version,
                    files=hashed_files
                )
                write_manifest(manifest, self.manifest_dir)
                logger.info(f"Generated manifest for {game_type}")

            # 5. 更新注册表
            self.registry.add(game_type, meta)
            self.registry.save()
            logger.info(f"Updated registry: {game_type}")

            logger.info(f"Successfully installed game: {game_type}")
            return InstallResult(success=True, game_type=game_type)

        except Exception as e:
            logger.error(f"Installation failed: {e}", exc_info=True)
            return InstallResult(success=False, error=str(e))

    def uninstall(self, game_type: str) -> InstallResult:
        """
        卸载游戏模块

        使用 install 子包的 Registry 类和删除函数实现。
        """
        logger.info(f"Uninstalling game: {game_type}")

        # 1. 检查游戏是否已安装
        entry = self.registry.get(game_type)
        if entry is None:
            return InstallResult(
                success=False,
                error=f"Game not found in registry: {game_type}"
            )

        module_name = entry.module

        try:
            # 2. 从注册表中移除
            self.registry.remove(game_type)
            self.registry.save()
            logger.info(f"Removed from registry: {game_type}")

            # 3. 读取 manifest 并删除静态文件
            manifest_path = self.manifest_dir / f"{game_type}.json"
            manifest = read_manifest(manifest_path)
            if manifest:
                removed_count = remove_client_files(manifest.files, self.static_files_dir)
                logger.info(f"Removed {removed_count} static files")

            # 4. 删除 manifest 文件
            if remove_manifest(manifest_path):
                logger.info(f"Removed manifest: {manifest_path}")

            # 5. 删除后端文件目录
            backend_dir = self.backend_dir / module_name
            if remove_backend_files(backend_dir):
                logger.info(f"Removed backend directory: {backend_dir}")

            logger.info(f"Successfully uninstalled game: {game_type}")
            return InstallResult(success=True, game_type=game_type)

        except Exception as e:
            logger.error(f"Uninstallation failed: {e}", exc_info=True)
            return InstallResult(success=False, error=str(e))

    def list_games(self) -> list:
        """列出所有已安装的游戏"""
        return self.registry.list_all()


def install_game(
    game_package_path: Path,
    registry_path: Optional[Path] = None,
    backend_dir: Optional[Path] = None,
    static_files_dir: Optional[Path] = None,
    manifest_dir: Optional[Path] = None
) -> int:
    """
    install 子命令实现

    Args:
        game_package_path: 游戏包路径
        registry_path: 注册表文件路径（可选，默认自动检测）
        backend_dir: 后端文件目录（可选，默认自动检测）
        static_files_dir: 静态文件目录（可选，默认自动检测）
        manifest_dir: manifest 文件目录（可选，默认自动检测）

    Returns:
        退出码（0 表示成功，1 表示失败）
    """
    # 解析路径
    package_path = game_package_path.resolve()
    if not package_path.exists():
        print(f"Error: Package path does not exist: {package_path}")
        return 1

    # 获取默认路径或使用提供的参数
    defaults = _get_default_paths()
    registry_path = registry_path or defaults["registry_path"]
    backend_dir = backend_dir or defaults["backend_dir"]
    static_files_dir = static_files_dir or defaults["static_files_dir"]
    manifest_dir = manifest_dir or defaults["manifest_dir"]

    # 检查注册表是否存在
    if not _check_registry_exists(registry_path):
        return 1

    # 创建安装器
    installer = GameInstaller(
        registry_path=registry_path,
        backend_dir=backend_dir,
        static_files_dir=static_files_dir,
        manifest_dir=manifest_dir
    )

    # 执行安装
    result = installer.install(package_path)

    if result.success:
        print(f"✓ Successfully installed game: {result.game_type}")
        print(f"  - Registry updated: {registry_path}")
        if result.game_type:
            print(f"  - Backend files: {backend_dir / result.game_type}")
            print(f"  - Manifest: {manifest_dir / f'{result.game_type}.json'}")
        return 0
    else:
        print(f"✗ Installation failed: {result.error}")
        return 1


def list_games(registry_path: Optional[Path] = None) -> int:
    """
    list 子命令实现

    Args:
        registry_path: 注册表文件路径（可选，默认自动检测）

    Returns:
        退出码（0 表示成功，1 表示失败）
    """
    # 获取默认路径或使用提供的参数
    defaults = _get_default_paths()
    registry_path = registry_path or defaults["registry_path"]

    # 检查注册表是否存在
    if not _check_registry_exists(registry_path):
        return 1

    # 创建安装器
    installer = GameInstaller(
        registry_path=registry_path,
        backend_dir=defaults["backend_dir"],
        static_files_dir=defaults["static_files_dir"],
        manifest_dir=defaults["manifest_dir"]
    )

    # 获取游戏列表
    games = installer.list_games()

    if not games:
        print("No games installed.")
        return 0

    print(f"\nInstalled games ({len(games)} total):\n")
    print(f"{'Type':<20} {'Name':<25} {'Version':<10} {'Module':<20}")
    print("-" * 80)

    for game in games:
        print(f"{game['type']:<20} {game['name']:<25} {game['version']:<10} {game['module']:<20}")

    print()
    return 0


def uninstall_game(
    game_type: str,
    registry_path: Optional[Path] = None,
    backend_dir: Optional[Path] = None,
    static_files_dir: Optional[Path] = None,
    manifest_dir: Optional[Path] = None
) -> int:
    """
    uninstall 子命令实现

    Args:
        game_type: 游戏类型标识符
        registry_path: 注册表文件路径（可选，默认自动检测）
        backend_dir: 后端文件目录（可选，默认自动检测）
        static_files_dir: 静态文件目录（可选，默认自动检测）
        manifest_dir: manifest 文件目录（可选，默认自动检测）

    Returns:
        退出码（0 表示成功，1 表示失败）
    """
    # 获取默认路径或使用提供的参数
    defaults = _get_default_paths()
    registry_path = registry_path or defaults["registry_path"]
    backend_dir = backend_dir or defaults["backend_dir"]
    static_files_dir = static_files_dir or defaults["static_files_dir"]
    manifest_dir = manifest_dir or defaults["manifest_dir"]

    # 检查注册表是否存在
    if not _check_registry_exists(registry_path):
        return 1

    # 创建安装器
    installer = GameInstaller(
        registry_path=registry_path,
        backend_dir=backend_dir,
        static_files_dir=static_files_dir,
        manifest_dir=manifest_dir
    )

    # 执行卸载
    result = installer.uninstall(game_type)

    if result.success:
        print(f"✓ Successfully uninstalled game: {result.game_type}")
        return 0
    else:
        print(f"✗ Uninstallation failed: {result.error}")
        return 1
