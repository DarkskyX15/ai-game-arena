# 游戏模块系统设计文档

## 概述

本文档描述了后端游戏模块的动态加载和安装系统的重新设计方案。

## 设计目标

1. **解耦**：游戏模块与后端核心代码完全解耦
2. **动态加载**：支持运行时动态加载和卸载游戏模块
3. **统一注册**：使用 `games.json` 作为游戏注册中心
4. **分离部署**：客户端文件和服务器逻辑分离管理

## 系统架构

### 1. 注册表设计 (`games.json`)

```json
{
    "buckshot": {
        "name": "Buckshot",
        "description": "A game where players shoot at each other with bullets",
        "module": "buckshot",
        "version": "1.0.0",
        "config": {
            "value": {
                "type": "float",
                "name": "Value",
                "description": "The value of the game",
                "default": 0.0
            }
        }
    },
    "test-game": {
        "name": "Test Game",
        "description": "A test game for development",
        "module": "test_game",
        "version": "1.0.0",
        "config": { ... }
    }
}
```

**字段说明：**
- **键名**：游戏类型唯一标识 (game_type)
- **name**：游戏显示名称
- **description**：游戏描述
- **module**：服务器逻辑模块名，对应导入路径 `app.games.{module}`
- **version**：游戏版本
- **config**：游戏配置结构定义（用于前端可视化）

### 2. 游戏模块元数据 (`game.json`)

每个游戏模块包含 `game.json`：

```json
{
    "type": "test-game",
    "name": "Test Game",
    "description": "A test game for development",
    "module": "test_game",
    "version": "1.0.0",
    "extra": {
        "author": "Darksky",
        "email": "darksky@example.com"
    },
    "config": {
        "group": {
            "type": "group",
            "name": "Example Group",
            "variables": { ... }
        }
    },
    "files": {
        "client": [
            {"path": "files/renderer.py", "type": "renderer"}
        ],
        "backend": [
            "__init__.py",
            "actions.py",
            "game.py",
            "state.py",
            "types.py",
            "utils/helpers.py"
        ]
    }
}
```

**字段说明：**
- **type**：游戏类型唯一标识
- **name/description/module/version**：与 `games.json` 对应
- **extra**：附加信息（后端不使用）
- **config**：配置结构定义
- **files.client**：客户端文件列表，每项包含 `path`（路径）和 `type`（类型）
- **files.backend**：服务器逻辑文件路径列表（支持子目录）

**files.backend 格式：**
```json
[
    "__init__.py",
    "game.py",
    "utils/helpers.py",      // 将安装到 app/games/{module}/utils/helpers.py
    "core/engine.py"         // 将安装到 app/games/{module}/core/engine.py
]
```

**files.client 格式：**
```json
[
    {"path": "files/renderer.py", "type": "renderer"},
    {"path": "viz/visualizer.js", "type": "visualizer_js"}
]
```

### 3. 目录结构

```
backend/
├── games.json                    # 游戏注册表
├── app/
│   ├── games/                    # 服务器逻辑模块
│   │   ├── buckshot/            # buckshot游戏模块 (module名)
│   │   │   ├── __init__.py
│   │   │   ├── game.py
│   │   │   └── ...
│   │   └── test_game/           # test_game游戏模块 (module名)
│   │       ├── __init__.py
│   │       ├── game.py
│   │       └── ...
│   └── static/
│       ├── files/               # 客户端文件（哈希命名）
│       │   ├── 7ee4d852f14c3c0b.py
│       │   └── ...
│       └── manifest/            # 游戏manifest (使用game_type作为文件名)
│           ├── buckshot.json    # game_type = "buckshot"
│           └── test-game.json   # game_type = "test-game"
└── scripts/
    └── install_game.py          # 游戏安装工具
```

**重要区分：**
- **game_type**: 游戏的唯一标识，用于 manifest 文件名（如 `test-game`）
- **module**: Python 模块名，用于导入路径（如 `test_game`）
- manifest 文件命名规则：`{game_type}.json`

## 核心组件设计

### 1. 游戏加载器 (GameLoader)

负责从 `games.json` 动态加载游戏模块。

