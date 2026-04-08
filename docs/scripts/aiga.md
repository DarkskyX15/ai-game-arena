# aiga.py - 游戏模块管理工具

> 用于安装、卸载和管理游戏模块到后端系统

---

## 概述

`aiga.py` 是 AIGA 平台的游戏模块管理工具，负责将游戏模块安装到后端系统。它处理游戏包的元数据读取、文件复制、哈希重命名和注册表更新等任务。

## 功能特性

- **安装游戏模块** - 从游戏包目录安装游戏
- **卸载游戏模块** - 从系统中移除已安装的游戏
- **列出已安装游戏** - 查看所有已安装的游戏列表
- **文件哈希处理** - 自动计算文件哈希并生成 manifest
- **注册表管理** - 维护 `games.json` 注册表

---

## 使用方法

### 基本用法

```bash
cd backend
python scripts/aiga.py <command> [options]
```

### 命令列表

| 命令 | 说明 | 用法 |
|------|------|------|
| `install` | 安装游戏模块 | `aiga.py install <package_path>` |
| `uninstall` | 卸载游戏模块 | `aiga.py uninstall <game_type>` |
| `list` | 列出已安装游戏 | `aiga.py list` |

---

## 安装游戏

### 命令格式

```bash
python scripts/aiga.py install <package_path> [options]
```

### 参数说明

| 参数 | 说明 | 必需 |
|------|------|------|
| `package_path` | 游戏包目录路径 | 是 |

### 选项

| 选项 | 说明 | 默认值 |
|------|------|--------|
| `-v, --verbose` | 启用详细输出 | 否 |
| `--backend-dir` | 后端游戏目录 | `app/games` |
| `--static-dir` | 静态文件目录 | `app/static` |
| `--registry` | 注册表文件路径 | `app/games.json` |

### 安装流程

1. **读取 game.json** - 验证并解析游戏包元数据
2. **复制后端文件** - 将后端文件复制到 `app/games/{module}/`
3. **处理客户端文件** - 计算哈希并重命名，复制到静态目录
4. **生成 manifest** - 创建 `{game_type}.json` manifest 文件
5. **更新注册表** - 将游戏信息添加到 `games.json`

### 示例

```bash
# 安装游戏模块
python scripts/aiga.py install ../game-modules/guess_number

# 详细输出
python scripts/aiga.py install ../game-modules/guess_number -v

# 指定自定义目录
python scripts/aiga.py install ../game-modules/guess_number \
    --backend-dir custom/games \
    --registry custom/games.json
```

---

## 卸载游戏

### 命令格式

```bash
python scripts/aiga.py uninstall <game_type> [options]
```

### 参数说明

| 参数 | 说明 | 必需 |
|------|------|------|
| `game_type` | 游戏类型标识符 | 是 |

### 卸载流程

1. **从注册表移除** - 删除 `games.json` 中的游戏条目
2. **删除静态文件** - 根据 manifest 删除哈希文件
3. **删除 manifest** - 移除 `{game_type}.json` 文件
4. **删除后端文件** - 删除 `app/games/{module}/` 目录

### 示例

```bash
# 卸载游戏
python scripts/aiga.py uninstall guess-number

# 详细输出
python scripts/aiga.py uninstall guess-number -v
```

---

## 列出已安装游戏

### 命令格式

```bash
python scripts/aiga.py list [options]
```

### 输出格式

```
Installed games (3 total):

Type                 Name                      Version    Module
--------------------------------------------------------------------------------
guess-number         猜数字游戏                1.0.0      guess_number
tic-tac-toe          井字棋                    1.0.0      tic_tac_toe
buckshot-roulette    恶魔轮盘                  0.1.0      buckshot_roulette
```

### 示例

```bash
# 列出所有游戏
python scripts/aiga.py list
```

---

## 核心类

### GameInstaller

游戏安装器主类，负责所有安装/卸载操作。

