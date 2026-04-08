#!/usr/bin/env python3
"""
游戏模块安装工具

用于安装游戏模块到后端系统。

功能：
1. 读取游戏包的 game.json 元数据
2. 复制后端文件到 app/games/{module}/
3. 处理客户端文件（哈希重命名）并生成 manifest
4. 更新 games.json 注册表

使用方法：
    python scripts/install_game.py /path/to/game_package
    
或：
    python -m scripts.install_game /path/to/game_package
"""

import sys
import json
import shutil
import hashlib
import argparse
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional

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


def calculate_hash(file_path: Path) -> str:
    """
    计算文件的 SHA256 哈希
    
    Args:
        file_path: 文件路径
        
    Returns:
        str: sha256:xxxxx 格式的哈希值
    """
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hasher.update(chunk)
    return f"sha256:{hasher.hexdigest()}"


def get_hash_name(file_path: Path, full_hash: str) -> str:
    """
    生成哈希文件名
    
    格式：前16位哈希 + 原扩展名
    
    Args:
        file_path: 原文件路径
        full_hash: 完整哈希值
        
    Returns:
        str: 哈希文件名
    """
    hash_value = full_hash.split(":")[1]
    return f"{hash_value[:16]}{file_path.suffix}"





class GameInstaller:
    """
    游戏模块安装器
    
    负责将游戏模块安装到后端系统。
    """
    
    def __init__(
        self,
        registry_path: Path,
        backend_dir: Path,
        static_files_dir: Path,
        manifest_dir: Path
    ):
        """
        初始化安装器
        
        Args:
            registry_path: games.json 路径
            backend_dir: 后端模块目录 (app/games/)
            static_files_dir: 静态文件目录 (app/static/files/)
            manifest_dir: manifest 目录 (app/static/manifest/)
        """
        self.registry_path = registry_path
        self.backend_dir = backend_dir
        self.static_files_dir = static_files_dir
        self.manifest_dir = manifest_dir
    
    def _load_registry(self) -> Dict[str, Any]:
        """加载 games.json"""
        if not self.registry_path.exists():
            return {}
        
        with open(self.registry_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _save_registry(self, registry: Dict[str, Any]) -> None:
        """保存 games.json"""
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.registry_path, 'w', encoding='utf-8') as f:
            json.dump(registry, f, indent=4, ensure_ascii=False)
    
    def _copy_backend_files(
        self,
        game_package_path: Path,
        backend_files: List[str],
        module_name: str
    ) -> None:
        """
        复制后端文件到 app/games/{module}/

        保留原始目录结构，支持子目录中的文件。

        Args:
            game_package_path: 游戏包路径
            backend_files: 后端文件列表（支持相对路径，如 "ff/script.py"）
            module_name: 模块名（用于目录名）
        """
        target_base_dir = self.backend_dir / module_name
        target_base_dir.mkdir(parents=True, exist_ok=True)

        copied_count = 0
        for file_path in backend_files:
            src = game_package_path / file_path
            if not src.exists():
                logger.warning(f"Backend file not found: {src}")
                continue

            # 保留相对路径结构
            file_path_obj = Path(file_path)
            dst = target_base_dir / file_path_obj

            # 确保目标目录存在
            dst.parent.mkdir(parents=True, exist_ok=True)

            shutil.copy2(src, dst)
            logger.debug(f"Copied backend file: {src} -> {dst}")
            copied_count += 1

        logger.info(f"Copied {copied_count} backend files to {target_base_dir}")
    
    def _process_client_files(
        self,
        game_package_path: Path,
        client_files: List[Dict[str, str]]
    ) -> List[Dict[str, Any]]:
        """
        处理客户端文件

        复制文件到静态目录，使用哈希重命名
        文件类型直接从 game.json 中读取
        支持多级目录结构，通过 prefix 字段指定路径前缀并生成 real_path

        Args:
            game_package_path: 游戏包路径
            client_files: 客户端文件列表，每个元素为 {"path": str, "type": str, "prefix": str}
                - path: 文件的完整相对路径（如 "files/utils/helpers.py"）
                - type: 文件类型（如 "renderer"）
                - prefix: 路径前缀，将从 path 中移除得到 real_path

        Returns:
            List[Dict]: manifest 文件条目列表
        """
        self.static_files_dir.mkdir(parents=True, exist_ok=True)

        manifest_files = []

        for file_entry in client_files:
            file_path = file_entry.get("path")
            file_type = file_entry.get("type", "unknown")
            prefix = file_entry.get("prefix", "")

            if not file_path:
                logger.warning(f"Invalid file entry (missing path): {file_entry}")
                continue

            src = game_package_path / file_path
            if not src.exists():
                logger.warning(f"Client file not found: {src}")
                continue

            # 计算哈希
            file_hash = calculate_hash(src)
            hash_name = get_hash_name(src, file_hash)
            dst = self.static_files_dir / hash_name

            # 复制文件（如果不存在）
            if not dst.exists():
                shutil.copy2(src, dst)
                logger.debug(f"Copied client file: {src} -> {dst}")
            else:
                logger.debug(f"Client file already exists: {dst}")

            # 计算 real_path：从 path 中移除 prefix
            # 例如：path="files/utils/helpers.py", prefix="files/" -> real_path="utils/helpers.py"
            if prefix and file_path.startswith(prefix):
                real_path = file_path[len(prefix):]
            else:
                real_path = file_path

            # 获取文件大小
            file_size = src.stat().st_size

            # 添加到 manifest
            manifest_files.append({
                "type": file_type,
                "hash_name": hash_name,
                "real_path": real_path,
                "hash": file_hash,
                "size": file_size
            })

        logger.info(f"Processed {len(manifest_files)} client files")
        return manifest_files
    
    def _generate_manifest(
        self,
        game_type: str,
        version: str,
        files: List[Dict[str, Any]]
    ) -> Path:
        """
        生成 manifest 文件

        Args:
            game_type: 游戏类型
            version: 游戏版本（从 game.json 复制）
            files: 文件条目列表

        Returns:
            Path: manifest 文件路径
        """
        self.manifest_dir.mkdir(parents=True, exist_ok=True)

        manifest = {
            "game_type": game_type,
            "version": version,
            "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "files": files
        }

        manifest_path = self.manifest_dir / f"{game_type}.json"
        with open(manifest_path, 'w', encoding='utf-8') as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)

        logger.info(f"Generated manifest: {manifest_path}")
        return manifest_path
    
    def _update_registry(
        self,
        game_type: str,
        metadata: Dict[str, Any]
    ) -> None:
        """
        更新 games.json 注册表

        Args:
            game_type: 游戏类型
            metadata: game.json 元数据
        """
        registry = self._load_registry()

        registry[game_type] = {
            "name": metadata['name'],
            "description": metadata['description'],
            "module": metadata['module'],
            "version": metadata['version'],
            "config": metadata.get('config', {})
        }

        self._save_registry(registry)
        logger.info(f"Updated registry: {game_type}")

    def list_games(self) -> List[Dict[str, Any]]:
        """
        列出所有已安装的游戏

        Returns:
            List[Dict]: 游戏信息列表，每个元素包含 type, name, version, module 等
        """
        registry = self._load_registry()

        games = []
        for game_type, entry in registry.items():
            games.append({
                "type": game_type,
                "name": entry.get("name", "Unknown"),
                "description": entry.get("description", ""),
                "version": entry.get("version", "unknown"),
                "module": entry.get("module", ""),
            })

        # 按名称排序
        games.sort(key=lambda x: x["name"])
        return games

    def _load_manifest(self, game_type: str) -> Optional[Dict[str, Any]]:
        """
        加载游戏的 manifest 文件

        Args:
            game_type: 游戏类型

        Returns:
            Optional[Dict]: manifest 数据，如果不存在则返回 None
        """
        manifest_path = self.manifest_dir / f"{game_type}.json"
        if not manifest_path.exists():
            return None

        try:
            with open(manifest_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            logger.warning(f"Failed to load manifest for {game_type}: {e}")
            return None

    def uninstall(self, game_type: str) -> InstallResult:
        """
        卸载游戏模块

        卸载流程：
        1. 从注册表中移除游戏条目
        2. 读取 manifest 并删除静态文件
        3. 删除 manifest 文件
        4. 删除后端文件目录

        Args:
            game_type: 游戏类型标识

        Returns:
            InstallResult: 卸载结果
        """
        logger.info(f"Uninstalling game: {game_type}")

        # 1. 检查游戏是否已安装
        registry = self._load_registry()
        if game_type not in registry:
            return InstallResult(
                success=False,
                error=f"Game not found in registry: {game_type}"
            )

        entry = registry[game_type]
        module_name = entry.get("module", game_type.replace("-", "_"))

        try:
            # 2. 从注册表中移除
            del registry[game_type]
            self._save_registry(registry)
            logger.info(f"Removed from registry: {game_type}")

            # 3. 读取 manifest 并删除静态文件
            manifest = self._load_manifest(game_type)
            if manifest:
                files = manifest.get("files", [])
                for file_entry in files:
                    hash_name = file_entry.get("hash_name")
                    if hash_name:
                        static_file_path = self.static_files_dir / hash_name
                        if static_file_path.exists():
                            static_file_path.unlink()
                            logger.info(f"Removed static file: {static_file_path}")
                        else:
                            logger.warning(f"Static file not found: {static_file_path}")
            else:
                logger.warning(f"Manifest not found for {game_type}, skipping static file cleanup")

            # 4. 删除 manifest 文件
            manifest_path = self.manifest_dir / f"{game_type}.json"
            if manifest_path.exists():
                manifest_path.unlink()
                logger.info(f"Removed manifest: {manifest_path}")
            else:
                logger.warning(f"Manifest not found: {manifest_path}")

            # 5. 删除后端文件目录
            backend_dir = self.backend_dir / module_name
            if backend_dir.exists():
                shutil.rmtree(backend_dir)
                logger.info(f"Removed backend directory: {backend_dir}")
            else:
                logger.warning(f"Backend directory not found: {backend_dir}")

            logger.info(f"Successfully uninstalled game: {game_type}")
            return InstallResult(success=True, game_type=game_type)

        except Exception as e:
            logger.error(f"Uninstallation failed: {e}", exc_info=True)
            return InstallResult(success=False, error=str(e))
    
    def install(self, game_package_path: Path) -> InstallResult:
        """
        安装游戏模块
        
        完整安装流程：
        1. 读取 game.json
        2. 复制后端文件
        3. 处理客户端文件
        4. 生成 manifest
        5. 更新注册表
        
        Args:
            game_package_path: 游戏包路径
            
        Returns:
            InstallResult: 安装结果
        """
        logger.info(f"Installing game from: {game_package_path}")
        
        # 1. 读取 game.json
        game_json_path = game_package_path / "game.json"
        if not game_json_path.exists():
            return InstallResult(
                success=False, 
                error=f"Missing game.json in {game_package_path}"
            )
        
        try:
            with open(game_json_path, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
        except json.JSONDecodeError as e:
            return InstallResult(
                success=False, 
                error=f"Invalid game.json: {e}"
            )
        
        # 验证必要字段
        required_fields = ['type', 'name', 'description', 'module', 'version', 'files']
        for field in required_fields:
            if field not in metadata:
                return InstallResult(
                    success=False, 
                    error=f"Missing required field in game.json: {field}"
                )
        
        game_type = metadata['type']
        module_name = metadata['module']
        game_version = metadata['version']
        files = metadata['files']

        logger.info(f"Game type: {game_type}, Module: {module_name}, Version: {game_version}")

        try:
            # 2. 复制后端文件
            if 'backend' in files:
                self._copy_backend_files(
                    game_package_path,
                    files['backend'],
                    module_name
                )

            # 3. 处理客户端文件
            manifest_files = []
            if 'client' in files:
                manifest_files = self._process_client_files(
                    game_package_path,
                    files['client']
                )

            # 4. 生成 manifest
            if manifest_files:
                self._generate_manifest(game_type, game_version, manifest_files)
            
            # 5. 更新注册表
            self._update_registry(game_type, metadata)
            
            logger.info(f"Successfully installed game: {game_type}")
            return InstallResult(success=True, game_type=game_type)
            
        except Exception as e:
            logger.error(f"Installation failed: {e}", exc_info=True)
            return InstallResult(success=False, error=str(e))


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
        prog="install_game.py"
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
