# File Manifest 格式规范

> 游戏模块客户端文件清单格式定义

---

## 概述

File Manifest 是 AIGA 平台用于描述游戏模块客户端文件清单的 JSON 文件。它在游戏安装时由 `aiga.py` 工具自动生成，用于记录客户端文件的哈希值、类型和映射关系，支持客户端文件的版本管理和缓存验证。

---

## 文件位置

Manifest 文件存储在后端静态文件目录中：

```
backend/app/static/manifest/{game_type}.json
```

其中 `{game_type}` 为游戏的类型标识符，对应 `game.json` 中的 `type` 字段。

---

## 文件格式

### 完整结构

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
            "hash": "sha256:abcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890"
        }
    ]
}
```

### 字段说明

#### 根级字段

| 字段 | 类型 | 必需 | 说明 |
|------|------|------|------|
| `game_type` | string | 是 | 游戏类型标识符，与 `game.json` 中的 `type` 一致 |
| `version` | string | 是 | 游戏版本号，从 `game.json` 复制，用于客户端缓存更新判断 |
| `generated_at` | string | 是 | 生成时间，ISO 8601 格式（UTC） |
| `files` | array | 是 | 文件条目列表 |

#### 文件条目字段

| 字段 | 类型 | 必需 | 说明 |
|------|------|------|------|
| `type` | string | 是 | 文件类型，如 `renderer`、`visualizer` 等 |
| `hash_name` | string | 是 | 哈希文件名（用于 URL 访问） |
| `real_path` | string | 是 | 文件的相对路径（支持多级目录） |
| `hash` | string | 是 | 文件哈希值，格式为 `sha256:xxxxx` |
| `size` | integer | 是 | 文件大小（字节） |

---

## 字段详解

### game_type

游戏的唯一类型标识符，由游戏开发者在 `game.json` 中定义。

**规则**：
- 使用小写字母、数字和连字符
- 全局唯一，不可重复
- 示例：`guess-number`、`tic-tac-toe`、`buckshot-roulette`

### version

游戏版本号，直接从 `game.json` 的 `version` 字段复制。

**用途**：
- 客户端缓存更新判断的首要字段
- 当服务器版本与客户端缓存版本不一致时，客户端会重新下载所有文件

**示例**：`"1.0.0"`、`"2.1.3-beta"`

**注意**：版本号为字符串类型，使用完全相等比较（`!=`），不支持语义化版本比较。

### generated_at

Manifest 文件的生成时间戳，使用 ISO 8601 格式（UTC 时区）。

**格式**：`YYYY-MM-DDTHH:mm:ssZ`

**示例**：`2026-04-06T10:30:00Z`

### files

客户端文件条目数组，每个条目描述一个客户端文件。

#### type

文件的类型标识，由 `game.json` 中的 `files.client` 数组指定。

**常见类型**：

| 类型 | 说明 | 使用场景 |
|------|------|---------|
| `renderer` | 渲染器文件 | Python 客户端渲染游戏状态 |
| `visualizer` | 可视化文件 | 前端可视化游戏状态 |

**注意**：类型值由游戏配置文件定义，系统不限制具体取值。

#### hash_name

经过哈希处理后的文件名，用于静态文件服务的 URL 访问。

**生成规则**：
1. 计算文件的 SHA256 哈希值
2. 取哈希值的前 16 位字符
3. 追加原始文件的扩展名

**示例**：
- 原始文件：`renderer.py`
- 哈希值：`sha256:a1b2c3d4e5f67890...`
- 哈希文件名：`a1b2c3d4e5f67890.py`

#### real_path

文件的相对路径，用于客户端下载后重建目录结构。

**生成规则**：
1. 从 `game.json` 中的 `path` 字段读取完整路径
2. 移除 `prefix` 字段指定的前缀
3. 得到相对于游戏模块根目录的相对路径

**示例**：
- `game.json` 配置：`{"path": "files/renderer.py", "prefix": "files/", "type": "renderer"}`
- 生成的 `real_path`：`"renderer.py"`

**多级目录示例**：
- `game.json` 配置：`{"path": "files/utils/helpers.py", "prefix": "files/", "type": "renderer"}`
- 生成的 `real_path`：`"utils/helpers.py"`

客户端根据 `real_path` 创建相应的子目录结构。

#### hash

文件的完整 SHA256 哈希值，用于完整性验证和缓存控制。

**格式**：`sha256:` + 64 位十六进制字符串

**示例**：`sha256:a1b2c3d4e5f67890abcdef1234567890abcdef1234567890abcdef1234567890`

#### size

文件大小，以字节为单位。

**用途**：
- 客户端显示下载进度
- 预估下载时间
- 验证文件完整性（辅助）

**示例**：`1024`、`2048`

---

## 完整示例

### 单文件示例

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
            "hash": "sha256:abcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890",
            "size": 1024
        }
    ]
}
```