```python
class GameLoader:
    """游戏模块动态加载器"""
    
    def __init__(self, registry_path: Path):
        self.registry_path = registry_path
        self._registry: Dict[str, GameRegistryEntry] = {}
        self._factories: Dict[str, Callable] = {}
    
    def load_registry(self) -> None:
        """加载 games.json 注册表"""
        with open(self.registry_path, 'r') as f:
            data = json.load(f)
        self._registry = {
            game_type: GameRegistryEntry(**entry)
            for game_type, entry in data.items()
        }
    
    def load_game_module(self, game_type: str) -> Optional[ModuleType]:
        """动态加载游戏模块"""
        if game_type not in self._registry:
            return None
        
        entry = self._registry[game_type]
        module_path = f"app.games.{entry.module}"
        
        try:
            module = importlib.import_module(module_path)
            return module
        except ImportError as e:
            logger.error(f"Failed to load module {module_path}: {e}")
            return None
    
    def get_game_factory(self, game_type: str) -> Optional[Callable]:
        """获取游戏工厂函数"""
        if game_type in self._factories:
            return self._factories[game_type]
        
        module = self.load_game_module(game_type)
        if not module:
            return None
        
        factory = getattr(module, 'game_factory', None)
        if not factory:
            logger.error(f"Module {module.__name__} has no game_factory")
            return None
        
        self._factories[game_type] = factory
        return factory
    
    def register_all_games(self, game_manager: GameManager) -> None:
        """注册所有游戏到 GameManager"""
        for game_type in self._registry:
            factory = self.get_game_factory(game_type)
            if factory:
                game_manager.register_game_factory(game_type, factory)
                logger.info(f"Registered game factory: {game_type}")
```

### 2. 游戏注册表条目 (GameRegistryEntry)

```python
@dataclass
class GameRegistryEntry:
    """游戏注册表条目"""
    name: str
    description: str
    module: str
    version: str
    config: Optional[Dict[str, Any]] = None
```

### 3. 游戏模块接口

每个游戏模块必须提供 `game_factory` 工厂函数：

```python
# app/games/test_game/__init__.py
from .game import NumberGuessGame

def game_factory(game_id: str) -> GameInterface:
    """
    游戏工厂函数
    
    Args:
        game_id: 游戏唯一ID
        
    Returns:
        GameInterface: 游戏实例
        
    Note:
        配置通过 GameInterface.setup(config) 方法在创建后应用
    """
    return NumberGuessGame(game_id)
```

## 安装工具设计

### 安装流程

```python
class GameInstaller:
    """游戏模块安装器"""
    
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
    
    def install(self, game_package_path: Path) -> InstallResult:
        """
        安装游戏模块
        
        流程：
        1. 读取 game.json 验证元数据
        2. 复制后端文件到 app/games/{game_type}/
        3. 处理客户端文件（哈希重命名）
        4. 生成 manifest
        5. 更新 games.json
        """
        # 1. 读取 game.json
        game_json_path = game_package_path / "game.json"
        if not game_json_path.exists():
            return InstallResult(success=False, error="Missing game.json")
        
        with open(game_json_path, 'r') as f:
            metadata = json.load(f)
        
        game_type = metadata['type']
        
        # 2. 复制后端文件（保留目录结构）
        backend_files = metadata['files']['backend']
        target_backend_dir = self.backend_dir / module_name
        target_backend_dir.mkdir(parents=True, exist_ok=True)

        for file_path in backend_files:
            src = game_package_path / file_path
            dst = target_backend_dir / Path(file_path)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        
        # 3. 处理客户端文件
        client_files = metadata['files']['client']
        manifest_files = []

        for file_entry in client_files:
            # 新的格式：{"path": "files/renderer.py", "type": "renderer"}
            file_path = file_entry['path']
            file_type = file_entry['type']

            src = game_package_path / file_path
            file_hash = calculate_hash(src)
            hash_name = get_hash_name(src, file_hash)
            dst = self.static_files_dir / hash_name

            if not dst.exists():
                shutil.copy2(src, dst)

            # 直接使用 game.json 中指定的类型
            manifest_files.append({
                "type": file_type,
                "hash_name": hash_name,
                "real_name": src.name,
                "hash": file_hash
            })
        
        # 4. 生成 manifest
        manifest = {
            "game_type": game_type,
            "version": 1,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "files": manifest_files
        }
        
        manifest_path = self.manifest_dir / f"{game_type}.json"
        with open(manifest_path, 'w') as f:
            json.dump(manifest, f, indent=2)
        
        # 5. 更新 games.json
        registry = self._load_registry()
        registry[game_type] = {
            "name": metadata['name'],
            "description": metadata['description'],
            "module": metadata['module'],
            "version": metadata['version'],
            "config": metadata.get('config', {})
        }
        self._save_registry(registry)
        
        return InstallResult(success=True, game_type=game_type)
```

## 执行计划

### Phase 1: 核心组件开发

#### 1.1 创建 GameLoader 类
**文件**: `app/core/game_loader.py`
**任务**:
- 实现 `GameLoader` 类
- 实现 `load_registry()` 方法
- 实现 `load_game_module()` 方法（使用 importlib）
- 实现 `get_game_factory()` 方法
- 实现 `register_all_games()` 方法

#### 1.2 创建 GameRegistryEntry 数据类
**文件**: `app/core/game_loader.py`（同一文件）
**任务**:
- 定义 `GameRegistryEntry` dataclass
- 添加字段验证

