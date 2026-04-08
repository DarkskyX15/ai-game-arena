# 游戏模块加载器

> 负责从 games.json 注册表动态加载游戏模块，使用 importlib 实现运行时动态导入

---

## 一、系统概述

### 1.1 什么是游戏模块加载器

游戏模块加载器（GameLoader）是后端的基础系统，负责在运行时动态发现和加载游戏模块。它通过解析 `games.json` 注册表文件，使用 Python 的 `importlib` 模块动态导入游戏代码，并将游戏注册到 GameManager。

### 1.2 设计目标

- **动态加载**：游戏模块可以在运行时加载，无需重启服务器
- **解耦合**：游戏开发与平台开发分离，游戏模块独立维护
- **可扩展**：新游戏只需添加到注册表即可被系统识别
- **热重载**：支持开发环境下的模块热重载

### 1.3 架构设计

```
┌─────────────────────────────────────────────────────────────┐
│                      GameLoader                              │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  games.json (注册表)                                  │  │
│  │  {                                                    │  │
│  │    "guess-number-pro": {                              │  │
│  │      "name": "猜数字 Pro",                            │  │
│  │      "module": "guess_number_pro",                    │  │
│  │      "config": {...}                                  │  │
│  │    }                                                  │  │
│  │  }                                                    │  │
│  └────────────────────────┬─────────────────────────────┘  │
│                           │                                  │
│                           ▼                                  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  动态导入 (importlib)                                 │  │
│  │  app.games.{module}                                   │  │
│  └────────────────────────┬─────────────────────────────┘  │
│                           │                                  │
│                           ▼                                  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  获取 game_factory 工厂函数                           │  │
│  │  def game_factory(game_id) -> GameInterface           │  │
│  └────────────────────────┬─────────────────────────────┘  │
│                           │                                  │
│                           ▼                                  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  注册到 GameManager                                   │  │
│  │  - register_game_factory()                            │  │
│  │  - register_config_format()                           │  │
│  │  - register_game_info()                               │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

---

## 二、加载流程

### 2.1 完整加载流程

```
启动服务器
    │
    ▼
┌─────────────────┐
│ 初始化 GameLoader │
│ (指定注册表路径)  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ load_registry() │
│ 解析 games.json │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ register_all_games() │
│ 注册所有游戏     │
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌────────┐ ┌────────┐
│ 游戏A   │ │ 游戏B   │
└────┬───┘ └────┬───┘
     │          │
     ▼          ▼
┌─────────────────────┐
│ load_game_module()  │
│ 动态导入模块         │
└────────┬────────────┘
         │
         ▼
┌─────────────────────┐
│ get_game_factory()  │
│ 获取工厂函数         │
└────────┬────────────┘
         │
         ▼
┌─────────────────────┐
│ register_game()     │
│ 注册到 GameManager  │
└─────────────────────┘
```

### 2.2 注册表格式

`games.json` 是游戏注册表文件，位于 `backend/app/games.json`：

```json
{
    "guess-number-pro": {
        "name": "猜数字 Pro Plus",
        "description": "双人的猜数字游戏，添加了新的机制。",
        "module": "guess_number_pro",
        "version": "0.1.0",
        "config": {
            "random_range": {
                "type": "group",
                "name": "随机范围",
                "description": "随机数的范围。",
                "values": {
                    "min": {
                        "type": "int",
                        "name": "最小值",
                        "description": "随机数的下限。",
                        "default": 1
                    },
                    "max": {
                        "type": "int",
                        "name": "最大值",
                        "description": "随机数的上限。",
                        "default": 100
                    }
                }
            }
        }
    }
}
```

### 2.3 游戏模块结构

游戏模块位于 `backend/app/games/{module_name}/`：

```
app/games/guess_number_pro/
├── __init__.py          # 模块初始化
├── game.py              # 游戏主类（实现 GameInterface）
├── state.py             # 游戏状态管理
├── actions.py           # 游戏动作处理
└── types.py             # 类型定义
```

### 2.4 工厂函数

每个游戏模块必须提供 `game_factory` 工厂函数：

```python
# app/games/guess_number_pro/__init__.py 或 game.py

from aiga_bricks import GameInterface

def game_factory(game_id: str) -> GameInterface:
    """
    游戏工厂函数
    
    Args:
        game_id: 游戏唯一ID
        
    Returns:
        GameInterface: 游戏实例
    """
    from .game import NumberGuessGame
    return NumberGuessGame(game_id)
```

---

## 三、核心类设计

### 3.1 GameRegistryEntry

注册表条目数据类，存储游戏的元数据信息：

```python
@dataclass
class GameRegistryEntry:
    """游戏注册表条目"""
    name: str                    # 游戏显示名称
    description: str             # 游戏描述
    module: str                  # Python模块名
    version: str                 # 游戏版本
    config: Optional[Dict[str, Any]] = None  # 配置结构定义
