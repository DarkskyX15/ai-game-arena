# aiga CLI - 游戏模块管理工具

> 集成于 `aiga_bricks` 包，提供统一的游戏模块管理命令行接口

---

## 概述

`aiga` 是 AIGA 平台的统一命令行工具，整合了游戏模块管理、DevServer 开发服务器和项目模板创建等功能。它取代了旧版 `backend/scripts/aiga.py`，将功能拆分到 `aiga_bricks` 包的 `install/`、`scripts/` 和 `devtools/` 子包中，实现了代码复用和职责分离。

## 功能特性

- **安装游戏模块** — 从游戏包目录安装游戏（读取 game.json、复制文件、计算哈希、更新注册表）
- **卸载游戏模块** — 从系统中移除已安装的游戏
- **列出已安装游戏** — 查看所有已安装的游戏列表
- **DevServer 调试** — 启动开发服务器调试游戏模块
- **模板创建** — 快速生成游戏模块和 Vue 前端项目脚手架
- **管理员管理** — 创建首个管理员账号

---

## 使用方法

### 基本用法

```bash
# 通过 aiga_bricks 包直接运行
python -m aiga_bricks.cli <command> [options]

# 或通过已安装的 aiga 命令（推荐）
aiga <command> [options]
```

### 命令列表

| 命令 | 说明 | 用法 |
|------|------|------|
| `install` | 安装游戏模块 | `aiga install <package_path>` |
| `uninstall` | 卸载游戏模块 | `aiga uninstall <game_type>` |
| `list` | 列出已安装游戏 | `aiga list` |
| `run` | 启动 DevServer | `aiga run <game_path>` |
| `create-module` | 创建游戏模块 | `aiga create-module <name>` |
| `create-vue` | 创建 Vue 项目 | `aiga create-vue <name>` |
| `new-admin` | 创建管理员 | `aiga new-admin` |

---

## 安装游戏

### 命令格式

```bash
aiga install <package_path> [options]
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

1. **读取 game.json** — 通过 `install.config.load_game_config()` 验证并解析元数据
2. **验证配置** — 通过 `install.config.validate_game_config()` 检查必要字段
3. **复制后端文件** — 通过 `install.files.copy_backend_files()` 复制到 `app/games/{module}/`
4. **处理客户端文件** — 通过 `install.files.hash_client_files()` 计算 SHA256 哈希并复制
5. **生成 manifest** — 通过 `install.registry.generate_manifest()` 创建 `{game_type}.json`
6. **更新注册表** — 通过 `install.registry.Registry.add()` 更新 `games.json`

### 示例

```bash
# 安装游戏模块
aiga install ../game-modules/guess_number

# 详细输出
aiga install ../game-modules/guess_number -v

# 指定自定义目录
aiga install ../game-modules/guess_number \
    --backend-dir custom/games \
    --registry custom/games.json
```

---

## 卸载游戏

### 命令格式

```bash
aiga uninstall <game_type> [options]
```

### 参数说明

| 参数 | 说明 | 必需 |
|------|------|------|
| `game_type` | 游戏类型标识符 | 是 |

### 卸载流程

1. **从注册表移除** — 通过 `install.registry.Registry.remove()` 删除 `games.json` 条目
2. **删除静态文件** — 通过 `install.files.remove_client_files()` 根据 manifest 删除哈希文件
3. **删除 manifest** — 通过 `install.registry.remove_manifest()` 移除 `{game_type}.json`
4. **删除后端文件** — 通过 `install.files.remove_backend_files()` 删除 `app/games/{module}/` 目录

### 示例

```bash
# 卸载游戏
aiga uninstall guess-number

# 详细输出
aiga uninstall guess-number -v
```

---

## 列出已安装游戏

### 命令格式

```bash
aiga list [options]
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

---

## 底层架构

### 核心子包

| 子包 | 模块 | 功能 |
|------|------|------|
| `install/` | `config.py` | game.json 加载、验证、元数据提取 |
| `install/` | `files.py` | 文件条目处理、哈希重命名、复制、删除 |
| `install/` | `hash.py` | SHA256 计算、短哈希、哈希文件名生成 |
| `install/` | `registry.py` | 注册表管理（Registry）、Manifest 管理 |
| `devtools/` | `server.py` | DevServer FastAPI 应用 |
| `scripts/` | `manage.py` | install/list/uninstall 命令实现 |
| `scripts/` | `run_dev.py` | run 命令实现 |

### install 子包 API

```python
from aiga_bricks.install import (
    # 配置
    load_game_config,           # 加载 game.json
    validate_game_config,       # 验证配置
    get_backend_files,          # 获取后端文件列表
    get_client_files,           # 获取客户端文件列表
    extract_game_metadata,      # 提取元数据 (GameMeta)
    
    # 哈希
    calculate_sha256,           # 计算文件 SHA256
    generate_hash_name,         # 生成哈希文件名
    
    # 文件
    process_client_files,       # 处理客户端文件配置
    hash_client_files,          # 计算哈希并复制到静态目录
    copy_backend_files,         # 复制后端文件
    remove_client_files,        # 删除静态文件
    remove_backend_files,       # 删除后端目录
    
    # 注册表
    Registry,                   # 游戏注册表类
    Manifest,                   # Manifest 数据类
    generate_manifest,          # 生成 Manifest
    write_manifest,             # 写入 Manifest
    read_manifest,              # 读取 Manifest
    remove_manifest,            # 删除 Manifest
)
```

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

---

## 与旧版的差异

| 对比项 | 旧版 (backend/scripts/aiga.py) | 新版 (aiga_bricks) |
|--------|-------------------------------|-------------------|
| **位置** | `backend/scripts/aiga.py` | `aiga_bricks/cli.py` + `install/` + `scripts/` |
| **代码量** | ~650 行 | ~280 行（减少 57%） |
| **文件操作** | 硬编码在类方法中 | 拆分到 `install/files.py` |
| **哈希计算** | 内联实现 | 拆分到 `install/hash.py` |
| **注册表管理** | 私有方法 | `install/registry.Registry` 数据类 |
| **配置解析** | 内联读取 | `install/config.py` 标准化函数 |
| **卸载能力** | 不完整 | 完整卸载，自动清理所有残留文件 |
| **复用性** | 仅 aiga.py 使用 | 可被 DevServer 和其他工具复用 |

---

*文档版本: 2026-04-25*
