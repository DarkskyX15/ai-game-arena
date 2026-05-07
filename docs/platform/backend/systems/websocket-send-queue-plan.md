# WebSocket 发送队列改造方案（方案 A）

> **文件定位**: `docs/platform/backend/systems/websocket-send-queue-plan.md`
> **关联文档**: [websocket-management.md](./websocket-management.md), [websocket-protocol.md](./websocket-protocol.md)
> **创建日期**: 2026-05-05
> **状态**: 待实施

---

## 一、问题背景

### 1.1 核心问题

在现有架构中，同一个 WebSocket 连接的 `send_json()` 调用来自**两条独立路径**：

| 路径 | 触发源 | 代码位置 |
|------|--------|----------|
| 路径 A：Handler 消息循环 | 协程自身的 `receive_text()` 循环 | `protocol.py`: `handle_ping`, `handle_state_request`, `send_error` |
| 路径 B：GameSession 回调 | `_on_state_changed()` / `_send_game_event()` 广播 | `room_manager.py`: `send_to()` / `broadcast()` |

两条路径的协程可能同时 `await websocket.send_json()`，**消息到达客户端的顺序无法保证**。

### 1.2 影响范围

| 影响等级 | 场景 |
|----------|------|
| 🔴 高 | State Delta 乱序到达（v42 先于 v43），JSON Patch 应用到错误基状态 |
| 🔴 高 | State Full 与 State Delta 竞争，重连客户端状态错乱 |
| 🟡 中 | Game Event 与 State Delta 乱序，客户端 UI 显示顺序错乱 |
| 🟡 中 | Pong 与业务消息乱序 |

---

## 二、方案概述

### 2.1 核心思路

为每个 WebSocket 连接绑定一个 `asyncio.Queue`，所有发送方通过**同步方法** `put_nowait()` 入队（无 await 点，原子性插入），由单一消费者协程 `_send_loop()` 串行 `get()` 并执行 `websocket.send_json()`。

```
                    发送方 A (Handler)
                           │
                           ▼
                 enqueue(message)   ← 同步方法，put_nowait() 无 yield
                           │
                    ┌──────▼──────┐
                    │ asyncio.Queue│
                    └──────┬──────┘
                           │
                           ▼
              消费者协程 _send_loop()
              while True:
                  msg = await queue.get()
                  await websocket.send_json(msg)
```

**关键设计决策：入队使用 `put_nowait()` 而非 `put()`**

- `put_nowait()` 是同步方法 — 内部无 `await`，调用时不会 yield 到事件循环
- 两个协程同时调用 `enqueue()` → `put_nowait()` 时，Python 的 GIL 保证每个调用是原子的，先执行者先入队
- 如果队列已满，抛出 `asyncio.QueueFull`，由 `enqueue()` 捕获并丢弃消息（记录日志）
- 这彻底消除了"两个协程在 `await put()` 处 yield 导致入队顺序不确定"的问题

### 2.2 改造后的架构

```
┌──────────────────────────────────────────────────────────┐
│  Handler 消息循环          GameSession 回调                │
│  (player/agent/viewer)     (状态变化/游戏事件)              │
│        │                        │                         │
│        │  enqueue()             │  room_manager            │
│        ▼                        │  .send_to()/.broadcast() │
│  ┌──────────────────────────────────────────────────┐    │
│  │           SendQueue (每个 WebSocket 一个)         │    │
│  │                                                   │    │
│  │  _queue: asyncio.Queue                          │    │
│  │  _websocket: WebSocket (只用于接收)               │    │
│  │  _send_task: asyncio.Task                        │    │
│  │                                                   │    │
│  │  enqueue(msg) → _queue.put_nowait(msg)  (同步)    │    │
│  │  _send_loop() → while: get() → send_json()       │    │
│  └───────────────────┬──────────────────────────────┘    │
│                      │                                    │
│                      ▼                                    │
│            FastAPI/Starlette WebSocket                    │
│            self._send() → ASGI send callable             │
└──────────────────────────────────────────────────────────┘
```

---

## 三、新增模块：`SendQueue`

### 3.1 文件位置

```
backend/app/core/send_queue.py     # 新建文件
```