### 多文件示例

```json
{
    "game_type": "tic-tac-toe",
    "version": "1.0.0",
    "generated_at": "2026-04-06T11:00:00Z",
    "files": [
        {
            "type": "renderer",
            "hash_name": "b2c3d4e5f6a78901.py",
            "real_path": "renderer.py",
            "hash": "sha256:b2c3d4e5f6a78901b2c3d4e5f6a78901b2c3d4e5f6a78901b2c3d4e5f6a78901",
            "size": 2048
        },
        {
            "type": "visualizer",
            "hash_name": "c3d4e5f6a7b89012.js",
            "real_path": "visualizer.js",
            "hash": "sha256:c3d4e5f6a7b89012c3d4e5f6a7b89012c3d4e5f6a7b89012c3d4e5f6a7b89012",
            "size": 4096
        }
    ]
}
```

### 多级目录示例

```json
{
    "game_type": "complex-game",
    "version": "2.0.0",
    "generated_at": "2026-04-06T12:00:00Z",
    "files": [
        {
            "type": "renderer",
            "hash_name": "d4e5f6a7b8c90123.py",
            "real_path": "__init__.py",
            "hash": "sha256:d4e5f6a7b8c90123d4e5f6a7b8c90123d4e5f6a7b8c90123d4e5f6a7b8c90123",
            "size": 512
        },
        {
            "type": "renderer",
            "hash_name": "e5f6a7b8c9d01234.py",
            "real_path": "renderer.py",
            "hash": "sha256:e5f6a7b8c9d01234e5f6a7b8c9d01234e5f6a7b8c9d01234e5f6a7b8c9d01234",
            "size": 2048
        },
        {
            "type": "renderer",
            "hash_name": "f6a7b8c9d0e12345.py",
            "real_path": "utils/helpers.py",
            "hash": "sha256:f6a7b8c9d0e12345f6a7b8c9d0e12345f6a7b8c9d0e12345f6a7b8c9d0e12345",
            "size": 1024
        }
    ]
}
```

---

## 生成流程

Manifest 文件在游戏安装时由 `aiga.py` 工具自动生成：

```
┌─────────────────┐
│ 读取 game.json  │
└────────┬────────┘
         ▼
┌─────────────────┐
│ 遍历 client 文件 │ ← 读取 path, type, prefix
└────────┬────────┘
         ▼
┌─────────────────┐
│ 计算 SHA256 哈希 │
└────────┬────────┘
         ▼
┌─────────────────┐
│ 生成 hash_name  │ ← 前16位哈希 + 扩展名
└────────┬────────┘
         ▼
┌─────────────────┐
│ 生成 real_path  │ ← path 移除 prefix
└────────┬────────┘
         ▼
┌─────────────────┐
│ 复制到静态目录  │ ← app/static/files/
└────────┬────────┘
         ▼
┌─────────────────┐
│ 生成 manifest   │ ← app/static/manifest/{game_type}.json
└─────────────────┘
```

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

### 哈希文件名生成

```python
def get_hash_name(file_path: Path, full_hash: str) -> str:
    """生成哈希文件名"""
    hash_value = full_hash.split(":")[1]
    return f"{hash_value[:16]}{file_path.suffix}"
```

---

## 使用场景

### 1. 客户端文件下载

Python 客户端通过 manifest 获取 renderer 文件的哈希名，构造下载 URL：

```
GET /static/files/{hash_name}
```

### 2. 缓存验证

客户端可以使用 `hash` 字段验证下载文件的完整性：

```python
import hashlib

def verify_file(file_path: str, expected_hash: str) -> bool:
    """验证文件哈希"""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hasher.update(chunk)
    actual_hash = f"sha256:{hasher.hexdigest()}"
    return actual_hash == expected_hash
```

### 3. 版本管理

当游戏更新时，文件内容变化导致哈希值变化，manifest 随之更新，客户端可以检测到变化并重新下载。

---

## 相关文档

- [game-config.md](./game-config.md) - 游戏配置文件格式
- [CLI 工具详情](../../game-module/cli/install.md) - 游戏模块管理工具
- [file-management.md](../client/systems/file-management.md) - 客户端文件管理系统

---

*文档版本: 2026-04-06*
