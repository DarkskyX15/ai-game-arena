# 状态同步系统

> 负责游戏状态的版本控制、同步消息生成和状态校验，支持全量同步和增量同步

---

## 一、系统概述

### 1.1 什么是状态同步

状态同步系统（StateSync）负责在游戏状态发生变化时，将最新状态广播给所有连接的客户端。它是游戏实时性的核心保障，确保所有玩家看到一致的游戏状态。

### 1.2 设计目标

- **实时性**：状态变化后快速同步到所有客户端
- **一致性**：确保所有客户端最终达到一致状态
- **高效性**：使用增量同步减少数据传输
- **可靠性**：通过校验机制检测和修复状态不一致

### 1.3 架构设计

```
┌─────────────────────────────────────────────────────────────┐
│                      GameSession                             │
│                                                              │
│  ┌──────────────┐      ┌──────────────┐      ┌───────────┐ │
│  │    Game      │◄────►│  StateSync   │◄────►│RoomManager│ │
│  │  (游戏逻辑)   │      │ (状态同步)    │      │ (连接管理) │ │
│  └──────────────┘      └──────┬───────┘      └─────┬─────┘ │
│                               │                    │       │
│                               ▼                    ▼       │
│                        ┌──────────────┐      ┌───────────┐ │
│                        │ StateSnapshot│      │ WebSocket │ │
│                        │  (状态快照)   │      │  (广播)   │ │
│                        └──────────────┘      └───────────┘ │
└─────────────────────────────────────────────────────────────┘
```

### 1.4 职责分离

| 组件 | 职责 |
|------|------|
| **Game** | 维护游戏状态，提供 `get_state()` 方法 |
| **StateSync** | 状态版本控制、消息生成、哈希校验 |
| **RoomManager** | WebSocket 连接管理、消息广播 |

---

## 二、同步模式

### 2.1 全量同步（state_full）

发送完整的游戏状态给客户端。

**使用场景**：
- 客户端首次连接
- 状态同步出错后的恢复
- 增量同步失败后的回退

**消息格式**：

```json
{
    "type": "state_full",
    "payload": {
        "game_id": "game-001",
        "state": {
            "status": "playing",
            "current_round": 3,
            "players": [...]
        },
        "version": 42
    }
}
```

### 2.2 增量同步（state_delta）

只发送状态的变化部分，使用 JSON Patch 格式。

**使用场景**：
- 状态变化频繁时减少数据传输
- 客户端已持有基础状态

**消息格式**：

```json
{
    "type": "state_delta",
    "payload": {
        "game_id": "game-001",
        "patch": [
            {"op": "replace", "path": "/current_round", "value": 4},
            {"op": "add", "path": "/players/0/score", "value": 100}
        ],
        "version": 43
    }
}
```

### 2.3 同步模式对比

| 特性 | 全量同步 | 增量同步 |
|------|----------|----------|
| **数据量** | 大（完整状态） | 小（仅变化） |
| **适用场景** | 首次连接、恢复 | 频繁更新 |
| **客户端要求** | 无 | 需持有基础状态 |
| **可靠性** | 高 | 需校验机制保障 |

---

## 三、核心类设计

### 3.1 StateSnapshot

状态快照，用于保存更新前的状态以便生成增量。

```python
@dataclass
class StateSnapshot:
    state: Dict[str, Any]  # 状态字典
    version: int           # 状态版本号
```

### 3.2 StateSync

状态同步引擎，提供完整的同步功能。

```python
class StateSync:
    def __init__(self, game_id: str, validation_interval: int = 100):
        self.game_id = game_id
        self.validation_interval = validation_interval
        self._state: Dict[str, Any] = {}
        self._version: int = 0
        self._sync_count: int = 0      # 同步计数器
        self._state_hash: str = ""      # 状态哈希缓存
```

**属性说明**：

| 属性 | 类型 | 说明 |
|------|------|------|
| `game_id` | `str` | 游戏唯一ID |
| `validation_interval` | `int` | 校验间隔（同步次数） |
| `_state` | `Dict[str, Any]` | 当前状态（内部属性） |
| `_version` | `int` | 状态版本号（内部属性） |
| `_sync_count` | `int` | 同步计数器（内部属性） |
| `_state_hash` | `str` | 状态哈希值，前8位（内部属性） |

---

## 四、状态更新流程

### 4.1 完整同步流程

