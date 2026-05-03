# JSON Patch (RFC 6902) 参考文档

本文档定义 AIGA 项目中使用的 JSON Patch 标准，所有涉及状态增量同步的组件都应遵循此规范。

## 概述

JSON Patch 是 RFC 6902 定义的标准格式，用于描述对 JSON 文档的修改操作。AIGA 使用 Python 的 `jsonpatch` 库实现此标准。

**Python 库**: [python-json-patch](https://github.com/stefankoegl/python-json-patch)

**安装**:
```bash
pip install jsonpatch
```

**基本用法**:
```python
import jsonpatch

# 应用 patch
patch = jsonpatch.JsonPatch([
    {"op": "replace", "path": "/score", "value": 100}
])
new_state = patch.apply(current_state)

# 生成 patch
diff = jsonpatch.make_patch(old_state, new_state)
patch_operations = diff.patch
```

---

## 操作类型

RFC 6902 定义了 **6 种标准操作**：

| 操作 | 说明 | 必需字段 | 可选字段 |
|------|------|---------|---------|
| `add` | 添加值 | `op`, `path`, `value` | - |
| `remove` | 删除值 | `op`, `path` | - |
| `replace` | 替换值 | `op`, `path`, `value` | - |
| `move` | 移动值 | `op`, `from`, `path` | - |
| `copy` | 复制值 | `op`, `from`, `path` | - |
| `test` | 测试值 | `op`, `path`, `value` | - |

### 1. add

在指定路径添加值。如果路径已存在则替换。

```python
# 添加对象属性
{"op": "add", "path": "/name", "value": "Alice"}

# 添加数组元素（末尾）
{"op": "add", "path": "/items/-", "value": "new_item"}

# 添加数组元素（指定位置）
{"op": "add", "path": "/items/0", "value": "first_item"}
```

### 2. remove

删除指定路径的值。

```python
# 删除对象属性
{"op": "remove", "path": "/temp_data"}

# 删除数组元素
{"op": "remove", "path": "/players/2"}
```

### 3. replace

替换指定路径的值。路径必须已存在。

```python
# 替换标量值
{"op": "replace", "path": "/score", "value": 100}

# 替换对象
{"op": "replace", "path": "/config", "value": {"theme": "dark"}}
```

### 4. move

将值从 `from` 路径移动到 `path` 路径。相当于 `remove` + `add`。

```python
# 移动属性
{"op": "move", "from": "/old_name", "path": "/new_name"}

# 移动数组元素
{"op": "move", "from": "/items/0", "path": "/items/3"}
```

### 5. copy

将值从 `from` 路径复制到 `path` 路径。原值保留。

```python
# 复制属性
{"op": "copy", "from": "/template", "path": "/instance"}
```

### 6. test

测试指定路径的值是否等于 `value`。用于条件验证。

```python
# 验证值
{"op": "test", "path": "/version", "value": 5}
```

**注意**: `test` 操作在 AIGA 状态同步中主要用于验证，如果测试失败会抛出异常。

---

## 路径语法 (JSON Pointer)

JSON Patch 使用 JSON Pointer (RFC 6901) 语法定位值：

| 路径 | 说明 |
|------|------|
| `""` | 根文档 |
| `/foo` | 根对象的 `foo` 属性 |
| `/foo/0` | `foo` 数组的第一个元素 |
| `/foo/bar` | `foo` 对象的 `bar` 属性 |
| `/foo~0bar` | `foo~bar` 属性（`~0` 转义 `~`） |
| `/foo~1bar` | `foo/bar` 属性（`~1` 转义 `/`） |

**转义规则**:
- `~` → `~0`
- `/` → `~1`

---

## 完整示例

### 初始状态

```json
{
  "game_id": "g_abc123",
  "players": [
    {"id": "p1", "name": "Alice", "score": 100},
    {"id": "p2", "name": "Bob", "score": 85}
  ],
  "round": 1,
  "status": "playing"
}
```

### Patch 操作

```python
[
  # 更新 Alice 的分数
  {"op": "replace", "path": "/players/0/score", "value": 120},
  
  # 添加新玩家
  {"op": "add", "path": "/players/-", "value": {"id": "p3", "name": "Charlie", "score": 0}},
  
  # 进入下一轮
  {"op": "replace", "path": "/round", "value": 2},
  
  # 移除 Bob（如果他退出）
  {"op": "remove", "path": "/players/1"}
]
```

### 应用后状态

```json
{
  "game_id": "g_abc123",
  "players": [
    {"id": "p1", "name": "Alice", "score": 120},
    {"id": "p3", "name": "Charlie", "score": 0}
  ],
  "round": 2,
  "status": "playing"
}
```

---

## 错误处理

Python `jsonpatch` 库可能抛出以下异常：

| 异常 | 说明 | 处理建议 |
|------|------|---------|
| `JsonPatchException` | 通用 Patch 错误 | 检查 patch 格式 |
| `InvalidJsonPatch` | 无效的 patch 格式 | 验证 JSON 结构 |
| `JsonPatchConflict` | 操作冲突（如删除不存在的路径） | 检查状态一致性 |
| `JsonPointerException` | 无效的路径 | 验证路径语法 |

---

## AIGA 使用约定

1. **状态版本**: 每次应用 patch 后版本号递增
2. **原子性**: 整个 patch 数组要么全部成功，要么全部失败
3. **顺序**: 按数组顺序依次应用操作
4. **路径**: 使用绝对路径（从根开始）

---

## 参考链接

- [RFC 6902 - JSON Patch](https://tools.ietf.org/rfc/rfc6902.txt)
- [RFC 6901 - JSON Pointer](https://tools.ietf.org/rfc/rfc6901.txt)
- [python-json-patch 文档](https://python-json-patch.readthedocs.io/)