### 3.2 完整类设计

```python
"""
WebSocket 发送队列

为单个 WebSocket 连接提供协程安全的串行发送通道。
所有发送方通过同步方法 enqueue() 入队（内部使用 put_nowait），
由独立协程 _send_loop() 消费发送。
"""

import asyncio
import logging
from typing import Dict, Any, Optional

from fastapi import WebSocket

logger = logging.getLogger(__name__)

# 队列容量上限，防止内存无限增长
MAX_QUEUE_SIZE = 256


class SendQueue:
    """
    WebSocket 发送队列

    职责：
    1. 维护一个 asyncio.Queue，所有发送方将消息入队
    2. 独立的 _send_loop() 协程串行消费队列中的消息
    3. 保证消息按入队顺序依次发送到 WebSocket

    入队采用同步方法 put_nowait()：
    - 无 await 点，调用时不会 yield 到事件循环
    - 多协程并发调用时，入队顺序严格等于 Python 执行顺序
    - 队列满时抛出 asyncio.QueueFull，由 enqueue() 捕获并丢弃消息

    生命周期：
    - start(): 启动消费者协程
    - stop(): 优雅停止，等待队列清空后关闭
    - stop_immediate(): 立即停止，不等待队列清空

    使用示例:
        queue = SendQueue(websocket)
        await queue.start()

        queue.enqueue({"type": "state_full", ...})

        await queue.stop()
    """

    def __init__(self, websocket: WebSocket, max_size: int = MAX_QUEUE_SIZE):
        """
        初始化发送队列

        Args:
            websocket: FastAPI WebSocket 连接（仅用于发送）
            max_size: 队列最大容量
        """
        self._websocket = websocket
        self._queue: asyncio.Queue[Dict[str, Any]] = asyncio.Queue(maxsize=max_size)
        self._send_task: Optional[asyncio.Task] = None
        self._is_running = False
        # 丢弃消息计数器（用于监控）
        self._dropped_count: int = 0

    # ========== 生命周期 ==========

    async def start(self) -> None:
        """启动消费者协程"""
        if self._is_running:
            return
        self._is_running = True
        self._send_task = asyncio.create_task(self._send_loop())
        logger.debug("SendQueue started")

    async def stop(self) -> None:
        """
        优雅停止：等待队列中已有消息全部发送完毕后关闭

        步骤：
        1. 设置 _is_running=False，阻止新消息入队
        2. 等待队列清空（已入队的消息全部发送）
        3. 放入哨兵 None 通知消费者退出
        4. 等待消费者协程结束
        """
        if not self._is_running:
            return
        self._is_running = False

        # 等待队列清空（给一个合理的超时时间）
        try:
            await asyncio.wait_for(self._queue.join(), timeout=5.0)
        except asyncio.TimeoutError:
            logger.warning("SendQueue stop timed out waiting for queue to drain")

        # 放入哨兵，通知消费者退出
        # 注意：哨兵使用 put_nowait，因为此时已无竞争（_is_running=False 阻止了新入队）
        try:
            self._queue.put_nowait(None)
        except asyncio.QueueFull:
            logger.warning("SendQueue stop: queue full, cannot insert sentinel")

        if self._send_task:
            try:
                await self._send_task
            except asyncio.CancelledError:
                pass
            self._send_task = None

        if self._dropped_count > 0:
            logger.warning("SendQueue stopped: %d messages were dropped during lifetime", self._dropped_count)
        logger.debug("SendQueue stopped")

    async def stop_immediate(self) -> None:
        """
        立即停止：取消消费者协程，丢弃队列中未发送的消息

        适用于连接异常断开场景。
        """
        if not self._is_running:
            return
        self._is_running = False

        if self._send_task and not self._send_task.done():
            self._send_task.cancel()
            try:
                await self._send_task
            except asyncio.CancelledError:
                pass
            self._send_task = None

        if self._dropped_count > 0:
            logger.warning("SendQueue stopped immediately: %d messages were dropped during lifetime", self._dropped_count)
        logger.debug("SendQueue stopped immediately")

    # ========== 消息入队（同步方法）==========

    def enqueue(self, message: Dict[str, Any]) -> bool:
        """
        将消息放入发送队列（同步方法，无 await）

        使用 put_nowait() 确保原子性入队：
        - 队列未满时立即插入，无 yield 点
        - 队列满时抛出 QueueFull，捕获后丢弃消息

        Args:
            message: 要发送的消息字典

        Returns:
            bool: True 表示入队成功，False 表示消息被丢弃
        """
        if not self._is_running:
            logger.warning("SendQueue not running, message dropped: %s", message.get("type"))
            return False

        try:
            self._queue.put_nowait(message)
            return True
        except asyncio.QueueFull:
            self._dropped_count += 1
            logger.warning(
                "SendQueue full (%d/%d), message dropped: %s (total dropped: %d)",
                self._queue.qsize(), self._queue.maxsize,
                message.get("type"), self._dropped_count
            )
            return False

    @property
    def is_running(self) -> bool:
        return self._is_running

    @property
    def queue_size(self) -> int:
        return self._queue.qsize()

    @property
    def dropped_count(self) -> int:
        return self._dropped_count

    # ========== 消费者协程 ==========

    async def _send_loop(self) -> None:
        """
        消息发送循环

        持续从队列中取消息并通过 WebSocket 发送。
        遇到哨兵值 None 时退出循环。
        发送失败时记录错误并继续（不退出，因为可能是临时网络波动）。
        """
        logger.debug("SendQueue _send_loop started")

        while self._is_running:
            try:
                message = await self._queue.get()

                # 哨兵值，退出循环
                if message is None:
                    self._queue.task_done()
                    break

                try:
                    await self._websocket.send_json(message)
                except Exception as e:
                    # 发送失败：记录错误但不退出循环
                    # 可能原因：连接暂时不可用、网络波动等
                    # 如果是连接已关闭，后续的 send_json 会持续失败
                    # 最终由调用方检测并调用 stop()/stop_immediate()
                    logger.error("SendQueue send failed: %s", e)

                self._queue.task_done()

            except asyncio.CancelledError:
                logger.debug("SendQueue _send_loop cancelled")
                break
            except Exception as e:
                logger.error("SendQueue _send_loop error: %s", e)
                # 继续循环，不因单个异常退出

        logger.debug("SendQueue _send_loop ended")
```