```
游戏状态变化
    │
    ▼
┌─────────────────┐
│  game.get_state()│
│  获取最新状态    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│state_sync.update │
│_state(new_state) │
│ 更新状态并返回   │
│ 旧状态快照       │
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌────────┐ ┌────────┐
│全量同步 │ │增量同步 │
└────┬───┘ └────┬───┘
     │          │
     ▼          ▼
┌────────┐ ┌────────┐
│generate│ │generate│
│_full_  │ │_delta_ │
│message │ │message │
└────┬───┘ └────┬───┘
     │          │
     └────┬─────┘
          ▼
┌─────────────────┐
│room_manager.    │
│broadcast(msg)   │
│ 广播给所有客户端 │
└─────────────────┘
```

### 4.2 代码示例

```python
# GameSession 中的状态同步方法
async def _broadcast_state(self, is_full: bool = False) -> None:
    """广播游戏状态"""
    # 获取最新状态
    new_state = self.game.get_state()
    
    # 更新 StateSync 中的状态
    old_snapshot = self.state_sync.update_state(new_state)
    
    if is_full:
        # 发送全量状态
        full_msg = self.state_sync.generate_full_message()
        await self.room_manager.broadcast(full_msg)
    else:
        # 发送增量状态
        delta_msg = self.state_sync.generate_delta_message(old_snapshot)
        await self.room_manager.broadcast(delta_msg)
```

---

## 五、增量同步机制

### 5.1 JSON Patch 格式

使用 RFC 6902 JSON Patch 标准描述状态变更。详见 [JSON Patch 参考文档](../../shared/json-patch-reference.md)。

**操作类型**（RFC 6902 标准）：

| 操作 | 说明 | 必需字段 | 示例 |
|------|------|---------|------|
| `add` | 添加值 | `op`, `path`, `value` | `{"op": "add", "path": "/a", "value": 1}` |
| `remove` | 删除值 | `op`, `path` | `{"op": "remove", "path": "/a"}` |
| `replace` | 替换值 | `op`, `path`, `value` | `{"op": "replace", "path": "/a", "value": 2}` |
| `move` | 移动值 | `op`, `from`, `path` | `{"op": "move", "from": "/a", "path": "/b"}` |
| `copy` | 复制值 | `op`, `from`, `path` | `{"op": "copy", "from": "/a", "path": "/b"}` |
| `test` | 测试值 | `op`, `path`, `value` | `{"op": "test", "path": "/a", "value": 1}` |

### 5.2 增量计算

使用 `jsonpatch` 库计算状态差异：

```python
def _compute_delta(
    self,
    old_state: Dict[str, Any],
    new_state: Dict[str, Any]
) -> List[Dict]:
    """计算两个状态之间的差异"""
    return jsonpatch.make_patch(old_state, new_state).patch
```

### 5.3 增量应用

客户端或测试场景可以使用 `apply_delta` 应用增量：

```python
def apply_delta(self, delta: List[Dict]) -> StateSnapshot:
    """应用增量更新"""
    old_snapshot = StateSnapshot(
        state=self.get_state(),
        version=self._version
    )
    
    # 使用 jsonpatch 库应用 patch
    patch = jsonpatch.JsonPatch(delta)
    self._state = patch.apply(self._state)
    self._version += 1
    
    return old_snapshot
```

---

## 六、状态校验机制

### 6.1 为什么需要校验

- **网络丢包**：增量消息可能丢失
- **客户端 Bug**：状态应用错误
- **并发问题**：多个更新冲突

### 6.2 哈希校验

使用 MD5 哈希计算状态指纹：

```python
def compute_state_hash(self, state: Dict[str, Any]) -> str:
    """计算状态哈希值（前8位）"""
    state_str = json.dumps(state, sort_keys=True, separators=(',', ':'))
    return hashlib.md5(state_str.encode()).hexdigest()[:8]
```

### 6.3 校验流程

```
每 N 次同步
    │
    ▼
┌─────────────────┐
│increment_sync   │
│_counter()       │
│ 检查是否达到    │
│ 校验间隔        │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│generate_        │
│validation_      │
│request()        │
│ 生成校验请求    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ 广播校验请求     │
│ {               │
│   "type": "vali-│
│   dation_request│
│   "payload": {  │
│     "state_hash":│
│     "abc12345"  │
│   }             │
│ }               │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ 客户端计算本地   │
│ 状态哈希并比对   │
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌────────┐ ┌────────┐
│哈希一致 │ │哈希不同 │
└────┬───┘ └────┬───┘
     │          │
     ▼          ▼
┌────────┐ ┌────────┐
│ 正常   │ │请求全量 │
│ 继续   │ │状态同步 │
└────────┘ └────────┘
```

### 6.4 校验消息格式

