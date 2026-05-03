# 安装与卸载

> `aiga install` / `aiga uninstall` — 将游戏模块部署到后端或从后端移除。

---

## 安装游戏

### 命令格式

```bash
aiga install <package_path> [options]
```

| 参数 | 说明 | 必需 |
|------|------|------|
| `package_path` | 游戏模块目录路径 | 是 |

| 选项 | 说明 | 默认值 |
|------|------|--------|
| `-v, --verbose` | 启用详细输出 | 否 |
| `--backend-dir` | 后端游戏目录 | `app/games` |
| `--static-dir` | 静态文件目录 | `app/static` |
| `--registry` | 注册表文件路径 | `app/games.json` |

### 安装流程

```
读取 game.json ──► 验证配置 ──► 复制后端文件 ──► 哈希客户端文件
                                                    │
    更新注册表 ◄── 生成 manifest ◄── 复制到 static/ ◄─┘
```

具体步骤：

1. **读取 game.json** — 解析并验证游戏元数据
2. **复制后端文件** — 复制 `files.backend` 到 `app/games/{module}/`
3. **处理客户端文件** — 计算 SHA256 哈希，以哈希名复制到 `app/static/files/`
4. **生成 manifest** — 创建文件清单 `app/static/manifest/{game_type}.json`
5. **更新注册表** — 添加条目到 `app/games.json`

### 示例

```bash
# 安装游戏模块
aiga install ./my-game

# 详细输出
aiga install ./my-game -v

# 指定自定义后端目录
aiga install ./my-game --backend-dir custom/games --registry custom/games.json
```

---

## 卸载游戏

### 命令格式

```bash
aiga uninstall <game_type> [options]
```

| 参数 | 说明 | 必需 |
|------|------|------|
| `game_type` | 游戏类型标识符（game.json 中的 `type` 字段） | 是 |

### 卸载流程

```
从注册表移除 ──► 删除静态文件 ──► 删除 manifest ──► 删除后端目录
```

### 示例

```bash
# 卸载游戏
aiga uninstall my-game

# 详细输出
aiga uninstall my-game -v
```

---

## 列出已安装游戏

### 命令格式

```bash
aiga list
```

### 输出示例

```
Installed games (2 total):

Type              Name              Version    Module
----------------------------------------------------------------
guess-number      猜数字 Pro Plus    1.0.12     guess_number
my-game           我的游戏           0.1.0      my_game
```

---

## 文件处理详解

### 客户端文件哈希

客户端文件在安装时会被计算 SHA256 哈希并重命名：

```
原始路径: renderer/renderer.py
哈希短名: a1b2c3d4e5f6g7h8.py  (前 16 位 SHA256)
存储位置: app/static/files/a1b2c3d4e5f6g7h8.py
```

manifest 文件记录了哈希名与原始名的映射关系，供客户端按原始名请求下载。

### prefix 字段

`game.json` 中客户端文件的 `prefix` 字段用于多级目录支持：

```json
{ "path": "my-game/renderer/__init__.py",
  "prefix": "my-game/renderer/",
  "type": "renderer" }
```

- `path`：文件在游戏模块中的位置
- `prefix`：从 path 中移除的前缀
- 生成的 `real_path`：`__init__.py`（客户端下载后保存为此名）