### 3.3 与 Bricks DevTools 共用的设计

Bricks 包中的 `WebSocketHandler`（`python-package/aiga-bricks/aiga_bricks/devtools/websocket_handler.py`）存在相同问题，但**不直接引入 `SendQueue` 类**。原因是 Bricks 包发布到 PyPI，需要保持轻量。替代方案：在 `WebSocketHandler` 内部内联一个简化的队列逻辑（详见第七节）。

---

## 四、后端修改清单

### 4.1 `backend/app/core/room_manager.py`

| 修改点 | 当前行为 | 目标行为 |
|--------|----------|----------|
| `connections` 类型 | `Dict[str, WebSocket]` | `Dict[str, SendQueue]` |
| `add_connection()` | 接收 `WebSocket`，直接存储 | 接收 `WebSocket`，创建 `SendQueue(ws)`，`await sq.start()`，存储 `SendQueue` |
| `remove_connection()` | `pop` WebSocket，`await ws.close()` | `pop` SendQueue，`await sq.stop_immediate()` |
| `stop()` | 遍历关闭所有 WebSocket | 遍历停止所有 SendQueue |
| `send_to()` | 查找 WebSocket，直接 `send_json()` | 查找 SendQueue，`sq.enqueue()`（同步调用） |
| `broadcast()` | `asyncio.gather` 多个 `send_to()` | 不变（底层 `send_to` 改为同步 enqueue） |
| `is_connected()` | `player_id in self.connections` | 不变 + 检查 `sq.is_running` |

**详细代码变更**:

