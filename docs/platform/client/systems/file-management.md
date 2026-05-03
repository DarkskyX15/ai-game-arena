# 文件管理系统

> Renderer 文件下载与缓存管理

**相关源码**:
- [`FileManager`](../../../python-package/aiga-client/src/aiga_client/core/file_manager.py) - 文件管理类实现

---

## 一、系统概述

**FileManager** 负责从服务器下载文件并进行哈希验证。它是 Renderer 自动加载机制的底层支持。

### 1.1 核心职责

- **文件下载** - 从服务器下载 Renderer 文件
- **清单获取** - 获取游戏类型的文件清单
- **哈希验证** - 验证文件完整性

### 1.2 设计特点

- **HTTP 会话复用** - 使用 `aiohttp` 保持会话
- **流式哈希计算** - 大文件分块计算哈希
- **异常隔离** - 下载异常转换为自定义异常

---

## 二、类设计

### 2.1 FileManager

```python
class FileManager:
    def __init__(self, http_url: str):
        self.http_url = http_url.rstrip('/')
        self._session: Optional[aiohttp.ClientSession] = None
```

### 2.2 HTTP 会话管理

```python
async def _get_session(self) -> aiohttp.ClientSession:
    """获取或创建 HTTP 会话"""
    if self._session is None or self._session.closed:
        self._session = aiohttp.ClientSession()
    return self._session

async def close(self) -> None:
    """关闭 HTTP 会话"""
    if self._session and not self._session.closed:
        await self._session.close()
        self._session = None
```

---

## 三、文件清单

### 3.1 获取清单

```python
async def fetch_manifest(self, game_type: str) -> Dict[str, Any]
```

**API**: `GET /imports/{game_type}`

**响应格式**:
```python
{
    "game_type": "buckshot",
    "version": 1,
    "files": [
        {
            "type": "renderer",           # 文件类型
            "hash_name": "a1b2c3d4.py",   # 哈希文件名
            "real_name": "renderer.py",   # 真实文件名
            "hash": "sha256_hash",        # 文件哈希
            "size": 2048                  # 文件大小（可选）
        }
    ]
}
```

**异常**:
- `FileNotFoundError` (404) - 游戏类型不存在
- `FileDownloadError` - 其他下载错误

---

## 四、文件下载

### 4.1 下载文件

```python
async def download_file(
    self,
    hash_name: str,
    target_path: Path
) -> None
```

**API**: `GET /files/{hash_name}`

**参数**:
| 参数 | 类型 | 说明 |
|------|------|------|
| `hash_name` | str | 文件的哈希名 |
| `target_path` | Path | 本地保存路径 |

**流程**:
1. 发送 HTTP GET 请求
2. 检查响应状态
3. 确保目标目录存在
4. 写入文件内容

**异常**:
- `FileNotFoundError` (404) - 文件不存在
- `FileDownloadError` - 其他下载错误

---

## 五、哈希验证

### 5.1 验证文件哈希

```python
def verify_hash(self, file_path: Path, expected_hash: str) -> bool
```

**参数**:
| 参数 | 类型 | 说明 |
|------|------|------|
| `file_path` | Path | 本地文件路径 |
| `expected_hash` | str | 期望的 SHA256 哈希 |

**返回值**: 哈希是否匹配

---

### 5.2 计算文件哈希

```python
def _calculate_hash(self, file_path: Path) -> str
```

**算法**: SHA256

**特点**:
- 流式读取（8KB 分块）
- 支持大文件
- 内存友好

---

## 六、使用示例

### 6.1 基础使用

```python
from aiga_client.core.file_manager import FileManager

# 创建管理器
fm = FileManager("http://localhost:8000")

# 获取清单
manifest = await fm.fetch_manifest("buckshot")
print(f"Version: {manifest['version']}")

# 下载文件
await fm.download_file(
    hash_name="a1b2c3d4.py",
    target_path=Path("./renderer.py")
)

# 验证哈希
is_valid = fm.verify_hash(
    Path("./renderer.py"),
    expected_hash="sha256_hash"
)

# 关闭会话
await fm.close()
```

### 6.2 在 RendererLoader 中使用

```python
class RendererLoader:
    def __init__(self, http_url: str, base_dir: Optional[Path] = None):
        self._file_manager = FileManager(http_url)
        # ...
    
    async def load_renderer(self, game_type: str, core):
        # 1. 获取清单
        manifest = await self._file_manager.fetch_manifest(game_type)
        
        # 2. 检查是否需要更新
        if self._needs_update(game_type, manifest):
            # 3. 下载文件
            for file_info in manifest["files"]:
                await self._file_manager.download_file(
                    file_info["hash_name"],
                    target_path
                )
        
        # ...
    
    async def close(self):
        await self._file_manager.close()
```

---

## 七、与 RendererLoader 的协作

```
┌─────────────────────────────────────────────────────────┐
│                   文件管理流程                           │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  ┌─────────────────┐                                    │
│  │  RendererLoader │                                    │
│  │                 │                                    │
│  │ 1. 请求清单      │                                    │
│  │ 2. 检查更新      │                                    │
│  │ 3. 下载文件      │                                    │
│  │ 4. 验证哈希      │                                    │
│  └────────┬────────┘                                    │
│           │                                              │
│           ▼                                              │
│  ┌─────────────────┐                                    │
│  │   FileManager   │                                    │
│  │                 │                                    │
│  │ fetch_manifest  │                                    │
│  │ download_file   │                                    │
│  │ verify_hash     │                                    │
│  └────────┬────────┘                                    │
│           │                                              │
│           ▼                                              │
│       HTTP API                                           │
│    /imports/{game_type}                                  │
│    /files/{hash_name}                                    │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

---

## 八、相关文档

| 文档 | 说明 |
|------|------|
| [Renderer 系统](./renderer-system.md) | 如何使用 FileManager 加载 Renderer |
| [File Manifest 格式](../../shared/file-manifest.md) | Manifest 文件格式规范 |

---

*文档版本: 2026-04-06*
