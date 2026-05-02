"""
模块动态加载器

提供游戏模块的动态加载功能，支持从已安装路径加载 Server Logic 和 Renderer。
"""

import importlib
import sys
from pathlib import Path
from types import ModuleType
from typing import Type, Optional, Callable, Dict, Any

from .game_interface import GameInterface


class ModuleLoadError(Exception):
    """模块加载错误"""
    pass


def add_to_path(directory: Path) -> None:
    """
    将目录添加到 Python 路径
    
    Args:
        directory: 要添加的目录
    """
    str_path = str(directory.resolve())
    if str_path not in sys.path:
        sys.path.insert(0, str_path)


def remove_from_path(directory: Path) -> None:
    """
    从 Python 路径中移除目录
    
    Args:
        directory: 要移除的目录
    """
    str_path = str(directory.resolve())
    if str_path in sys.path:
        sys.path.remove(str_path)


def get_game_factory(module: ModuleType) -> Optional[Callable[[str], GameInterface]]:
    """
    从模块中获取 game_factory 工厂函数
    
    工厂函数签名: game_factory(game_id: str) -> GameInterface
    
    Args:
        module: 游戏模块
        
    Returns:
        game_factory 函数或 None
    """
    factory = getattr(module, 'game_factory', None)
    if factory and callable(factory):
        return factory # type: ignore
    return None


def get_export_renderer(module: ModuleType) -> Optional[Type]:
    """
    从模块中获取 ExportRenderer 渲染器类
    
    客户端 Renderer 模块必须导出 ExportRenderer 类。
    
    Args:
        module: Renderer 模块
        
    Returns:
        ExportRenderer 类或 None
        
    Example:
        >>> renderer_class = get_export_renderer(renderer_module)
        >>> renderer = renderer_class(core)
    """
    renderer_class = getattr(module, 'ExportRenderer', None)
    if renderer_class and isinstance(renderer_class, type):
        return renderer_class
    return None


class ModuleLoader:
    """
    模块加载器
    
    自动管理路径的添加和移除，记录加载的模块，支持热重载。
    
    Example:
        >>> with ModuleLoader(Path("./games")) as ctx:
        ...     # 加载 Server Logic
        ...     server_module = ctx.load_module("app.games.guess_number")
        ...     game_factory = get_game_factory(server_module)
        ...     game = game_factory("game-001")
        ...     
        ...     # 加载 Renderer
        ...     renderer_module = ctx.load_module("guess_number_renderer")
        ...     RendererClass = get_export_renderer(renderer_module)
        ...     
        ...     # 热重载所有模块
        ...     ctx.reload_all()
        ... # 路径自动清理
    """
    
    def __init__(self, base_path: Optional[str | Path] = None):
        """
        初始化模块加载器
        
        Args:
            base_path: 可选的模块搜索路径。为 None 时不修改 sys.path
        """
        self.base_path = Path(base_path).resolve() if base_path else None
        self._loaded_modules: Dict[str, ModuleType] = {}
        self._active = False
    
    def __enter__(self):
        """进入上下文，如有 base_path 则添加路径"""
        if self.base_path:
            add_to_path(self.base_path)
        self._active = True
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """退出上下文，如有 base_path 则移除路径"""
        if self._active and self.base_path:
            remove_from_path(self.base_path)
        self._active = False
        return False
    
    def load_module(self, module_path: str) -> ModuleType:
        """
        加载模块并记录
        
        Args:
            module_path: 模块导入路径（如 app.games.guess_number）
            
        Returns:
            加载的模块
            
        Raises:
            ModuleLoadError: 导入失败
        """
        try:
            module = importlib.import_module(module_path)
            self._loaded_modules[module_path] = module
            return module
        except ImportError as e:
            raise ModuleLoadError(f"Failed to import {module_path}: {e}")
    
    def reload_module(self, module_path: str, *, keep_cache: bool = True) -> ModuleType:
        """
        重新加载指定模块

        只能重载通过当前加载器加载的模块。

        Args:
            module_path: 模块导入路径
            keep_cache: 是否保留 sys.modules 缓存。
                        True  → importlib.reload
                        False → 从 sys.modules 移除后 importlib.import_module 全新导入

        Returns:
            重新加载后的模块

        Raises:
            ModuleLoadError: 模块未通过当前加载器加载或重载失败
        """
        if module_path not in self._loaded_modules:
            raise ModuleLoadError(
                f"Module {module_path} was not loaded by this loader. "
                f"Only modules loaded via load_module() can be reloaded."
            )

        # 确保路径在 sys.path 中（仅在 base_path 不为 None 时）
        if not self._active and self.base_path:
            add_to_path(self.base_path)

        try:
            if not keep_cache:
                self._clear_module_cache(module_path)
            module = sys.modules.get(module_path)
            if module is None:
                module = importlib.import_module(module_path)
            else:
                module = importlib.reload(module)

            # 更新存储的模块引用
            self._loaded_modules[module_path] = module
            return module
        except ImportError as e:
            raise ModuleLoadError(f"Failed to reload {module_path}: {e}")
        finally:
            # 如果上下文未激活且 base_path 不为 None，清理路径
            if not self._active and self.base_path:
                remove_from_path(self.base_path)
    
    def reload_all(self, *, keep_cache: bool = True) -> dict[str, bool]:
        """
        重新加载所有通过当前加载器加载的模块

        Args:
            keep_cache: 是否保留 sys.modules 缓存。

        Returns:
            重载结果字典 {module_path: success_bool}
        """
        results = {}

        # 确保路径在 sys.path 中（仅在 base_path 不为 None 时）
        path_was_added = False
        if not self._active and self.base_path:
            add_to_path(self.base_path)
            path_was_added = True

        try:
            for module_path in list(self._loaded_modules.keys()):
                try:
                    if not keep_cache:
                        self._clear_module_cache(module_path)
                    module = sys.modules.get(module_path)
                    if module is not None:
                        self._loaded_modules[module_path] = importlib.reload(module)
                    else:
                        self._loaded_modules[module_path] = importlib.import_module(module_path)
                    results[module_path] = True
                except Exception as e:
                    results[module_path] = False
        finally:
            # 如果上下文未激活且 base_path 不为 None，清理路径
            if path_was_added and self.base_path:
                remove_from_path(self.base_path)

        return results

    @staticmethod
    def _clear_module_cache(module_path: str) -> None:
        """
        从 sys.modules 中清除以 module_path 开头的所有模块

        例如清除 "server" 时会同时移除 "server"、"server.config"、
        "server.game" 等所有子模块。

        Args:
            module_path: 要清除的模块前缀
        """
        prefix = module_path + "."
        for key in list(sys.modules.keys()):
            if key == module_path or key.startswith(prefix):
                sys.modules.pop(key, None)
    
    def is_loaded(self, module_path: str) -> bool:
        """
        检查模块是否通过当前加载器加载
        
        Args:
            module_path: 模块导入路径
            
        Returns:
            是否已加载
        """
        return module_path in self._loaded_modules
    
    def get_module(self, module_path: str) -> Optional[ModuleType]:
        """
        获取已加载的模块
        
        Args:
            module_path: 模块导入路径
            
        Returns:
            已加载的模块，未找到则返回 None
        """
        return self._loaded_modules.get(module_path)
    
    def clear(self) -> None:
        """清空已加载模块记录"""
        self._loaded_modules.clear()