```python
# ===== 导入新增 =====
from app.core.send_queue import SendQueue

# ===== 类型变更 =====
# 原: self.connections: Dict[str, WebSocket] = {}
self.connections: Dict[str, SendQueue] = {}

# ===== add_connection 变更 =====
async def add_connection(self, player_id: str, websocket: WebSocket) -> SendQueue:
    if player_id in self.connections:
        await self.remove_connection(player_id, "replaced")

    # 创建并启动发送队列
    send_queue = SendQueue(websocket)
    await send_queue.start()

    self.connections[player_id] = send_queue

    await self.message_bus.publish_player_joined(
        self.game_id, player_id, "connected"
    )
    logger.info(f"Player {player_id} connected to game {self.game_id}")

    return send_queue  # 返回给 Handler，供消息循环使用

# ===== remove_connection 变更 =====
async def remove_connection(self, player_id: str, reason: str = "unknown") -> None:
    if player_id not in self.connections:
        return

    send_queue = self.connections.pop(player_id)

    # 立即停止发送队列
    await send_queue.stop_immediate()

    await self.message_bus.publish_player_left(
        self.game_id, player_id, reason
    )
    logger.info(f"Player {player_id} disconnected from game {self.game_id}: {reason}")

# ===== stop 变更 =====
async def stop(self) -> None:
    if not self._is_running:
        return
    self._is_running = False

    for player_id in list(self.connections.keys()):
        await self.remove_connection(player_id, "room_closed")

    logger.info(f"Room manager stopped for game {self.game_id}")

# ===== send_to 变更 =====
async def send_to(self, player_id: str, message: Dict[str, Any]) -> bool:
    if player_id not in self.connections:
        return False

    send_queue = self.connections[player_id]
    return send_queue.enqueue(message)  # 同步方法，无 await

# ===== is_connected 变更 =====
def is_connected(self, player_id: str) -> bool:
    return player_id in self.connections and self.connections[player_id].is_running
```

### 4.2 `backend/app/api/websocket/protocol.py`

**所有以 `websocket: WebSocket` 为参数的函数，改为接受 `SendQueue`**。

| 函数 | 参数变化 | 内部变化 |
|------|----------|----------|
| `handle_common_message()` | `websocket: WebSocket` → `send_queue: SendQueue` | 内部转发调用均使用 `send_queue` |
| `handle_ping()` | `websocket: WebSocket` → `send_queue: SendQueue` | `websocket.send_json()` → `send_queue.enqueue()`（同步） |
| `handle_state_request()` | `websocket: WebSocket` → `send_queue: SendQueue` | `websocket.send_json()` → `send_queue.enqueue()`（同步） |
| `send_error()` | `websocket: WebSocket` → `send_queue: SendQueue` | `websocket.send_json()` → `send_queue.enqueue()`（同步） |
| `handle_game_event()` | `websocket: WebSocket` → `send_queue: SendQueue` | `send_error()` 调用传入 `send_queue` |
| `safe_send()` | `websocket: WebSocket` → `send_queue: SendQueue` | `websocket.send_json()` → `send_queue.enqueue()`（同步） |

**导入新增**:
```python
from app.core.send_queue import SendQueue
```

**典型变更示例**:
```python
# 原
async def handle_ping(websocket: WebSocket, payload: Dict[str, Any]) -> None:
    ...
    await websocket.send_json(pong_message)

# 改
async def handle_ping(send_queue: SendQueue, payload: Dict[str, Any]) -> None:
    ...
    send_queue.enqueue(pong_message)  # 同步方法，无 await
```

### 4.3 `backend/app/api/websocket/player_handler.py`

| 修改点 | 当前行为 | 目标行为 |
|--------|----------|----------|
| `room_manager.add_connection()` 返回值 | 不关心返回值 | 接收返回的 `SendQueue` |
| `websocket.send_json(auth_message)` | 直接发送 | `send_queue.enqueue(auth_message)` |
| `_send_initial_state()` | 参数 `websocket: WebSocket` | 参数 `send_queue: SendQueue` |
| 消息循环中的 `handle_common_message()` | 传入 `websocket` | 传入 `send_queue` |
| 消息循环中的 `handle_game_event()` | 传入 `websocket` | 传入 `send_queue` |
| 消息循环中的 `send_error()` | 传入 `websocket` | 传入 `send_queue` |
| 保留 `websocket` 引用 | — | **保留**：消息循环中仍需要 `websocket.receive_text()` |