```json
{
    "type": "validation_request",
    "payload": {
        "game_id": "game-001",
        "state_hash": "abc12345",
        "sync_count": 100
    }
}
```

---

## 七、消息生成

### 7.1 全量状态消息

```python
def generate_full_message(self) -> Dict[str, Any]:
    """生成全量状态消息"""
    return create_state_full_message(
        game_id=self.game_id,
        state=self.get_state(),
        version=self._version
    )
```

生成消息示例：

```python
# app/models/messages.py
def create_state_full_message(
    game_id: str,
    state: Dict[str, Any],
    version: int
) -> Dict[str, Any]:
    payload = StateFullPayload(
        game_id=game_id,
        state=state,
        version=version
    )
    message = StateFullMessage(type="state_full", payload=payload)
    return message.model_dump()
```

### 7.2 增量状态消息

```python
def generate_delta_message(self, old_snapshot: StateSnapshot) -> Dict[str, Any]:
    """生成增量状态消息"""
    patch = self._compute_delta(old_snapshot.state, self._state)
    
    return create_state_delta_message(
        game_id=self.game_id,
        patch=patch,
        version=self._version
    )
```

### 7.3 校验请求消息

```python
def generate_validation_request(self) -> Dict[str, Any]:
    """生成状态校验请求消息"""
    return create_validation_request_message(
        game_id=self.game_id,
        state_hash=self._state_hash,
        sync_count=self._sync_count
    )
```

---

## 八、版本控制

### 8.1 版本号管理

- 每次状态更新，版本号递增
- 版本号从 0 开始
- 用于检测消息顺序和丢失

```python
def update_state(self, new_state: Dict[str, Any]) -> StateSnapshot:
    """更新全量状态"""
    old_snapshot = StateSnapshot(
        state=self.get_state(),
        version=self._version
    )
    
    self._state = new_state
    self._version += 1  # 版本号递增
    self._state_hash = self.compute_state_hash(new_state)
    
    return old_snapshot
```

### 8.2 版本号用途

| 场景 | 处理方式 |
|------|----------|
| 消息乱序 | 客户端根据版本号排序 |
| 消息丢失 | 检测到版本号不连续时请求全量 |
| 重复消息 | 忽略版本号相同的消息 |

---

## 九、使用示例

### 9.1 初始化 StateSync

```python
from app.core.state_sync import StateSync

# 创建状态同步实例
state_sync = StateSync(
    game_id="game-001",
    validation_interval=100  # 每100次同步校验一次
)
```

### 9.2 更新状态并生成消息

```python
# 获取新状态
new_state = game.get_state()

# 更新状态
old_snapshot = state_sync.update_state(new_state)

# 生成增量消息
delta_msg = state_sync.generate_delta_message(old_snapshot)

# 广播消息
await room_manager.broadcast(delta_msg)
```

### 9.3 发送全量状态

```python
# 生成全量消息
full_msg = state_sync.generate_full_message()

# 广播给所有客户端
await room_manager.broadcast(full_msg)
```

### 9.4 检查并发送校验请求

```python
# 检查是否需要进行校验
if state_sync.increment_sync_counter():
    validation_msg = state_sync.generate_validation_request()
    await room_manager.broadcast(validation_msg)
```

---

## 十、注意事项

### 10.1 状态大小

- 避免在状态中存储大量历史数据
- 图片等资源使用 URL 而非 Base64
- 定期清理过期数据

### 10.2 增量同步限制

- 深度嵌套对象的变化检测可能不准确
- 数组的增删改可能产生较大的 patch
- 某些情况下全量同步更高效

### 10.3 校验间隔设置

- 频繁同步的游戏：设置较大的间隔（如 100）
- 关键状态的游戏：设置较小的间隔（如 10）
- 平衡性能和一致性

### 10.4 错误处理

```python
try:
    old_snapshot = state_sync.update_state(new_state)
    delta_msg = state_sync.generate_delta_message(old_snapshot)
    await room_manager.broadcast(delta_msg)
except Exception as e:
    # 增量同步失败，回退到全量同步
    logger.error(f"Delta sync failed: {e}")
    full_msg = state_sync.generate_full_message()
    await room_manager.broadcast(full_msg)
```

---

## 十一、相关文档

- [websocket-protocol.md](websocket-protocol.md) - WebSocket 消息协议
- [game-session.md](game-session.md) - GameSession 系统
- [room-manager.md](./files-overview.md#roommanagerpy) - 房间管理器
- [state_sync.py](../files-overview.md#state_syncpy) - 状态同步模块

---

*文档版本: 2026-04-15*