#### 1.3 更新 GameManager
**文件**: `app/core/game_manager.py`
**任务**:
- 确保 `register_game_factory` 接口兼容
- （可选）添加动态卸载支持

### Phase 2: 修改后端启动流程

#### 2.1 修改 main.py
**文件**: `backend/main.py`
**任务**:
- 移除硬编码的游戏导入
- 添加 GameLoader 初始化和使用
- 替换现有注册逻辑

**修改前**:
```python
# 3. 注册游戏工厂
from app.games.buckshot import BuckshotGame
game_manager.register_game_factory("buckshot", BuckshotGame)
logger.info("Registered game factory: buckshot")

# 注册 test_game
from app.games.test_game import NumberGuessGame
game_manager.register_game_factory("test_game", NumberGuessGame)
logger.info("Registered game factory: test_game")
```

**修改后**:
```python
# 3. 注册游戏工厂
# 3.1 注册 buckshot（保持原有方式）
from app.games.buckshot import BuckshotGame
game_manager.register_game_factory("buckshot", BuckshotGame)
logger.info("Registered game factory: buckshot")

# 3.2 使用 GameLoader 动态加载 test_game
from app.core.game_loader import GameLoader

game_loader = GameLoader(settings.games_registry_path)
game_loader.load_registry()
# 仅加载 test-game（后续可扩展为加载所有非硬编码游戏）
test_game_factory = game_loader.get_game_factory("test-game")
if test_game_factory:
    game_manager.register_game_factory("test-game", test_game_factory)
    logger.info("Registered game factory: test-game via GameLoader")
```

### Phase 3: 游戏模块适配

#### 3.1 更新 test_game 模块
**文件**: `app/games/test_game/__init__.py`
**任务**:
- 添加 `game_factory` 函数
- 保持向后兼容的导出

> **注意**: buckshot 模块暂时不更新，保持现有注册方式

### Phase 4: 安装工具开发

#### 4.1 创建 GameInstaller 类
**文件**: `scripts/install_game.py`
**任务**:
- 实现 `GameInstaller` 类
- 实现 `install()` 方法
- 实现文件复制和哈希重命名
- 实现 manifest 生成
- 实现 games.json 更新

#### 4.2 添加 CLI 接口
**文件**: `scripts/install_game.py`
**任务**:
- 添加命令行参数解析
- 支持指定游戏包路径
- 添加安装结果输出

**使用示例**:
```bash
python scripts/install_game.py /path/to/test_game_package
```

### Phase 5: 配置和部署

#### 5.1 更新配置
**文件**: `app/core/config.py`
**任务**:
- 添加 `games_registry_path` 配置项
- 添加 `games_backend_dir` 配置项

#### 5.2 创建初始 games.json
**文件**: `backend/games.json`
**任务**:
- 添加 buckshot 游戏注册
- 添加 test_game 游戏注册

#### 5.3 验证安装工具
**任务**:
- 测试安装 test_game 包
- 验证文件复制正确
- 验证 manifest 生成正确
- 验证 games.json 更新正确

## 文件变更清单

### 新增文件
1. `app/core/game_loader.py` - 游戏加载器
2. `scripts/install_game.py` - 游戏安装工具

### 修改文件
1. `main.py` - 修改游戏注册逻辑（仅 test_game 使用动态加载）
2. `app/core/config.py` - 添加配置项
3. `app/games/test_game/__init__.py` - 添加 game_factory

### 数据文件
1. `games.json` - 游戏注册表（需要创建）

## 风险与缓解措施

| 风险 | 可能性 | 影响 | 缓解措施 |
|------|--------|------|----------|
| 动态加载失败 | 中 | 高 | 添加详细的错误日志和回退机制 |
| 模块版本不兼容 | 中 | 高 | 添加版本检查和兼容性验证 |
| 恶意模块 | 低 | 高 | 添加模块签名验证（未来） |
| 并发读写 games.json | 中 | 中 | 使用文件锁或数据库替代 |
| 文件复制失败 | 低 | 中 | 添加原子操作和回滚机制 |

## 时间估算

| Phase | 预计时间 | 复杂度 |
|-------|---------|--------|
| Phase 1: 核心组件 | 2-3 小时 | 中 |
| Phase 2: 启动流程 | 1 小时 | 低 |
| Phase 3: 模块适配 | 1 小时 | 低 |
| Phase 4: 安装工具 | 3-4 小时 | 中 |
| Phase 5: 配置部署 | 1-2 小时 | 低 |
| **总计** | **8-11 小时** | - |

## 后续扩展

1. **模块热重载**：支持运行时重新加载游戏模块
2. **版本管理**：支持游戏模块的多版本共存
3. **依赖管理**：处理游戏模块之间的依赖关系
4. **安全验证**：添加模块签名和完整性验证
5. **Web UI**：提供图形化的游戏管理界面
