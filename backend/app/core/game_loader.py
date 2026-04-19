"""
游戏模块动态加载器

负责从 games.json 注册表动态加载游戏模块。
使用 aiga_bricks.loader 实现运行时动态导入。
"""

import json
import logging
from pathlib import Path
from types import ModuleType
from dataclasses import dataclass
from typing import Dict, Any, Optional, Callable, List

from aiga_bricks.loader import ModuleLoader, get_game_factory, ModuleLoadError
from app.core.game_manager import GameInterface, GameManager

logger = logging.getLogger(__name__)


@dataclass
class GameRegistryEntry:
    """
    游戏注册表条目
    
    Attributes:
        name: 游戏显示名称
        description: 游戏描述
        module: Python模块名，用于导入路径 app.games.{module}
        version: 游戏版本
        config: 游戏配置结构定义（可选）
    """
    name: str
    description: str
    module: str
    version: str
    config: Optional[Dict[str, Any]] = None
    
    def __post_init__(self) -> None:
        """初始化后处理，确保config有默认值"""
        if self.config is None:
            self.config = {}


class GameLoader:
    """
    游戏模块动态加载器
    
    负责：
    1. 从 games.json 加载游戏注册表
    2. 使用 ModuleLoader 动态导入游戏模块
    3. 使用 get_game_factory 获取工厂函数
    4. 将游戏注册到 GameManager
    
    使用示例：
        loader = GameLoader(Path("games.json"))
        loader.load_registry()
        loader.register_all_games(game_manager)
    """
    
    def __init__(self, registry_path: Path):
        """
        初始化游戏加载器
        
        Args:
            registry_path: games.json 文件路径
        """
        self.registry_path: Path = registry_path
        self._registry: Dict[str, GameRegistryEntry] = {}
        self._factories: Dict[str, Callable[[str], GameInterface]] = {}
        
        # 使用 ModuleLoader，base_path=None 表示不修改 sys.path
        self._module_loader = ModuleLoader()
    
    def load_registry(self) -> None:
        """
        加载 games.json 注册表
        
        Raises:
            FileNotFoundError: 注册表文件不存在
            json.JSONDecodeError: JSON解析错误
        """
        if not self.registry_path.exists():
            raise FileNotFoundError(f"Registry file not found: {self.registry_path}")
        
        with open(self.registry_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        self._registry = {}
        for game_type, entry_data in data.items():
            try:
                self._registry[game_type] = GameRegistryEntry(**entry_data)
                logger.debug(f"Loaded registry entry: {game_type}")
            except TypeError as e:
                logger.error(f"Invalid registry entry for {game_type}: {e}")
                continue
        
        logger.info(f"Loaded {len(self._registry)} games from registry")
    
    def get_registry_entry(self, game_type: str) -> Optional[GameRegistryEntry]:
        """
        获取指定游戏的注册表条目
        
        Args:
            game_type: 游戏类型唯一标识
            
        Returns:
            Optional[GameRegistryEntry]: 注册表条目，不存在则返回None
        """
        return self._registry.get(game_type)
    
    def get_all_game_types(self) -> List[str]:
        """
        获取所有已注册的游戏类型
        
        Returns:
            List[str]: 游戏类型列表
        """
        return list(self._registry.keys())
    
    def load_game_module(self, game_type: str) -> Optional[ModuleType]:
        """
        动态加载游戏模块
        
        使用 ModuleLoader 导入 app.games.{module} 模块
        
        Args:
            game_type: 游戏类型唯一标识
            
        Returns:
            Optional[ModuleType]: 加载的模块，失败则返回None
        """
        # 获取注册表条目
        entry = self._registry.get(game_type)
        if not entry:
            logger.error(f"Game type not found in registry: {game_type}")
            return None
        
        # 构建模块导入路径
        module_path = f"app.games.{entry.module}"
        
        # 检查是否已加载，使用 get_module 获取
        module = self._module_loader.get_module(module_path)
        if module is not None:
            return module
        
        # 使用 ModuleLoader 加载
        try:
            module = self._module_loader.load_module(module_path)
            logger.debug(f"Loaded module for {game_type}: {module_path}")
            return module
        except ModuleLoadError as e:
            logger.error(f"Failed to load module {module_path} for {game_type}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error loading module {module_path}: {e}")
            return None
    
    def get_game_factory(
        self, 
        game_type: str
    ) -> Optional[Callable[[str], GameInterface]]:
        """
        获取游戏工厂函数
        
        使用 aiga_bricks.loader.get_game_factory 获取工厂函数。
        工厂函数签名：game_factory(game_id: str) -> GameInterface
        
        Args:
            game_type: 游戏类型唯一标识
            
        Returns:
            Optional[Callable]: 工厂函数，失败则返回None
        """
        # 检查是否已缓存
        if game_type in self._factories:
            return self._factories[game_type]
        
        # 加载模块
        module = self.load_game_module(game_type)
        if not module:
            return None
        
        # 使用 aiga_bricks.loader.get_game_factory
        factory = get_game_factory(module)
        if factory is None:
            logger.error(
                f"Module for {game_type} has no 'game_factory' function. "
                f"Please add: def game_factory(game_id) -> GameInterface"
            )
            return None
        
        self._factories[game_type] = factory
        logger.debug(f"Got game factory for {game_type}")
        return factory
    
    def register_game(
        self, 
        game_type: str, 
        game_manager: GameManager
    ) -> bool:
        """
        注册单个游戏到 GameManager
        
        同时注册游戏工厂和配置格式。
        
        Args:
            game_type: 游戏类型唯一标识
            game_manager: 游戏管理器实例
            
        Returns:
            bool: 是否成功注册
        """
        # 获取注册表条目
        entry = self._registry.get(game_type)
        if not entry:
            logger.error(f"Game type not found in registry: {game_type}")
            return False
        
        # 注册游戏工厂
        factory = self.get_game_factory(game_type)
        if not factory:
            return False
        
        try:
            game_manager.register_game_factory(game_type, factory)
            logger.info(f"Registered game factory: {game_type}")
        except Exception as e:
            logger.error(f"Failed to register game factory {game_type}: {e}")
            return False
        
        # 注册配置格式（如果存在）
        if entry.config:
            try:
                game_manager.register_config_format(game_type, entry.config)
                logger.info(f"Registered config format: {game_type}")
            except Exception as e:
                logger.error(f"Failed to register config format {game_type}: {e}")
                # 配置格式注册失败不影响工厂注册成功

        # 注册游戏信息（元数据）
        try:
            game_info = {
                "name": entry.name,
                "description": entry.description,
                "version": entry.version,
                "config": entry.config if entry.config else {}
            }
            game_manager.register_game_info(game_type, game_info)
            logger.info(f"Registered game info: {game_type}")
        except Exception as e:
            logger.error(f"Failed to register game info {game_type}: {e}")
            # 游戏信息注册失败不影响其他注册成功

        return True
    
    def register_all_games(self, game_manager: GameManager) -> Dict[str, bool]:
        """
        注册所有游戏到 GameManager
        
        Args:
            game_manager: 游戏管理器实例
            
        Returns:
            Dict[str, bool]: 各游戏的注册结果
        """
        results = {}
        for game_type in self._registry:
            results[game_type] = self.register_game(game_type, game_manager)
        
        success_count = sum(1 for result in results.values() if result)
        logger.info(f"Registered {success_count}/{len(results)} games")
        
        return results
    
    def reload_game_module(self, game_type: str) -> bool:
        """
        重新加载游戏模块（用于开发热重载）
        
        使用 ModuleLoader 的 reload_module 方法。
        
        Args:
            game_type: 游戏类型唯一标识
            
        Returns:
            bool: 是否成功重载
        """
        entry = self._registry.get(game_type)
        if not entry:
            logger.error(f"Game type not found in registry: {game_type}")
            return False
        
        module_path = f"app.games.{entry.module}"
        
        # 检查是否通过 ModuleLoader 加载
        if not self._module_loader.is_loaded(module_path):
            logger.warning(f"Module {game_type} not loaded by ModuleLoader, cannot reload")
            return False
        
        try:
            # 使用 ModuleLoader 重载
            self._module_loader.reload_module(module_path)
            
            # 清除缓存的工厂函数
            if game_type in self._factories:
                del self._factories[game_type]
            
            logger.info(f"Reloaded module for {game_type}")
            return True
        except ModuleLoadError as e:
            logger.error(f"Failed to reload module {game_type}: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error reloading module {game_type}: {e}")
            return False
    
    def get_game_info(self, game_type: str) -> Optional[Dict[str, Any]]:
        """
        获取游戏信息
        
        Args:
            game_type: 游戏类型唯一标识
            
        Returns:
            Optional[Dict[str, Any]]: 游戏信息字典
        """
        entry = self._registry.get(game_type)
        if not entry:
            return None
        
        module_path = f"app.games.{entry.module}"
        
        return {
            "game_type": game_type,
            "name": entry.name,
            "description": entry.description,
            "version": entry.version,
            "module": entry.module,
            "config": entry.config,
            "loaded": self._module_loader.is_loaded(module_path),
            "factory_available": game_type in self._factories
        }
    
    def get_all_games_info(self) -> List[Dict[str, Any]]:
        """
        获取所有游戏信息
        
        Returns:
            List[Dict[str, Any]]: 所有游戏信息列表
        """
        return [
            self.get_game_info(game_type) 
            for game_type in self._registry.keys()
        ]