```python
class GameInstaller:
    def __init__(
        self,
        registry_path: Path,        # games.json 路径
        backend_dir: Path,          # 后端模块目录
        static_files_dir: Path,     # 静态文件目录
        manifest_dir: Path          # manifest 目录
    )
```

#### 主要方法

| 方法 | 说明 |
|------|------|
| `install(package_path)` | 安装游戏模块 |
| `uninstall(game_type)` | 卸载游戏模块 |
| `list_games()` | 列出已安装游戏 |
| `_load_registry()` | 加载注册表 |
| `_save_registry(registry)` | 保存注册表 |
| `_copy_backend_files(...)` | 复制后端文件 |
| `_process_client_files(...)` | 处理客户端文件 |
| `_generate_manifest(...)` | 生成 manifest |
| `_update_registry(...)` | 更新注册表 |

---

## 文件处理

### 后端文件

- **源位置**: 游戏包目录
- **目标位置**: `app/games/{module_name}/`
- **处理方式**: 保留目录结构直接复制

### 客户端文件

- **源位置**: 游戏包目录
- **目标位置**: `app/static/files/`
- **处理方式**:
  1. 从 `game.json` 读取 `path`、`type`、`prefix`
  2. 计算 SHA256 哈希
  3. 生成哈希文件名（前16位哈希 + 扩展名）
  4. 从 `path` 中移除 `prefix` 得到 `real_path`
  5. 获取文件大小（字节）
  6. 复制到静态目录
  7. 在 manifest 中记录映射关系（包含 `real_path` 和 `size`）

### 哈希计算

```python
def calculate_hash(file_path: Path) -> str:
    """计算文件的 SHA256 哈希"""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hasher.update(chunk)
    return f"sha256:{hasher.hexdigest()}"
```

---

## 数据文件

### games.json

注册表文件，记录所有已安装游戏的基本信息。

```json
{
    "guess-number": {
        "name": "猜数字游戏",
        "description": "经典猜数字游戏",
        "module": "guess_number",
        "version": "1.0.0",
        "config": {
            "max_attempts": {
                "type": "int",
                "name": "最大尝试次数",
                "default": 10
            }
        }
    }
}
```

### {game_type}.json (manifest)

每个游戏的 manifest 文件，记录客户端文件信息。

```json
{
    "game_type": "guess-number",
    "version": "1.0.0",
    "generated_at": "2026-04-06T10:30:00Z",
    "files": [
        {
            "type": "renderer",
            "hash_name": "a1b2c3d4e5f67890.py",
            "real_path": "renderer.py",
            "hash": "sha256:abcdef123456...",
            "size": 1024
        }
    ]
}
```

**说明**：
- `version`: 游戏版本号（字符串），从 `game.json` 复制
- `real_path`: 文件的相对路径，支持多级目录（如 `"utils/helpers.py"`）
- `size`: 文件大小（字节），用于客户端下载进度显示

---

## 错误处理

### 常见错误

| 错误 | 说明 | 解决方案 |
|------|------|---------|
| `Missing game.json` | 游戏包缺少配置文件 | 确保游戏包包含有效的 game.json |
| `Invalid game.json` | 配置文件格式错误 | 检查 JSON 格式和必填字段 |
| `Game not found` | 卸载时游戏未安装 | 使用 `list` 命令确认游戏类型 |
| `File not found` | 引用的文件不存在 | 检查 game.json 中的文件路径 |

### InstallResult

安装/卸载操作返回的结果对象。

```python
@dataclass
class InstallResult:
    success: bool              # 是否成功
    game_type: Optional[str]   # 游戏类型
    error: Optional[str]       # 错误信息
```

---

## 环境要求

- Python 3.8+
- 后端依赖已安装
- 对目标目录有写权限

---

## 相关文档

- [game-config.md](../shared/game-config.md) - 游戏配置文件格式
- [game-loader.md](../backend/systems/game-loader.md) - 游戏模块加载系统

---

*文档版本: 2026-04-06*
