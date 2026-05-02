# 日志捕获机制设计方案

> **版本**: v3.0  
> **更新日期**: 2026-04-25  
> **状态**: 待审核

---

## 一、方案概述

### 1.1 可行性

**结论**: ✅ **完全可行**，基于 Python 标准 `logging.Handler` 扩展，零侵入。

### 1.2 技术基础

```
Logger (logging.getLogger(name)) ← 单例
  └─ logging.Handler 子类 (CallbackHandler)
       └─ callback (强引用)  →  回调函数
```

三个关键点：
- **Handler 扩展机制**：Python 的 `logging` 模块原生支持添加自定义 Handler，将日志路由到任意目的地
- **Logger 单例**：`logging.getLogger(name)` 始终返回同一个 Logger 对象，`relog()` 利用此特性做去重
- **覆盖语义**：`capture_log()` 直接覆盖旧回调，旧对象引用被切断后可正常 GC

### 1.3 为什么不需要 WeakMethod

`capture_log()` 每次调用时直接覆盖 handler 中的旧回调：

```
_startup():
  capture_log("server", runner_A._on_log)    → handler._callback = runner_A._on_log

reload():
  capture_log("server", runner_B._on_log)    → handler._callback = runner_B._on_log
                                              → runner_A 的唯一外部引用被切断
                                              → runner_A 可被正常 GC
```

旧回调的强引用被新回调覆盖后，旧对象不再有任何外部引用指向它，自然可被 GC。WeakMethod 提供的"不阻止 GC"在此没有额外收益。

---

## 二、详细实现方案

### 2.1 文件结构

```
python-package/aiga-bricks/aiga_bricks/
├── utils/                        # 新建子包
│   ├── __init__.py               # 导出 relog, capture_log
│   └── relog.py                  # CallbackHandler + 全局注册表
```

### 2.2 核心代码

#### aiga_bricks/utils/relog.py

```python
"""
日志注入与捕获工具

提供将标准 logging.Logger 接入自定义回调的机制，
用于 DevServer 捕获 GameInterface / RendererBase 的日志输出。

设计原则：
- 零侵入: 不修改 Logger，不依赖 monkey-patch
- Zero cleanup: 不需要 release_log 或 close()
"""

import logging
import threading
from typing import Callable, Dict, Optional, Tuple

# 日志回调类型：(source_type, level, message, timestamp)
LogCallback = Callable[[str, str, str, float], None]

# 全局注册表：source_type -> (logger_name, CallbackHandler)
_registry: Dict[str, Tuple[str, "CallbackHandler"]] = {}
_registry_lock = threading.Lock()


class CallbackHandler(logging.Handler):
    """
    回调式日志处理器

    将日志记录转发到注册的回调函数。
    Handler 本身不持有任何需释放的资源，不需要 close()。

    capture_log() 的覆盖语义保证旧回调被替换后旧对象可正常 GC。
    """

    def __init__(self, source_type: str, level: int = logging.NOTSET):
        super().__init__(level)
        self._source_type = source_type
        self._callback: Optional[LogCallback] = None
        self.setFormatter(logging.Formatter("%(message)s"))

    def set_callback(self, callback: Optional[LogCallback]) -> None:
        """设置回调"""
        self._callback = callback

    def emit(self, record: logging.LogRecord) -> None:
        if self._callback is None:
            return
        try:
            message = self.format(record)
            self._callback(self._source_type, record.levelname.lower(), message, record.created)
        except Exception:
            self.handleError(record)


def relog(logger: logging.Logger, source_type: str) -> logging.Logger:
    """
    注册 Logger 用于日志捕获。

    重复调用相同 (source_type, logger_name) 是幂等的，不会重复添加 Handler。

    Args:
        logger: Logger 实例（通常为 logging.getLogger(__name__)）
        source_type: 来源类型（"server" / "renderer"）

    Returns:
        传入的 Logger 实例（便于链式调用: logger = relog(getLogger(...), "server")）
    """
    with _registry_lock:
        existing = _registry.get(source_type)
        if existing and existing[0] == logger.name:
            return logger

    handler = CallbackHandler(source_type)
    logger.addHandler(handler)

    with _registry_lock:
        old = _registry.get(source_type)
        if old:
            old_logger = logging.getLogger(old[0])
            old_logger.removeHandler(old[1])
        _registry[source_type] = (logger.name, handler)

    return logger


def capture_log(source_type: str, callback: LogCallback) -> bool:
    """
    为指定 source_type 设置日志回调。

    只有通过 relog() 注册过的 source_type 才能被捕获。
    重复调用会覆盖旧回调，旧引用被切断后自动可 GC。

    Returns:
        bool: False 表示未找到对应 source_type
    """
    with _registry_lock:
        entry = _registry.get(source_type)
    if entry is None:
        return False
    entry[1].set_callback(callback)
    return True
```