```

### 3.2 GameLoader

游戏加载器主类，提供完整的加载功能：

```python
class GameLoader:
    """游戏模块动态加载器"""
    
    def __init__(self, registry_path: Path):
        self.registry_path: Path = registry_path
        self._registry: Dict[str, GameRegistryEntry] = {}
        self._factories: Dict[str, Callable[[str], GameInterface]] = {}
        self._loaded_modules: Dict[str, ModuleType] = {}
```

**属性说明**：

| 属性 | 类型 | 说明 |
|------|------|------|
| `registry_path` | `Path` | games.json 文件路径 |
| `_registry` | `Dict[str, GameRegistryEntry]` | 注册表缓存 |
| `_factories` | `Dict[str, Callable]` | 工厂函数缓存 |
| `_loaded_modules` | `Dict[str, ModuleType]` | 已加载模块缓存 |

---

## 四、关键方法

### 4.1 加载注册表

```python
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
        except TypeError as e:
            logger.error(f"Invalid registry entry for {game_type}: {e}")
            continue
```

### 4.2 动态导入模块

```python
def load_game_module(self, game_type: str) -> Optional[ModuleType]:
    """
    动态加载游戏模块
    
    使用 importlib 导入 app.games.{module} 模块
    
    Args:
        game_type: 游戏类型唯一标识
        
    Returns:
        Optional[ModuleType]: 加载的模块，失败则返回None
    """
    # 检查缓存
    if game_type in self._loaded_modules:
        return self._loaded_modules[game_type]
    
    # 获取注册表条目
    entry = self._registry.get(game_type)
    if not entry:
        return None
    
    # 构建模块导入路径
    module_path = f"app.games.{entry.module}"
    
    try:
        module = importlib.import_module(module_path)
        self._loaded_modules[game_type] = module
        return module
    except ImportError as e:
        logger.error(f"Failed to load module {module_path}: {e}")
        return None
```

### 4.3 获取工厂函数

```python
def get_game_factory(
    self, 
    game_type: str
) -> Optional[Callable[[str], GameInterface]]:
    """
    获取游戏工厂函数
    
    从游戏模块中获取名为 'game_factory' 的工厂函数。
    
    Args:
        game_type: 游戏类型唯一标识
        
    Returns:
        Optional[Callable]: 工厂函数，失败则返回None
    """
    # 检查缓存
    if game_type in self._factories:
        return self._factories[game_type]
    
    # 加载模块
    module = self.load_game_module(game_type)
    if not module:
        return None
    
    # 获取工厂函数
    factory = getattr(module, 'game_factory', None)
    if not factory or not callable(factory):
        logger.error(f"Module for {game_type} has no 'game_factory' function")
        return None
    
    self._factories[game_type] = factory
    return factory
```

### 4.4 注册游戏

```python
def register_game(
    self, 
    game_type: str, 
    game_manager: GameManager
) -> bool:
    """
    注册单个游戏到 GameManager
    
    Args:
        game_type: 游戏类型唯一标识
        game_manager: 游戏管理器实例
        
    Returns:
        bool: 是否成功注册
    """
    # 获取注册表条目
    entry = self._registry.get(game_type)
    if not entry:
        return False
    
    # 注册游戏工厂
    factory = self.get_game_factory(game_type)
    if not factory:
        return False
    
    game_manager.register_game_factory(game_type, factory)
    
    # 注册配置格式（如果存在）
    if entry.config:
        game_manager.register_config_format(game_type, entry.config)
    
    # 注册游戏信息（元数据）
    game_info = {
        "name": entry.name,
        "description": entry.description,
        "version": entry.version,
        "config": entry.config if entry.config else {}
    }
    game_manager.register_game_info(game_type, game_info)
    
    return True
```

### 4.5 热重载

```python
def reload_game_module(self, game_type: str) -> bool:
    """
    重新加载游戏模块（用于开发热重载）
    
    Args:
        game_type: 游戏类型唯一标识
        
    Returns:
        bool: 是否成功重载
    """
    if game_type not in self._loaded_modules:
        return False
    
    module = self._loaded_modules[game_type]
    
    try:
        importlib.reload(module)
        # 清除缓存的工厂函数
        if game_type in self._factories:
            del self._factories[game_type]
        return True
    except Exception as e:
        logger.error(f"Failed to reload module {game_type}: {e}")
        return False
```

---

## 五、动态导入机制

### 5.1 Python 动态导入

GameLoader 使用 Python 的 `importlib` 模块实现动态导入：

```python
import importlib

# 动态导入模块
module = importlib.import_module("app.games.guess_number_pro")

# 重新加载模块（热重载）
importlib.reload(module)
```

### 5.2 导入路径构建

```
game_type: "guess-number-pro"
    ↓
