#!/usr/bin/env python3
"""
游戏模块安装工具（重构版）

使用 aiga_bricks.install 子包实现。

功能：
1. 读取游戏包的 game.json 元数据
2. 复制后端文件到 app/games/{module}/
3. 处理客户端文件（哈希重命名）并生成 manifest
4. 更新 games.json 注册表

使用方法：
    python scripts/aiga.py install /path/to/game_package
    python scripts/aiga.py list
    python scripts/aiga.py uninstall <game_type>
"""

import sys
import argparse
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from aiga_bricks.install import (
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
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@dataclass
class InstallResult:
    """安装结果"""
    success: bool
    game_type: Optional[str] = None
    error: Optional[str] = None


class GameInstaller:
    """
    游戏模块安装器（重构版）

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


def cmd_install(args, installer: GameInstaller) -> int:
    """处理 install 子命令"""
    package_path = Path(args.package_path).resolve()
    if not package_path.exists():
        print(f"Error: Package path does not exist: {package_path}")
        return 1

    result = installer.install(package_path)

    if result.success:
        print(f"✓ Successfully installed game: {result.game_type}")
        print(f"  - Registry updated: {installer.registry_path}")
        if result.game_type:
            print(f"  - Backend files: {installer.backend_dir / result.game_type}")
            print(f"  - Manifest: {installer.manifest_dir / f'{result.game_type}.json'}")
        return 0
    else:
        print(f"✗ Installation failed: {result.error}")
        return 1


def cmd_list(args, installer: GameInstaller) -> int:
    """处理 list 子命令"""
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


def cmd_uninstall(args, installer: GameInstaller) -> int:
    """处理 uninstall 子命令"""
    result = installer.uninstall(args.game_type)

    if result.success:
        print(f"✓ Successfully uninstalled game: {result.game_type}")
        return 0
    else:
        print(f"✗ Uninstallation failed: {result.error}")
        return 1


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(
        description="AI Game Arena - Game Module Manager",
        prog="aiga.py"
    )

    # 全局选项
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose output"
    )
    parser.add_argument(
        "--backend-dir",
        type=str,
        default="app/games",
        help="Backend games directory (default: app/games)"
    )
    parser.add_argument(
        "--static-dir",
        type=str,
        default="app/static",
        help="Static files directory (default: app/static)"
    )
    parser.add_argument(
        "--registry",
        type=str,
        default="app/games.json",
        help="Games registry file (default: games.json)"
    )

    # 子命令
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # install 子命令
    install_parser = subparsers.add_parser(
        "install",
        help="Install a game module from a package directory"
    )
    install_parser.add_argument(
        "package_path",
        type=str,
        help="Path to game package directory"
    )

    # list 子命令
    list_parser = subparsers.add_parser(
        "list",
        help="List all installed games"
    )

    # uninstall 子命令
    uninstall_parser = subparsers.add_parser(
        "uninstall",
        help="Uninstall a game module"
    )
    uninstall_parser.add_argument(
        "game_type",
        type=str,
        help="Game type identifier (e.g., 'test-game')"
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # 确定后端根目录
    backend_dir = Path(__file__).parent.parent

    registry_path = backend_dir / args.registry
    backend_games_dir = backend_dir / args.backend_dir
    static_files_dir = backend_dir / args.static_dir / "files"
    manifest_dir = backend_dir / args.static_dir / "manifest"

    # 创建安装器
    installer = GameInstaller(
        registry_path=registry_path,
        backend_dir=backend_games_dir,
        static_files_dir=static_files_dir,
        manifest_dir=manifest_dir
    )

    # 根据子命令执行相应操作
    if args.command == "install":
        exit_code = cmd_install(args, installer)
    elif args.command == "list":
        exit_code = cmd_list(args, installer)
    elif args.command == "uninstall":
        exit_code = cmd_uninstall(args, installer)
    else:
        # 如果没有指定子命令，显示帮助
        parser.print_help()
        exit_code = 0

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
