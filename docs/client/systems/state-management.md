# 状态管理系统

> 游戏状态缓存与增量更新管理

**相关源码**:
- [`StateManager`](../../../python-package/aiga-client/src/aiga_client/core/state_manager.py) - 状态管理类实现

---

## 一、系统概述

**StateManager** 负责管理游戏状态的生命周期，包括：
- 全量状态同步
- JSON Patch 增量更新
- 状态哈希计算（用于校验）

### 1.1 核心职责

- **状态缓存** - 维护当前游戏状态的完整副本
- **增量更新** - 使用 JSON Patch 高效应用状态变更
- **版本管理** - 跟踪状态版本号
- **状态校验** - 计算状态哈希用于一致性验证

### 1.2 增量更新优势

相比全量同步，增量更新：
- **减少带宽** - 只传输变更部分
- **降低延迟** - 消息体积更小
- **提高效率** - 更快的状态同步

---

## 二、类设计

### 2.1 StateManager

```python
class StateManager:
    def __init__(self):
        self._state: Optional[Dict[str, Any]] = None
        self._version: int = 0
        self._state_hash: str = ""
        self._sync_count: int = 0
```

### 2.2 核心属性

| 属性 | 类型 | 说明 |
|------|------|------|
| `state` | `Optional[Dict]` | 当前状态副本（深拷贝） |
| `version` | `int` | 状态版本号 |
| `state_hash` | `str` | 状态哈希（SHA256） |
| `sync_count` | `int` | 同步次数统计 |
| `is_initialized` | `bool` | 状态是否已初始化 |

---

## 三、状态更新

### 3.1 全量状态更新

```python
def apply_full_state(self, state: Dict[str, Any], version: int) -> None
```

**使用场景**:
- 初始连接时获取完整状态
- 增量更新失败后的恢复
- 状态不一致时的重新同步

**流程**:
1. 深拷贝状态（避免外部修改）
2. 更新版本号
3. 计算状态哈希
4. 增加同步计数

---

### 3.2 增量状态更新

```python
def apply_patch(self, patch: List[Dict[str, Any]], version: int) -> None
```

**使用场景**:
- 正常游戏过程中的状态变更
- 频繁的状态更新

**JSON Patch 格式** (RFC 6902):

使用标准 JSON Patch 格式描述状态变更。详见 [JSON Patch 参考文档](../../shared/json-patch-reference.md)。

```python
[
    {"op": "replace", "path": "/score", "value": 100},
    {"op": "add", "path": "/history/-", "value": {"x": 1, "y": 2}},
    {"op": "remove", "path": "/temp_data"}
]
```

**操作类型**:

| 操作 | 说明 | 必需字段 | 示例 |
|------|------|---------|------|
| `add` | 添加值 | `op`, `path`, `value` | `{"op": "add", "path": "/a", "value": 1}` |
| `remove` | 删除值 | `op`, `path` | `{"op": "remove", "path": "/a"}` |
| `replace` | 替换值 | `op`, `path`, `value` | `{"op": "replace", "path": "/a", "value": 2}` |
| `move` | 移动值 | `op`, `from`, `path` | `{"op": "move", "from": "/a", "path": "/b"}` |
| `copy` | 复制值 | `op`, `from`, `path` | `{"op": "copy", "from": "/a", "path": "/b"}` |
| `test` | 测试值 | `op`, `path`, `value` | `{"op": "test", "path": "/a", "value": 1}` |

**流程**:
1. 检查状态是否已初始化
2. 版本号检查（警告不匹配）
3. 应用 JSON Patch
4. 更新版本号和哈希
5. 增加同步计数

**异常**:
- `StateSyncError` - 未初始化或 patch 应用失败

---

## 四、状态哈希

### 4.1 哈希计算

```python
def calculate_hash(self) -> str
def _calculate_hash(self, state: Dict[str, Any]) -> str
```

**算法**: SHA256

**流程**:
1. 将状态转为规范化 JSON（排序键、紧凑格式）
2. 计算 SHA256 哈希
3. 返回十六进制字符串

**用途**:
- 响应 `validation_request`
- 检测状态不一致

---

## 五、使用示例

### 5.1 基础使用

```python
from aiga_client.core.state_manager import StateManager

# 创建管理器
sm = StateManager()

# 应用全量状态
sm.apply_full_state({
    "score": 0,
    "players": ["p1", "p2"],
    "turn": 0
}, version=1)

# 应用增量更新
sm.apply_patch([
    {"op": "replace", "path": "/score", "value": 10},
    {"op": "replace", "path": "/turn", "value": 1}
], version=2)

# 获取状态
state = sm.state  # {"score": 10, "players": ["p1", "p2"], "turn": 1}
version = sm.version  # 2
hash_value = sm.state_hash  # "a1b2c3d4..."
```

### 5.2 在 Renderer 中使用

**注意**: Renderer 通常不需要直接访问 `StateManager`。Core 会自动管理状态，Renderer 通过 [`self.state`](../../../python-package/aiga-client/src/aiga_client/renderer/base.py#L171) 属性即可获取当前游戏状态。

```python
async def on_state_update(self, is_full, state, version):
    # 直接通过 self.state 获取当前状态
    # 这与参数 state 提供相同的数据
    current_state = self.state
    
    # 渲染状态
    description = self._render(current_state)
    await self.emit_client_event("state_changed", {
        "description": description,
        "version": version,
        "is_full": is_full
    })
```

**何时使用 StateManager**: 只有在需要访问 `StateManager` 的特定功能（如手动计算状态哈希、检查版本号等）时，才通过 `self.core.state_manager` 访问。

---

## 六、与 Core 的协作

```
┌─────────────────────────────────────────────────────────┐
│                    状态管理流程                          │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  Server                                                  │
│     │                                                    │
│     │ state_full / state_delta                           │
│     ▼                                                    │
│ ┌─────────────────┐                                     │
│ │  AgentClientCore │                                     │
│ │                 │                                     │
│ │  _handle_message │                                     │
│ └────────┬────────┘                                     │
│          │                                               │
│          ▼                                               │
│ ┌─────────────────┐                                     │
│ │  StateManager   │                                     │
│ │                 │                                     │
│ │  apply_full_    │                                     │
│ │  state() /      │                                     │
│ │  apply_patch()  │                                     │
│ └────────┬────────┘                                     │
│          │                                               │
│          ▼                                               │
│ ┌─────────────────┐                                     │
│ │    Renderer     │                                     │
│ │  on_state_update │                                     │
│ └─────────────────┘                                     │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

---

## 七、相关文档

| 文档 | 说明 |
|------|------|
| [客户端核心](./client-core.md) | Core 如何使用 StateManager |
| [WebSocket 消息协议](./websocket-protocol.md) | state_full 和 state_delta 消息格式 |
| [Renderer 系统](./renderer-system.md) | Renderer 如何访问状态 |

---

*文档版本: 2026-04-06*