#### aiga_bricks/utils/__init__.py

```python
from .relog import relog, capture_log

__all__ = ["relog", "capture_log"]
```

### 2.3 为什么不需要 release_log

| 担心的场景 | 实际行为 | 结论 |
|-----------|----------|------|
| **Handler 重复堆积** | `relog()` 检查相同 `(source_type, logger_name)` 时直接返回 | 不会堆积 |
| **残留回调阻止 GC** | `capture_log()` 覆盖旧回调，旧对象引用被切断 | 可正常 GC |
| **Logger 单例 → handler 永久驻留** | handler 仅数百字节，不持有存活对象引用 | 不需要清理 |

### 2.4 为什么不需要 close

`logging.Handler.close()` 用于释放资源（关闭文件、网络连接等）。`CallbackHandler` 持有的资源：

| 资源 | 类型 | 是否需释放 |
|------|------|-----------|
| `_callback` | Callable 强引用 | ❌ `capture_log()` 覆盖语义保证 |
| `_source_type` | str | ❌ 纯数据 |
| formatter | logging.Formatter | ❌ 无状态对象 |

没有任何需要显式释放的资源，因此不需要实现或调用 `close()`。

---

## 三、游戏模块中的使用

### 3.1 guess-number 示例

在 `build-module/guess-number/server.py` 中添加：

```python
# 文件顶部（imports 之后）
import logging
from aiga_bricks.utils import relog

logger = relog(logging.getLogger(__name__), "server")
```

在关键方法中添加日志点：

| 方法 | 日志 | 级别 |
|------|------|------|
| `initialize()` | `"Game initialized"` | info |
| `_handle_add_player()` | `"Player %s (%s) joined"` | info |
| `_handle_start_game()` | `"Game started with %d players"` | info |
| `_start_round()` | `"Round %d started (range: %d-%d)"` | info |
| `_handle_guess()` | `"Player %s guessed %d"` | debug |
| `_end_round()` | `"Round %d ended, winner: %s"` | info |
| `_check_game_over()` | `"Game over, winner: %s"` | info |
| `_handle_force_stop()` | `"Game force stopped by admin"` | warning |
| `_handle_player_disconnect()` | `"Player %s disconnected"` | warning |
| `setup()` (error) | `"Invalid config: %s"` | error |

---

## 四、DevServer 集成

### 4.1 ServerRunner — 新增 \_on_log 回调

```python
class ServerRunner:
    # ...

    async def _on_log(self, source_type: str, level: str, message: str,
                       timestamp: float) -> None:
        if not self._ws_handler:
            return
        await self._ws_handler.send_message({
            "type": "game_comm",
            "payload": {
                "direction": "S2C",
                "event_type": "log",
                "data": {
                    "source": source_type,
                    "level": level,
                    "message": message,
                    "timestamp": timestamp
                }
            }
        })
```

### 4.2 RendererRunner — 新增 \_on_log 回调

```python
class RendererRunner:
    # ...

    async def _on_log(self, source_type: str, level: str, message: str,
                       timestamp: float) -> None:
        if not self._ws_handler:
            return
        await self._ws_handler.send_message({
            "type": "renderer_comm",
            "payload": {
                "player_id": "",
                "direction": "S2C",
                "event_type": "log",
                "data": {
                    "source": source_type,
                    "level": level,
                    "message": message,
                    "timestamp": timestamp
                }
            }
        })
```

### 4.3 DevServer.\_startup — 激活捕获