entry.module: "guess_number_pro"
    ↓
module_path: "app.games.guess_number_pro"
    ↓
import_module() → 加载模块
```

### 5.3 缓存机制

```python
# 模块缓存 - 避免重复导入
self._loaded_modules: Dict[str, ModuleType] = {}

# 工厂缓存 - 避免重复查找
self._factories: Dict[str, Callable[[str], GameInterface]] = {}
```

---

## 六、游戏注册

### 6.1 注册到 GameManager

GameLoader 将游戏注册到 GameManager 的三个注册表：

| 注册表 | 方法 | 用途 |
|--------|------|------|
| 游戏工厂 | `register_game_factory()` | 创建游戏实例 |
| 配置格式 | `register_config_format()` | 向前端提供配置格式信息 |
| 游戏信息 | `register_game_info()` | 提供游戏元数据 |

### 6.2 注册流程

```python
# 1. 注册游戏工厂
game_manager.register_game_factory(game_type, factory)
# 创建游戏时：game = factory(game_id)

# 2. 注册配置格式（供前端使用）
game_manager.register_config_format(game_type, config_schema)
# 前端获取配置格式：用于渲染配置表单
# 注意：后端不验证配置数据，由游戏逻辑自行处理

# 3. 注册游戏信息
game_manager.register_game_info(game_type, game_info)
# 获取信息时：info = game_manager.get_game_info(game_type)
```

---

## 七、错误处理

### 7.1 常见错误

| 错误类型 | 原因 | 处理方式 |
|----------|------|----------|
| `FileNotFoundError` | games.json 不存在 | 启动时检查，记录错误 |
| `json.JSONDecodeError` | JSON 格式错误 | 跳过错误条目，继续加载 |
| `ImportError` | 模块导入失败 | 返回 None，记录错误 |
| `AttributeError` | 缺少 game_factory | 返回 None，记录错误 |

### 7.2 错误日志

```python
# 注册表解析错误
logger.error(f"Invalid registry entry for {game_type}: {e}")

# 模块导入错误
logger.error(f"Failed to load module {module_path} for {game_type}: {e}")

# 工厂函数错误
logger.error(f"Module for {game_type} has no 'game_factory' function")

# 注册错误
logger.error(f"Failed to register game factory {game_type}: {e}")
```

---

## 八、使用示例

### 8.1 基本使用

```python
from app.core.game_loader import GameLoader
from app.core.game_manager import GameManager
from app.core.config import settings

# 初始化加载器
loader = GameLoader(settings.GAMES_REGISTRY_PATH)

# 加载注册表
loader.load_registry()

# 创建 GameManager
game_manager = GameManager()

# 注册所有游戏
results = loader.register_all_games(game_manager)

# 检查注册结果
for game_type, success in results.items():
    print(f"{game_type}: {'✓' if success else '✗'}")
```

### 8.2 获取游戏信息

```python
# 获取单个游戏信息
info = loader.get_game_info("guess-number-pro")
print(info)
# {
#     "game_type": "guess-number-pro",
#     "name": "猜数字 Pro Plus",
#     "description": "...",
#     "version": "0.1.0",
#     "module": "guess_number_pro",
#     "config": {...},
#     "loaded": True,
#     "factory_available": True
# }

# 获取所有游戏信息
all_games = loader.get_all_games_info()
```

### 8.3 开发热重载

```python
# 开发环境下重新加载游戏模块
success = loader.reload_game_module("guess-number-pro")
if success:
    # 清除工厂缓存，下次获取时会重新加载
    print("模块已重载")
```

---

## 九、注意事项

### 9.1 模块路径

- 模块路径格式：`app.games.{module_name}`
- 模块名必须与 `games.json` 中的 `module` 字段一致
- 模块目录必须包含 `__init__.py` 文件

### 9.2 工厂函数要求

- 必须命名为 `game_factory`
- 必须接受 `game_id: str` 参数
- 必须返回 `GameInterface` 实例

### 9.3 配置格式

- 配置格式定义在 `games.json` 的 `config` 字段
- 支持嵌套的 `group` 类型
- 详细配置格式参见 [game-config.md](../../shared/game-config.md)

### 9.4 性能考虑

- 模块和工厂函数都有缓存，避免重复加载
- 热重载会清除缓存，下次访问时重新加载
- 注册表只在初始化时加载一次

---

## 十、相关文档

- [game-config.md](../../shared/game-config.md) - 游戏配置文件详解
- [game-session.md](game-session.md) - GameSession 系统
- [game_manager.py](../files-overview.md#game_managerpy) - 游戏管理器
- [game_loader.py](../files-overview.md#game_loaderpy) - 游戏加载器

---

*文档版本: 2026-04-05*
