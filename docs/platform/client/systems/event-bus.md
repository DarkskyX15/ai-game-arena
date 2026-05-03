# 事件总线系统

> 客户端内部事件订阅与发布机制

**相关源码**:
- [`EventBus`](../../../python-package/aiga-client/src/aiga_client/core/event_bus.py) - 事件总线实现

---

## 一、系统概述

**EventBus** 实现类似 JavaScript 的 `addEventListener/removeEventListener` 机制，用于客户端内部的事件传递。它是**客户端总线**的核心实现。

### 1.1 核心职责

- **事件订阅** - 允许用户程序注册事件监听器
- **事件发布** - 异步调用所有匹配的监听器
- **监听器管理** - 支持添加、移除和查询监听器

### 1.2 设计特点

- **异步执行** - 所有监听器异步调用
- **异常隔离** - 单个监听器异常不影响其他
- **并发处理** - 使用 `asyncio.gather` 并发执行

---

## 二、类设计

### 2.1 EventListener

```python
@dataclass
class EventListener:
    listener_id: str                    # 唯一标识符（UUID）
    event_type: str                     # 监听的事件类型
    callback: Callable[[Dict], Awaitable[None]]  # 异步回调函数
```

### 2.2 EventBus

```python
class EventBus:
    def __init__(self):
        self._listeners: Dict[str, List[EventListener]] = {}  # 按事件类型分组
        self._all_listeners: Dict[str, EventListener] = {}     # 按 ID 索引
```

---

## 三、订阅机制

### 3.1 添加监听器

```python
def add_listener(
    self,
    event_type: str,
    callback: Callable[[Dict[str, Any]], Awaitable[None]]
) -> str
```

**参数**:
| 参数 | 类型 | 说明 |
|------|------|------|
| `event_type` | str | 监听的事件类型 |
| `callback` | Callable | 异步回调函数，接收事件数据 |

**返回值**: `listener_id` - 唯一标识符，用于移除监听器

**示例**:
```python
event_bus = EventBus()

async def on_state_changed(data):
    print(f"State: {data['description']}")

listener_id = event_bus.add_listener("state_changed", on_state_changed)
```

---

### 3.2 移除监听器

```python
def remove_listener(self, listener_id: str) -> bool
```

**参数**:
| 参数 | 类型 | 说明 |
|------|------|------|
| `listener_id` | str | 添加时返回的 ID |

**返回值**: 是否成功移除

**示例**:
```python
# 移除监听器
success = event_bus.remove_listener(listener_id)
```

---

### 3.3 装饰器语法

Core 提供装饰器简化监听器的添加：

```python
@client.on("state_changed")
async def handle_state(data):
    print(f"State: {data}")
```

**实现**:
```python
def on(self, event_type: str):
    """装饰器：注册事件监听器"""
    def decorator(callback):
        listener_id = self._event_bus.add_listener(event_type, callback)
        return callback
    return decorator
```

---

## 四、发布机制

### 4.1 触发事件

```python
async def emit(self, event_type: str, data: Dict[str, Any]) -> None
```

**参数**:
| 参数 | 类型 | 说明 |
|------|------|------|
| `event_type` | str | 事件类型 |
| `data` | Dict | 事件数据 |

**执行流程**:
1. 查找匹配事件类型的所有监听器
2. 为每个监听器创建异步任务
3. 使用 `asyncio.gather` 并发执行
4. 单个异常不影响其他监听器

**示例**:
```python
await event_bus.emit("state_changed", {
    "description": "Current score: 100",
    "version": 10
})
```

---

### 4.2 异常处理

```python
async def _run_listener(self, listener: EventListener, data: Dict) -> None:
    try:
        await listener.callback(data)
    except Exception as e:
        logger.exception(f"Error in listener {listener.listener_id}: {e}")
```

**特点**:
- 每个监听器独立捕获异常
- 异常不影响其他监听器执行
- 异常信息记录到日志

---

## 五、管理功能

### 5.1 清除所有监听器

```python
def clear(self) -> None
```

**用途**: 断开连接时清理资源

---

### 5.2 查询监听器数量

```python
def listener_count(self, event_type: str = None) -> int
```

**参数**:
| 参数 | 说明 |
|------|------|
| `event_type=None` | 返回所有监听器总数 |
| `event_type="xxx"` | 返回指定类型的监听器数量 |

---

## 六、使用示例

### 6.1 基础使用

```python
from aiga_client.core.event_bus import EventBus

event_bus = EventBus()

# 添加监听器
async def on_state_changed(data):
    print(f"State changed: {data['description']}")

listener_id = event_bus.add_listener("state_changed", on_state_changed)

# 触发事件
await event_bus.emit("state_changed", {
    "description": "Score: 100"
})

# 移除监听器
event_bus.remove_listener(listener_id)
```

### 6.2 多监听器

```python
# 多个监听器监听同一事件
async def listener1(data):
    print(f"L1: {data}")

async def listener2(data):
    print(f"L2: {data}")

event_bus.add_listener("event", listener1)
event_bus.add_listener("event", listener2)

# 两个监听器都会被执行
await event_bus.emit("event", {"msg": "hello"})
```

### 6.3 在 Core 中使用

```python
class AgentClientCore:
    def __init__(self):
        self._event_bus = EventBus()
    
    def on(self, event_type: str):
        """装饰器语法"""
        def decorator(callback):
            self._event_bus.add_listener(event_type, callback)
            return callback
        return decorator
    
    async def _emit_client_event(self, event_type: str, data: Dict) -> None:
        """发射客户端事件"""
        await self._event_bus.emit(event_type, data)
```

---

## 七、与 Core 的协作

```
┌─────────────────────────────────────────────────────────┐
│                    事件流向图                            │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  ┌─────────────────┐                                    │
│  │    Renderer     │                                    │
│  │                 │                                    │
│  │ emit_client_    │                                    │
│  │    event()      │                                    │
│  └────────┬────────┘                                    │
│           │                                              │
│           ▼                                              │
│  ┌─────────────────┐                                    │
│  │  AgentClientCore │                                    │
│  │                 │                                    │
│  │ _emit_client_   │                                    │
│  │    event()      │                                    │
│  └────────┬────────┘                                    │
│           │                                              │
│           ▼                                              │
│  ┌─────────────────┐                                    │
│  │    EventBus     │                                    │
│  │                 │                                    │
│  │     emit()      │                                    │
│  └────────┬────────┘                                    │
│           │                                              │
│           ▼                                              │
│  ┌─────────────────┐                                    │
│  │   用户回调函数   │                                    │
│  │   @client.on()  │                                    │
│  └─────────────────┘                                    │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

---

## 八、相关文档

| 文档 | 说明 |
|------|------|
| [客户端核心](./client-core.md) | Core 如何使用 EventBus |
| [Renderer 系统](./renderer-system.md) | Renderer 如何发射客户端事件 |

---

*文档版本: 2026-04-06*