```python
async def _startup(self) -> None:
    # ... 现有代码：创建 ServerRunner, RendererRunner ...

    from aiga_bricks.utils import capture_log

    for source_type, runner in [("server", self._server_runner),
                                  ("renderer", self._renderer_runner)]:
        if runner and hasattr(runner, "_on_log"):
            capture_log(source_type, runner._on_log)
```

### 4.4 完整数据流

```
游戏模块代码:
  logger.info("Round 3 started")
    → CallbackHandler.emit()
        → ServerRunner._on_log()
            → WS: game_comm {event_type: "log", data: {level: "info", ...}}
                → 前端 wsStore 识别 log 事件 → 推入 gameLogs
                    → RightPanel 控制台更新
```

---

## 五、前端适配

### 5.1 WebSocket Store 新增 gameLogs

```typescript
// stores/websocket.ts — State 新增
const gameLogs = ref<Array<{ timestamp: number; level: string; message: string }>>([]);

// handleSpecificMessage 中新增处理
case 'game_comm': {
  const { direction, event_type, data } = message.payload;

  if (event_type === 'log' && data?.source === 'server') {
    gameLogs.value.push({
      timestamp: data.timestamp * 1000,
      level: data.level,
      message: data.message,
    });
    if (gameLogs.value.length > 500) gameLogs.value.shift();
  }

  // 原有通讯事件记录逻辑
  const event: DevEvent = { /* ... */ };
  gameCommEvents.value.push(event);
  if (gameCommEvents.value.length > 500) gameCommEvents.value.shift();
  break;
}
```

### 5.2 组件绑定

| 组件 | 日志数据源 | 变更 |
|------|-----------|------|
| RightPanel.vue 控制台 | `wsStore.gameLogs` | 替换当前的空 `consoleLogs` |

---

## 六、实施步骤

```
Phase 1 — aiga_bricks/utils 子包 (0.3 人日)
├── 创建 aiga_bricks/utils/ 目录 + __init__.py
├── 实现 relog.py（CallbackHandler + relog + capture_log）
├── 验证：编写测试脚本手动验证回调触发

Phase 2 — guess-number 测试日志 (0.25 人日)
├── server.py 添加 logger 初始化 + relog 注册
├── 在关键方法中添加 logging 调用
└── 验证：启动 DevServer 观察日志输出

Phase 3 — DevServer 集成 (0.3 人日)
├── ServerRunner 新增 _on_log 回调
├── RendererRunner 新增 _on_log 回调
├── DevServer._startup() 调用 capture_log
└── 验证：全链路端到端测试

Phase 4 — 前端适配 (0.3 人日)
├── websocket.ts 新增 gameLogs
├── RightPanel.vue 绑定 gameLogs
└── 验证：前端控制台实时显示日志
```

**总计**: 约 **1.15 人日**

---

## 七、完整参考

### 7.1 API 速查

```python
# 游戏模块中
from aiga_bricks.utils import relog
logger = relog(logging.getLogger(__name__), "server")
logger.info("any message")  # 照常使用

# DevServer 中
from aiga_bricks.utils import capture_log
capture_log("server", server_runner._on_log)

# 无清理操作，无 close，无 release
```

### 7.2 文件清单

| 文件 | 操作 | 行数预估 |
|------|------|---------|
| `aiga_bricks/utils/__init__.py` | 新增 | ~5 |
| `aiga_bricks/utils/relog.py` | 新增 | ~90 |
| `build-module/guess-number/server.py` | 修改 | +15 |
| `devtools/server_runner.py` | 修改 | +15 |
| `devtools/renderer_runner.py` | 修改 | +15 |
| `devtools/server.py` | 修改 | +5 |
| `frontend-devtool/.../websocket.ts` | 修改 | +10 |
| `frontend-devtool/.../RightPanel.vue` | 修改 | +2 |

### 7.3 边界情况

| 场景 | 行为 |
|------|------|
| **未调用 relog()** | `capture_log()` 返回 False，DevServer 记录 warning |
| **模块热重载** | `relog()` 去重检查命中，不重复添加 Handler |
| **多个 GameInterface 实例** | 共享同一 logger，Handler 只添加一次 |
| **回调异常** | `CallbackHandler.emit()` 的 try-except 捕获，调用 `handleError()` 不打断日志链 |