**关键代码变更**:
```python
async def player_websocket_handler(
    websocket: WebSocket,
    game_id: str,
    user_id: str,
    game_session: GameSession
) -> None:
    room_manager = game_session.room_manager

    # ... 数据库查询、add_player ...

    # 2. 添加到 RoomManager，获取 SendQueue
    send_queue = await room_manager.add_connection(player_id, websocket)
    #    ↑ 现在返回 SendQueue 实例

    # 发送认证成功事件
    send_queue.enqueue(auth_message)

    # 发送初始全量状态
    await _send_initial_state(send_queue, game_session)

    # 消息循环
    while True:
        data = await websocket.receive_text()   # ← 仍用原始 websocket 接收
        # ... 解析 ...
        handled = await handle_common_message(
            send_queue, game_session, player_id, msg_type, payload  # ← send_queue
        )
        # ... 其他发送均用 send_queue ...

async def _send_initial_state(send_queue: SendQueue, game_session: GameSession) -> None:
    full_message = game_session.state_sync.generate_full_message()
    send_queue.enqueue(full_message)
```

### 4.4 `backend/app/api/websocket/agent_handler.py`

与 `player_handler.py` 完全对称的修改模式，不再赘述。

### 4.5 `backend/app/api/websocket/viewer_handler.py`

与 `player_handler.py` 完全对称的修改模式，不再赘述。

### 4.6 `backend/app/core/game_manager.py`

**无需修改**。`GameSession._on_state_changed()` 和 `_send_game_event()` 通过 `room_manager.broadcast()` / `room_manager.send_to()` 发送，这些方法内部已改为 `enqueue()`，调用方无感知。

---

## 五、修改影响总览（后端）

### 5.1 文件变更清单

| 文件 | 操作 | 变更程度 |
|------|------|----------|
| `backend/app/core/send_queue.py` | **新建** | 新增 `SendQueue` 类（`enqueue()` 为同步方法，使用 `put_nowait`，约 180 行） |
| `backend/app/core/room_manager.py` | **修改** | `connections` 类型变更，`add/remove/send/stop` 方法改写 |
| `backend/app/api/websocket/protocol.py` | **修改** | 6 个函数签名变更（`WebSocket` → `SendQueue`），内部 `send_json()` → `enqueue()` |
| `backend/app/api/websocket/player_handler.py` | **修改** | `add_connection` 接收返回值，消息循环中发送均改用 `send_queue` |
| `backend/app/api/websocket/agent_handler.py` | **修改** | 同上 |
| `backend/app/api/websocket/viewer_handler.py` | **修改** | 同上 |
| `backend/app/core/game_manager.py` | **不变** | `broadcast()` / `send_to()` 调用方无感知 |

### 5.2 不需要修改的文件

| 文件 | 原因 |
|------|------|
| `backend/app/core/message_bus.py` | 与 WebSocket 发送无关，仅事件发布 |
| `backend/app/core/state_sync.py` | 只生成消息体，不负责发送 |
| `backend/app/core/game_loader.py` | 与发送无关 |
| `backend/main.py` | 生命周期管理不变 |
| `backend/app/api/routes/*.py` | REST API 不涉及 WebSocket |
| `backend/app/models/messages.py` | 消息格式定义不变 |

---

## 六、时序保证分析

### 6.1 改造前（问题场景）

```
Handler 协程                      Callback 协程
    │                                  │
    ├─ send_json(pong) ────await────── ├─ send_json(state_delta)
    │  (事件循环可能在 await 点       │  (两个协程竞争 WS 的 send)
    │   切换到 Callback 协程)          │
    │                                  │
    ▼                                  ▼
        实际 TCP 帧到达顺序：不可预测！
```

### 6.2 改造后（保证顺序）

