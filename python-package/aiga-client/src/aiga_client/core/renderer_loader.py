"""
Renderer 动态加载模块

负责从服务器下载并动态加载 Renderer 模块
使用 aiga_bricks.loader 实现模块加载
"""

import sys
import json
import shutil
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, Type

from aiga_bricks.loader import ModuleLoader, get_export_renderer, ModuleLoadError
from aiga_client.core.file_manager import FileManager
from aiga_client.exceptions import RendererLoadError

logger = logging.getLogger(__name__)


class RendererLoader:
    """
    Renderer 动态加载器

    职责：
    - 从服务器获取文件清单（/imports/{game_type}）
    - 下载 renderer 文件到本地缓存（按游戏分模块组织）
    - 使用 ModuleLoader 加载模块（自动管理路径）
    - 版本检查和自动更新
    - 缓存管理

    存储结构：
    .aiga/
    ├── cache.json              # 元信息数据库
    └── renderer/
        ├── buckshot/           # 游戏包目录
        │   ├── __init__.py     # 导出 Renderer 类
        │   ├── renderer.py     # 主逻辑
        │   └── utils.py        # 辅助函数
        └── chess/
            ├── __init__.py
            └── renderer.py

    cache.json 结构：
    {
        "version": "1.0.0",
        "renderers": {
            "buckshot": {
                "version": "1.0.0",
                "last_updated": "2024-03-26T10:00:00Z",
                "files": {
                    "__init__.py": {"hash": "sha256:abc123...", "size": 1024},
                    "renderer.py": {"hash": "sha256:def456...", "size": 2048}
                }
            }
        }
    }
    """

    AIGA_DIR = ".aiga"
    RENDERER_DIR = "renderer"
    CACHE_FILE = "cache.json"

    def __init__(
        self,
        http_url: str,
        base_dir: Optional[Path] = None
    ):
        self._file_manager = FileManager(http_url)
        self.base_dir = base_dir or Path.cwd()
        self.aiga_dir = self.base_dir / self.AIGA_DIR
        self.renderer_dir = self.aiga_dir / self.RENDERER_DIR
        self.cache_file = self.aiga_dir / self.CACHE_FILE

        # 确保目录存在
        self.renderer_dir.mkdir(parents=True, exist_ok=True)

        # 加载或创建 cache.json
        self._cache = self._load_cache()

        # 注意：不再手动将 renderer_dir 加入 sys.path
        # 路径管理由 ModuleLoader 负责

    def _load_cache(self) -> Dict[str, Any]:
        """加载 cache.json，不存在则创建默认结构"""
        if self.cache_file.exists():
            with open(self.cache_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {"version": "1.0.0", "renderers": {}}

    def _save_cache(self) -> None:
        """保存 cache.json"""
        with open(self.cache_file, 'w', encoding='utf-8') as f:
            json.dump(self._cache, f, indent=2, ensure_ascii=False)

    def _normalize_module_name(self, game_type: str) -> str:
        """
        将游戏类型名称转换为有效的 Python 模块名

        Python 模块名不能包含连字符，需要替换为下划线

        Args:
            game_type: 原始游戏类型名称，如 "guess-number-pro"

        Returns:
            有效的模块名，如 "guess_number_pro"
        """
        return game_type.replace("-", "_")

    async def load_renderer(self, game_type: str, core) -> Any:
        """
        加载指定游戏的 Renderer

        Args:
            game_type: 游戏类型，如 "buckshot"
            core: AgentClientCore 实例，传给 Renderer 构造函数

        Returns:
            Renderer 实例

        Raises:
            RendererLoadError: 加载失败
        """
        # 1. 获取服务器 manifest
        manifest = await self._file_manager.fetch_manifest(game_type)

        # 2. 检查是否需要更新
        if self._needs_update(game_type, manifest):
            # 3. 下载/更新文件
            await self._update_renderer_files(game_type, manifest)
            # 4. 更新 cache.json
            self._update_cache(game_type, manifest)

        # 5. 使用 ModuleLoader 导入模块（自动管理路径）
        module_name = self._normalize_module_name(game_type)
        renderer_class = self._import_renderer(module_name)

        # 6. 实例化 Renderer（传入 core）
        renderer = renderer_class(core)

        return renderer

    def _import_renderer(self, module_name: str) -> Type:
        """
        使用 ModuleLoader 导入 Renderer 类

        导入路径: {game_type} (因为 renderer_dir 已在 sys.path 中)
        期望从模块中读取 ExportRenderer 类

        Args:
            module_name: 归一化后的模块名

        Returns:
            Renderer 类

        Raises:
            RendererLoadError: 加载失败
        """
        # 使用 ModuleLoader 管理路径
        with ModuleLoader(self.renderer_dir) as loader:
            try:
                module = loader.load_module(module_name)
                renderer_class = get_export_renderer(module)
                if renderer_class is None:
                    raise RendererLoadError(
                        f"Module {module_name} does not export 'ExportRenderer'"
                    )
                return renderer_class
            except ModuleLoadError as e:
                raise RendererLoadError(f"Failed to import renderer: {e}")

    async def _update_renderer_files(
        self,
        game_type: str,
        manifest: Dict[str, Any]
    ) -> None:
        """
        下载/更新 renderer 文件

        将文件保存到 .aiga/renderer/{module_name}/ 目录
        使用归一化后的模块名（连字符替换为下划线）
        支持多级目录结构，根据 real_path 创建子目录

        Args:
            game_type: 游戏类型
            manifest: 包含文件清单的 manifest 字典
        """
        module_name = self._normalize_module_name(game_type)
        game_dir = self.renderer_dir / module_name
        game_dir.mkdir(parents=True, exist_ok=True)

        # 获取 renderer 类型文件列表
        renderer_files = [
            f for f in manifest.get("files", [])
            if f.get("type") == "renderer"
        ]

        for file_info in renderer_files:
            hash_name = file_info["hash_name"]
            real_path = file_info["real_path"]
            target_path = game_dir / real_path

            # 下载文件（会自动创建子目录）
            await self._file_manager.download_file(hash_name, target_path)

    def _needs_update(self, game_type: str, manifest: Dict) -> bool:
        """检查是否需要更新

        版本检查策略：
        1. 首先比较 manifest 中的 version 字段（字符串比较）
        2. 如果 version 不同，直接重新下载所有文件
        3. 如果 version 相同，再检查文件哈希和存在性
        """
        cached = self._cache.get("renderers", {}).get(game_type, {})

        # 检查版本号（字符串比较，必须完全相等）
        server_version = manifest.get("version", "")
        cached_version = cached.get("version", "")

        if server_version != cached_version:
            logger.info(f"Version mismatch for {game_type}: "
                       f"server={server_version}, cached={cached_version}")
            return True

        # 检查文件是否存在且哈希匹配
        # 使用归一化后的模块名
        module_name = self._normalize_module_name(game_type)
        game_dir = self.renderer_dir / module_name
        if not game_dir.exists():
            return True

        for file_path_str, file_info in cached.get("files", {}).items():
            file_path = game_dir / file_path_str
            if not file_path.exists():
                return True
            if not self._file_manager.verify_hash(file_path, file_info.get("hash")):
                return True

        return False

    def _update_cache(self, game_type: str, manifest: Dict) -> None:
        """更新 cache.json

        使用 real_path 作为文件键，支持多级目录结构。
        """
        renderer_files = {}
        for f in manifest.get("files", []):
            if f.get("type") == "renderer":
                file_key = f["real_path"]
                renderer_files[file_key] = {
                    "hash": f["hash"],
                    "size": f.get("size", 0)
                }

        self._cache["renderers"][game_type] = {
            "version": manifest.get("version", ""),
            "last_updated": datetime.now().isoformat(),
            "files": renderer_files
        }
        self._save_cache()

    def clear_cache(self, game_type: Optional[str] = None) -> None:
        """清除缓存"""
        if game_type:
            game_dir = self.renderer_dir / game_type
            if game_dir.exists():
                shutil.rmtree(game_dir)
            if game_type in self._cache.get("renderers", {}):
                del self._cache["renderers"][game_type]
        else:
            if self.renderer_dir.exists():
                shutil.rmtree(self.renderer_dir)
            self._cache["renderers"] = {}

        self._save_cache()

    async def close(self) -> None:
        """关闭资源"""
        await self._file_manager.close()