```
Handler 协程                      Callback 协程
    │                                  │
    ├─ enqueue(pong) ──同步返回──      ├─ enqueue(state_delta) ──同步返回──
    │  (put_nowait 无 yield，       │  (put_nowait 无 yield，
    │   原子性插入队列)              │   原子性插入队列)
    │                                  │
    ▼                                  ▼
         ┌─────────────────────────────┐
         │     asyncio.Queue           │
         │  [pong, state_delta, ...]   │
         │  严格 FIFO 顺序             │
         │  put_nowait 保证原子插入     │
         └──────────────┬──────────────┘
                        │
                        ▼
              _send_loop() 消费者协程
              按入队顺序依次取消息
              send_json(pong)
              send_json(state_delta)
                        │
                        ▼
         TCP 帧到达顺序：严格等于入队顺序 ✅
```

### 6.3 为什么 `put_nowait` 能保证顺序

在 asyncio 单线程事件循环中：

1. 协程 A 执行 `queue.put_nowait(msg1)` — 这是纯 Python 调用，无 `await`，**不会被事件循环打断**
2. 协程 B 执行 `queue.put_nowait(msg2)` — 同样无 yield
3. 事件循环按调度顺序执行两个协程的代码片段，哪个先运行到 `put_nowait` 调用，其消息就先入队
4. 因为 `put_nowait` 是原子操作（asyncio.Queue 的 `put_nowait` 在单线程下本质是一系列 Python 字节码的连续执行），**不存在"A 入队一半被 B 打断"的情况**
5. 对比 `await put()`：即使队列未满，`put()` 内部可能因通知 `get()` 等待者而 yield，此时事件循环可能切换到另一个协程的 `put()`，导致入队顺序不确定

| 场景 | 行为 |
|------|------|
| 队列满（256 条） | `put_nowait()` 抛出 `QueueFull`，`enqueue()` 返回 False，消息被丢弃并记录警告日志 |
| 连接断开 | `_send_loop()` 中 `send_json()` 抛出异常，记录日志后继续（不退出循环），由外部调用 `stop_immediate()` |
| 优雅关闭 | `stop()` 先设置 `_is_running=False` 阻止新入队，再等待队列清空，保证已入队消息不丢失 |
| 异常关闭 | `stop_immediate()` 取消协程，不等待 |
| Handler 异常退出 | `finally` 块中 `room_manager.remove_connection()` 触发 `stop_immediate()` |
| 队列满持续丢弃 | `_dropped_count` 计数器记录，在 `stop()`/`stop_immediate()` 时报告 |

---

## 七、Bricks DevTools 包改造

### 7.1 现状

`python-package/aiga-bricks/aiga_bricks/devtools/websocket_handler.py` 中的 `WebSocketHandler`:

- `send_message()` 直接 `await self._websocket.send_json(message)`（[L167](file:///c:/Users/Darksky/Desktop/Ds_Projects/FullStack/ai-game-arena/python-package/aiga-bricks/aiga_bricks/devtools/websocket_handler.py#L167)）
- `send_error()` 调用 `send_message()`（[L185](file:///c:/Users/Darksky/Desktop/Ds_Projects/FullStack/ai-game-arena/python-package/aiga-bricks/aiga_bricks/devtools/websocket_handler.py#L185)）
- `_receive_loop()` 使用 `self._websocket.receive_text()`（[L112](file:///c:/Users/Darksky/Desktop/Ds_Projects/FullStack/ai-game-arena/python-package/aiga-bricks/aiga_bricks/devtools/websocket_handler.py#L112)）
- 仅单连接场景，但 `ServerRunner` 的多个回调可能同时触发 `send_message()`

### 7.2 改造方案

由于 Bricks 是独立包，不引入后端 `SendQueue` 类，而是在 `WebSocketHandler` 内部**内联简化队列**：

```python
# websocket_handler.py 变更

import asyncio
import logging
from typing import Any, Dict, Optional, List

from fastapi import WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)

EventHandler = Callable[[Dict[str, Any]], Awaitable[Any]]

MAX_QUEUE_SIZE = 256


class WebSocketHandler:
    def __init__(self):
        self._websocket: Optional[WebSocket] = None
        self._is_connected = False

        # 新增：发送队列（使用 put_nowait 同步入队）
        self._send_queue: asyncio.Queue[Optional[Dict[str, Any]]] = asyncio.Queue(
            maxsize=MAX_QUEUE_SIZE
        )
        self._send_task: Optional[asyncio.Task] = None
        self._dropped_count: int = 0

        self._event_listeners: Dict[str, List[EventHandler]] = defaultdict(list)

    async def handle_connection(self, websocket: WebSocket) -> None:
        if self._is_connected:
            await websocket.close(code=1008, reason="Only one client allowed")
            return

        self._websocket = websocket
        self._is_connected = True

        # 启动发送消费者
        self._send_task = asyncio.create_task(self._send_loop())

        await websocket.accept()
        logger.info("DevTool WebSocket connected")

        try:
            await self._receive_loop()
        except WebSocketDisconnect:
            logger.info("DevTool WebSocket disconnected")
        except Exception as e:
            logger.exception(f"WebSocket error: {e}")
        finally:
            self._is_connected = False

            # 停止发送循环
            if self._send_task and not self._send_task.done():
                self._send_task.cancel()
                try:
                    await self._send_task
                except asyncio.CancelledError:
                    pass
                self._send_task = None

            if self._dropped_count > 0:
                logger.warning("WebSocketHandler: %d messages dropped during lifetime", self._dropped_count)
            self._websocket = None

    def send_message(self, message: Dict[str, Any]) -> None:
        """发送消息（同步入队，put_nowait 无 yield）"""
        if not self._is_connected:
            logger.warning("Cannot send message: WebSocket not connected")
            return
        try:
            self._send_queue.put_nowait(message)
        except asyncio.QueueFull:
            self._dropped_count += 1
            logger.warning(
                "Send queue full (%d/%d), message dropped: %s (total dropped: %d)",
                self._send_queue.qsize(), self._send_queue.maxsize,
                message.get("type"), self._dropped_count
            )

    def send_error(self, code: str, message: str) -> None:
        """发送错误消息（同步入队）"""
        self.send_message({
            "type": "error",
            "payload": {"code": code, "message": message}
        })

    async def _send_loop(self) -> None:
        """消息发送循环（消费者）"""
        logger.debug("WebSocketHandler _send_loop started")
        while self._is_connected:
            try:
                message = await self._send_queue.get()
                if message is None:
                    self._send_queue.task_done()
                    break
                if self._websocket:
                    await self._websocket.send_json(message)
                self._send_queue.task_done()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.exception(f"_send_loop error: {e}")
        logger.debug("WebSocketHandler _send_loop ended")
```

### 7.3 Bricks 修改清单

| 文件 | 操作 | 变更程度 |
|------|------|----------|
| `python-package/aiga-bricks/aiga_bricks/devtools/websocket_handler.py` | **修改** | 新增 `_send_queue`、`_send_task`、`_send_loop()`、`_dropped_count`；`send_message()` 改为同步 `put_nowait()`；`send_error()` 改为同步 |

`server_runner.py`、`renderer_runner.py` 等调用方**需要小幅修改**：`send_message()` 从 `async def` 变为 `def`，所有调用点移除 `await`：

```python
# server_runner.py / renderer_runner.py 原调用
await self._ws_handler.send_message({...})

# 改为（移除 await）
self._ws_handler.send_message({...})
```

`send_error()` 同理：`await send_error(...)` → `send_error(...)`。

---

## 八、测试要点

### 8.1 单元测试

| 测试场景 | 验证点 |
|----------|--------|
| 单协程发送 1000 条消息 | 消息到达顺序与发送顺序一致 |
| 5 个协程并发发送 200 条消息 | 所有消息按 enqueue 顺序到达 |
| 队列满时的背压行为 | enqueue 返回 False，消息被丢弃，记录警告日志 |
| `stop()` 优雅关闭 | 已入队消息全部发送完毕 |
| `stop_immediate()` 立即关闭 | 剩余消息被丢弃 |
| 连接断开后 enqueue | 返回 False，不抛异常 |
| `_send_loop()` 中 send 失败 | 记录日志，不退出循环 |
| 发送过程中 `asyncio.CancelledError` | 正确清理资源 |
| `put_nowait` 并发入队顺序 | 10 协程各发 100 条，出队顺序 == 各协程消息按执行顺序正确交错 |
| 队列满后恢复 | 丢弃一批消息后消费者清空队列，后续 `enqueue()` 恢复成功 |
| `_dropped_count` 累计 | stop 时报告丢弃总数 |

### 8.2 集成测试

| 测试场景 | 验证点 |
|----------|--------|
| 玩家加入 → 收到 state_full | 单条消息正常 |
| 游戏中 ping → 收到 pong | Handler 路径消息正常 |
| 游戏中状态变化 → 收到 state_delta | Callback 路径消息正常 |
| 同时 ping + 状态变化 | pong 和 state_delta 按顺序到达 |
| 玩家断线重连 → 收到 state_full | 重连后消息正常 |
| 3 玩家 + 1 观众同时在线 | 所有连接消息独立排队，互不干扰 |
| 快速连续 50 次状态变化 | 所有 state_delta 按版本号顺序到达 |
| 游戏结束 + 所有玩家断开 | SendQueue 全部正确关闭，无资源泄漏 |

### 8.3 压力测试

| 测试场景 | 参数 |
|----------|------|
| 10 个游戏房间，每房间 4 个连接 | 验证 40 个 SendQueue 独立运行 |
| 每连接每秒 100 条消息入队 | 验证队列消费能力 |
| 长时间运行 1 小时 | 验证无内存泄漏（队列大小稳定） |

---

## 九、实施步骤

| 步骤 | 内容 | 预计影响 |
|------|------|----------|
| **Step 1** | 新建 `backend/app/core/send_queue.py`，编写 `SendQueue` 类 | 零影响（新文件） |
| **Step 2** | 修改 `backend/app/core/room_manager.py`，将 `WebSocket` 替换为 `SendQueue` | `RoomManager` 接口变化 |
| **Step 3** | 修改 `backend/app/api/websocket/protocol.py`，函数签名 `WebSocket` → `SendQueue` | `protocol.py` 调用方需同步更新 |
| **Step 4** | 修改 `player_handler.py`，消息循环使用 `SendQueue` | 单文件 |
| **Step 5** | 修改 `agent_handler.py`（与 Step 4 对称） | 单文件 |
| **Step 6** | 修改 `viewer_handler.py`（与 Step 4 对称） | 单文件 |
| **Step 7** | 修改 Bricks `websocket_handler.py`（内联发送队列，put_nowait）+ `server_runner.py` / `renderer_runner.py`（移除调用点 `await`） | 独立包 |
| **Step 8** | 运行现有测试，验证没有回归 | — |
| **Step 9** | 编写 / 补充队列相关的单元测试 | — |
| **Step 10** | 集成测试 + 压力测试 | — |

---

## 十、潜在风险与缓解

| 风险 | 缓解措施 |
|------|----------|
| `SendQueue.enqueue()` 是同步方法，调用方无需 `await`。如果误加 `await` 会导致 TypeError（协程对象未被 awaited） | 代码审查确认所有调用点不使用 `await`。同步方法接口签名明确返回 `bool` |
| 队列容量 256 可能不够，满时消息被丢弃 | 初始值 256 为安全值（4 玩家 × 30 msg/s × 2s 缓冲 ≈ 240），可通过 `SendQueue.__init__` 的 `max_size` 参数调大。`_dropped_count` 监控丢弃率 |
| `put_nowait` 满时丢弃消息，可能丢失关键状态更新 | 状态同步设计为"最终一致性"：客户端有校验机制（`validation_request`），发现不一致时会主动请求 `state_full`。丢失的 delta 可通过后续全量同步补偿 |
| `stop()` 中 `join()` 超时 5 秒可能不够 | 已入队消息少（微秒级发送），5 秒为上限保护。可调大 |
| `_send_loop` 中持续 send 失败，队列堆积后消息丢弃 | `MAX_QUEUE_SIZE` 提供上限，堆积到上限后新消息被丢弃 + 报警，同时 `_dropped_count` 监控 |
| Bricks `WebSocketHandler` 改造后与原后端 `SendQueue` 行为不完全一致 | Bricks 场景简单（单连接），内联实现已足够。核心保证（FIFO 顺序 + put_nowait 同步入队）一致 |

---

*方案版本: 2026-05-05 (修订版：入队同步化 put_nowait)*
