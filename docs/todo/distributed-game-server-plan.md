# 分布式游戏服务器方案

## 一、当前架构分析

### 1.1 部署形态

当前为**单进程单体架构**，一个 uvicorn 进程承载所有游戏。

```
┌─────────────────────────────────────────────────────────┐
│                    FastAPI Server (uvicorn)              │
│                                                         │
│  main.py ── lifespan ──┐                               │
│                         │                               │
│  ┌──────────────────────▼──────────────────────────┐   │
│  │              GameManager (全局单例)               │   │
│  │                                                  │   │
│  │  self.games: Dict[str, GameSession]  ← 内存      │   │
│  │  self._game_factories: Dict        ← 内存        │   │
│  │                                                  │   │
│  │  ┌────────────── GameSession ───────────────┐   │   │
│  │  │  game: GameInterface (具体游戏逻辑)        │   │   │
│  │  │  state_sync: StateSync (状态版本/增量同步) │   │   │
│  │  │  room_manager: RoomManager (WS 连接管理)  │   │   │
│  │  │  players: List[GamePlayer]               │   │   │
│  │  │                                           │   │   │
│  │  │  ┌──────── RoomManager ────────┐         │   │   │
│  │  │  │  connections: Dict[str,     │         │   │   │
│  │  │  │    SendQueue]               │         │   │   │
│  │  │  │  SendQueue → asyncio.Queue  │         │   │   │
│  │  │  │    └── _send_loop()         │         │   │   │
│  │  │  └─────────────────────────────┘         │   │   │
│  │  └──────────────────────────────────────────┘   │   │
│  └─────────────────────────────────────────────────┘   │
│                                                         │
│  MessageBus (进程内发布/订阅)                             │
│  ┌──────────────────────────────────────────────────┐   │
│  │  _handlers: Dict[str, List[EventHandler]]        │   │
│  └──────────────────────────────────────────────────┘   │
│                                                         │
│  SQLite (aiosqlite) ── users表, api_keys表              │
│                                                         │
│  REST API:  /api/v1/games, /auth, /admin ...           │
│  WebSocket: /ws/player/{game_id}                       │
│             /ws/agent/{game_id}                         │
│             /ws/viewer/{game_id}                        │
└─────────────────────────────────────────────────────────┘
```

### 1.2 核心数据流（以玩家行动为例）

```
Client (WebSocket) ── game_event ──► manager.py (JWT 验证)
                                        │
                                        ▼
                                   player_handler.py
                                        │
                                        ▼
                                   GameSession.handle_game_event()
                                        │
                                        ├──► game.on_game_event()  (游戏逻辑)
                                        │         │
                                        │         ▼
                                        │    game.notify_state_changed()
                                        │         │
                                        │         ▼
                                        └──► _on_state_changed()
                                                  │
                                                  ├── state_sync.update_state()   (版本+1)
                                                  ├── state_sync.generate_delta()  (JSON Patch)
                                                  │
                                                  └── room_manager.broadcast()
                                                           │
                                                           ▼
                                                  SendQueue.enqueue(msg) × N
                                                           │
                                                           ▼
                                                  _send_loop() → WS send_json()
```

### 1.3 当前架构的优势

- **GameSession 内部完全隔离**：每个 GameSession 拥有独立的 StateSync、RoomManager、SendQueue 列表
- **一个进程承载多个游戏**：`GameManager.games: Dict[str, GameSession]`，已是"进程级虚拟化"
- **GameInterface 抽象清晰**：游戏逻辑通过统一接口与框架交互
- **代码量小、改动友好**：核心约 2000 行，改动范围可控

### 1.4 阻碍分布式的关键点

| # | 问题 | 位置 | 影响 |
|---|------|------|------|
| 1 | GameManager 使用内存 Dict 存储所有游戏 | `game_manager.py` | 无法跨节点共享游戏会话 |
| 2 | RoomManager 的 WebSocket 连接绑定进程 | `room_manager.py` | `self.connections` 是内存 dict |
| 3 | MessageBus 是进程内实现 | `message_bus.py` | `self._handlers` 是内存 dict |
| 4 | StateSync 状态完全在内存中 | `state_sync.py` | `self._state` 无法跨节点恢复 |
| 5 | SendQueue 持有原始 WebSocket 对象 | `send_queue.py` | `self._websocket` 无法序列化 |
| 6 | SQLite 不适用于多节点并发 | `database.py` | 单文件、无分布式锁 |

---

## 二、分布式架构设计

### 2.1 核心决策：一个 Pod = 一个 Backend App（运行多个游戏）

**明确结论：一个 Pod 运行完整的 GameManager 实例，承载多个 GameSession。**

理由：
- 现有架构就是为此设计的：`GameManager.games: Dict[str, GameSession]`
- GameSession 之间已经充分隔离（独立的状态同步、连接管理、事件循环）
- 如果一 Pod 一游戏，创建游戏需要拉起 Pod（5-30秒），完全不可接受
- 进程内实例化 GameSession 是毫秒级的
- 100 个游戏可能只需要 3-5 个 Pod，资源利用率极高

```
K8s 层              应用层
───────             ───────

Deployment          → 对应整个 GameManager 进程
  Pod-1             →  GameManager 实例
    ├─ Game-001        ├─ GameSession(StateSync + RoomManager)
    ├─ Game-002        ├─ GameSession(...)
    └─ Game-003        └─ GameSession(...)
    
  Pod-2             →  另一个 GameManager 实例
    ├─ Game-004        ├─ GameSession(...)
    └─ Game-005        └─ GameSession(...)

Redis               →  game_id → pod_id 路由映射
HPA                 →  基于 CPU / 内存 / 每 Pod 活跃游戏数
```

### 2.2 核心原则

**原则一：游戏亲和性（Game Affinity）**
- 每个 `game_id` 同一时刻只在一个 Pod 上运行
- 该游戏所有玩家的 WebSocket 连接必须路由到该 Pod
- 由 Redis 维护 `game_id → pod_id` 映射

**原则二：最小侵入改造**
- `GameInterface` — 零改动
- `GameSession` — 内部逻辑零改动
- `GameManager` — 增加分布式感知层
- `RoomManager` — 连接管理不变（每个 Pod 只管理本地连接）

**原则三：渐进式迁移**
- 第一步：数据库迁移（SQLite → PostgreSQL，单节点运行）
- 第二步：引入 Redis 路由层 + 跨节点游戏分发
- 第三步：MessageBus 桥接（Redis Pub/Sub）
- 第四步：K8s 部署 + 自动伸缩

### 2.3 K8s 部署架构

```
┌───────────────────────────────────────────────────────────────────┐
│                        Kubernetes Cluster                          │
│                                                                   │
│  ┌─────────────────────── Ingress ──────────────────────────────┐ │
│  │  nginx-ingress / Traefik                                     │ │
│  │  • TLS 终止                                                  │ │
│  │  • /api/* → game-backend Service                             │ │
│  │  • /ws/*  → game-backend Service (Session Affinity)          │ │
│  └───────────────────────────┬───────────────────────────────────┘ │
│                              │                                     │
│  ┌─────────────── Service: game-backend ────────────────────────┐ │
│  │  type: ClusterIP                                             │ │
│  │  sessionAffinity: ClientIP  ← K8s 原生粘性会话               │ │
│  │                                                               │ │
│  │  ┌──────────Pod──────────┐  ┌──────────Pod──────────┐       │ │
│  │  │  GameManager          │  │  GameManager          │       │ │
│  │  │  ┌─ Game-001          │  │  ┌─ Game-003          │       │ │
│  │  │  ├─ Game-002          │  │  ├─ Game-004          │       │ │
│  │  │  └─ ...               │  │  └─ ...               │       │ │
│  │  │                       │  │                       │       │ │
│  │  │  Liveness Probe  ⬤    │  │  Liveness Probe  ⬤    │       │ │
│  │  │  Readiness Probe ⬤    │  │  Readiness Probe ⬤    │       │ │
│  │  │  PreStop Hook    ⬤    │  │  PreStop Hook    ⬤    │       │ │
│  │  └───────────┬───────────┘  └───────────┬───────────┘       │ │
│  └──────────────┼──────────────────────────┼───────────────────┘ │
│                 │                          │                      │
│                 │    ┌─────────────────────▼────────────────┐    │
│                 └────┤     Redis (StatefulSet)              │    │
│                      │                                      │    │
│                      │  aiga:game_routing → game_id:pod_id  │    │
│                      │  aiga:events       → 跨 Pod Pub/Sub  │    │
│                      │  aiga:game_state:* → 游戏状态快照    │    │
│                      └──────────────────────┬───────────────┘    │
│                                             │                    │
│                      ┌──────────────────────▼───────────────┐    │
│                      │  PostgreSQL (StatefulSet / Cloud SQL) │    │
│                      │                                       │    │
│                      │  users, api_keys, game_records        │    │
│                      └───────────────────────────────────────┘    │
│                                                                   │
│  ┌──────────────── HPA ───────────────────────────────────────┐  │
│  │  game-backend Deployment                                   │  │
│  │  minReplicas: 2, maxReplicas: 10                           │  │
│  │  metrics:                                                   │  │
│  │    - active_game_sessions (自定义 Prometheus 指标)          │  │
│  │    - cpu_utilization (80%)                                  │  │
│  └────────────────────────────────────────────────────────────┘  │
└───────────────────────────────────────────────────────────────────┘
```

---

## 三、代码改造方案

### 3.1 新增模块

```
backend/
├── app/
│   ├── core/
│   │   ├── game_manager.py         ← 修改：增加排空状态 + 分布式感知
│   │   ├── router.py                ← 新增：分布式路由器
│   │   ├── redis_client.py          ← 新增：Redis 连接管理
│   │   ├── message_bus.py           ← 修改：增加 Redis Pub/Sub 桥接
│   │   ├── state_store.py           ← 新增：游戏状态 Redis 快照（可选）
│   │   └── metrics.py               ← 新增：Prometheus 自定义指标
│   └── api/
│       ├── routes/
│       │   ├── games.py             ← 修改：创建游戏时注册 Redis 路由
│       │   └── admin.py             ← 修改：新增 /drain, /shutdown 端点
│       └── websocket/
│           └── manager.py           ← 修改：跨节点重定向处理
```

### 3.2 DistributedRouter（核心新增模块）

负责游戏到节点的映射，是分布式改造最核心的模块。

```python
# app/core/router.py

import json
import logging
import time
from typing import Optional
import redis.asyncio as redis

logger = logging.getLogger(__name__)

GAME_ROUTING_KEY = "aiga:game_routing"        # Hash: game_id → node_id
NODE_INFO_KEY = "aiga:node_info"              # Hash: node_id → {host,port,last_heartbeat}

class DistributedRouter:
    """
    分布式路由器

    职责：
    1. 维护 game_id → node_id 的路由映射（Redis Hash）
    2. 节点注册与心跳检测
    3. 游戏创建时原子分配节点
    4. 查找游戏所在节点
    """

    def __init__(
        self,
        redis_client: redis.Redis,
        node_id: str,
        node_host: str,
        node_port: int,
    ):
        self._redis = redis_client
        self.node_id = node_id
        self.node_host = node_host
        self.node_port = node_port

    # ========== 节点注册 ==========

    async def register_node(self) -> None:
        """注册当前节点信息到 Redis"""
        await self._redis.hset(
            NODE_INFO_KEY,
            self.node_id,
            json.dumps({
                "host": self.node_host,
                "port": self.node_port,
                "registered_at": int(time.time()),
            })
        )
        logger.info(f"Node {self.node_id} registered at {self.node_host}:{self.node_port}")

    async def unregister_node(self) -> None:
        """注销当前节点"""
        await self._redis.hdel(NODE_INFO_KEY, self.node_id)
        logger.info(f"Node {self.node_id} unregistered")

    # ========== 游戏路由 ==========

    async def assign_game_to_node(self, game_id: str) -> bool:
        """
        将游戏原子分配到当前节点

        使用 HSETNX 保证：只有 game_id 不存在时才设置，防止多节点竞争。
        """
        was_set = await self._redis.hsetnx(GAME_ROUTING_KEY, game_id, self.node_id)
        if was_set:
            logger.info(f"Game {game_id} assigned to node {self.node_id}")
        return was_set

    async def get_game_node(self, game_id: str) -> Optional[str]:
        """查询游戏所在节点"""
        result = await self._redis.hget(GAME_ROUTING_KEY, game_id)
        return result.decode() if result else None

    async def get_game_node_info(self, game_id: str) -> Optional[dict]:
        """查询游戏所在节点的连接信息（host + port）"""
        node_id = await self.get_game_node(game_id)
        if not node_id:
            return None
        info = await self._redis.hget(NODE_INFO_KEY, node_id)
        return json.loads(info) if info else None

    async def remove_game_route(self, game_id: str) -> None:
        """移除游戏路由（游戏销毁时调用）"""
        await self._redis.hdel(GAME_ROUTING_KEY, game_id)

    async def is_game_local(self, game_id: str) -> bool:
        """判断游戏是否在当前节点"""
        node_id = await self.get_game_node(game_id)
        return node_id == self.node_id

    async def get_node_game_count(self, node_id: Optional[str] = None) -> int:
        """获取指定节点上的游戏数量（默认当前节点）"""
        target = node_id or self.node_id
        count = 0
        # 扫描所有路由（游戏量不大时可用，大规模建议另维护计数器）
        all_routes = await self._redis.hgetall(GAME_ROUTING_KEY)
        for _, nid in all_routes.items():
            if nid.decode() == target:
                count += 1
        return count
```

### 3.3 GameManager 改造

改动集中在 `create_game` 和 `destroy_game`，增加分布式路由注册/清理。核心游戏逻辑不变。

```python
# app/core/game_manager.py 改造要点

class GameManager:
    def __init__(self, ..., router: Optional[DistributedRouter] = None):
        # ... 现有初始化 ...
        self._router = router
        self._draining = False

    # ========== 分布式生命周期 ==========

    def set_draining(self, value: bool) -> None:
        """标记节点正在排空（不再接受新游戏）"""
        self._draining = value
        logger.info(f"Node draining set to {value}")

    def is_draining(self) -> bool:
        return self._draining

    async def create_game(self, game_id, game_type, config, host_user_id, session_name=None):
        # ★ 新增：排空检查
        if self._draining:
            return None, {
                "code": "NODE_DRAINING",
                "message": "Node is draining, please retry on another node"
            }

        # ★ 新增：分布式路由注册
        if self._router:
            if not await self._router.assign_game_to_node(game_id):
                target = await self._router.get_game_node_info(game_id)
                if target:
                    return None, {
                        "code": "GAME_ON_OTHER_NODE",
                        "message": "Game already exists on another node",
                        "details": {"redirect_node": target}
                    }

        # ... 现有创建逻辑完整保留 ...

    async def destroy_game(self, game_id, reason="unknown"):
        # ... 现有销毁逻辑 ...

        # ★ 新增：清理 Redis 路由
        if self._router:
            await self._router.remove_game_route(game_id)

    async def drain_all_games(self):
        """
        排空所有游戏（K8s preStop hook 调用）

        步骤：
        1. 标记为 draining（不再接受新游戏）
        2. 通知所有现有游戏进入结束流程
        3. 清理 Redis 路由
        """
        self._draining = True
        for game_id in list(self.games.keys()):
            await self.destroy_game(game_id, reason="node_shutdown")

        if self._router:
            # 确保所有路由已清理
            await self._router.unregister_node()
```

### 3.4 WebSocket 跨节点重定向

当玩家/Agent 连接到一个 Pod，但游戏在其他 Pod 时，返回重定向信息。

```python
# app/api/websocket/manager.py 改造要点

async def _get_game_session(websocket, game_id):
    """获取游戏会话，如游戏在其他节点则发送重定向"""
    router = _game_manager._router

    if router:
        if not await router.is_game_local(game_id):
            target = await router.get_game_node_info(game_id)
            if target:
                redirect_msg = {
                    "type": "redirect",
                    "payload": {
                        "target_host": target["host"],
                        "target_port": target["port"],
                        "game_id": game_id
                    }
                }
                await websocket.send_json(redirect_msg)
                await websocket.close(code=4001, reason="GAME_ON_OTHER_NODE")
                return None

    return _game_manager.get_game(game_id)
```

### 3.5 MessageBus 跨节点桥接

让节点间的事件通知可以互通。主要是 `GAME_CREATED`、`GAME_DESTROYED` 等需要全局感知的事件。

```python
# app/core/message_bus.py 新增

class RedisMessageBridge:
    """
    Redis Pub/Sub 桥接
    
    将需要跨节点感知的本地事件发布到 Redis，
    同时订阅其他节点的事件并转发到本地 MessageBus。
    """

    REDIS_EVENT_CHANNEL = "aiga:events"

    def __init__(self, message_bus: MessageBus, redis_client, node_id: str):
        self._bus = message_bus
        self._redis = redis_client
        self._node_id = node_id
        self._pubsub = redis_client.pubsub()
        self._task = None

    async def start(self):
        await self._pubsub.subscribe(self.REDIS_EVENT_CHANNEL)
        self._task = asyncio.create_task(self._listen_loop())
        # 注册本地事件钩子
        self._bus.subscribe_all(self._on_local_event)

    async def _on_local_event(self, event: Event):
        """本地事件 → 发布跨节点关心的到 Redis"""
        cross_node_types = {
            EventType.GAME_CREATED.value,
            EventType.GAME_DESTROYED.value,
        }
        if event.type in cross_node_types:
            payload = json.dumps({
                "type": event.type,
                "data": event.data,
                "source_node": self._node_id,
            })
            await self._redis.publish(self.REDIS_EVENT_CHANNEL, payload)

    async def _listen_loop(self):
        """监听 Redis → 转发到本地 MessageBus"""
        async for message in self._pubsub.listen():
            if message["type"] == "message":
                data = json.loads(message["data"])
                if data.get("source_node") != self._node_id:
                    await self._bus.publish(Event(
                        type=data["type"],
                        data=data["data"],
                        source=data.get("source_node")
                    ))
```

### 3.6 优雅停机 API（K8s preStop 用）

```python
# app/api/routes/admin.py 新增

@router.post("/drain")
async def drain_node(game_manager=Depends(get_game_manager)):
    """
    标记节点排空状态
    
    调用后：
    - Readiness Probe 返回 503，Pod 从 Service 端点移除
    - 不再接受新游戏创建请求
    - 现有游戏继续运行直到自然结束
    """
    game_manager.set_draining(True)
    return {"status": "draining", "node_id": game_manager._router.node_id if game_manager._router else "unknown"}


@router.post("/shutdown")
async def shutdown_node(game_manager=Depends(get_game_manager)):
    """
    最终清理（preStop hook 在等待超时后调用）
    
    清理本节点所有游戏的路由信息。
    """
    await game_manager.drain_all_games()
    return {"status": "shutdown"}
```

### 3.7 Readiness Probe 适配

```python
# app/api/routes/health.py 改造

@router.get("/health/ready")
async def readiness(game_manager=Depends(get_game_manager)):
    """
    K8s Readiness Probe 端点
    
    当节点处于 draining 状态时返回 503，
    K8s 自动将 Pod 从 Service Endpoints 移除。
    """
    if game_manager.is_draining():
        raise HTTPException(status_code=503, detail="Node is draining")
    return {"status": "ready", "games": game_manager.count_games()}
```

### 3.8 Prometheus 自定义指标（HPA 用）

```python
# app/core/metrics.py (新增)

from prometheus_client import Gauge, generate_latest
from fastapi import Response

active_games = Gauge(
    'aiga_active_games',
    'Number of active game sessions on this node',
    ['node_id']
)

active_connections = Gauge(
    'aiga_active_connections',
    'Number of active WebSocket connections',
    ['node_id']
)

# GameManager 中更新指标：
# create_game() 时 → active_games.inc()
# destroy_game() 时 → active_games.dec()
# add_connection() 时 → active_connections.inc()
# remove_connection() 时 → active_connections.dec()
```

---

## 四、数据库迁移

### 4.1 SQLite → PostgreSQL

| 改造点 | 说明 |
|--------|------|
| Database 类 | 替换 `aiosqlite` 为 `asyncpg`，接口保持兼容 |
| 连接管理 | 使用 `asyncpg.create_pool()` 管理连接池 |
| Repository 层 | `UserRepository` / `ApiKeyRepository` 接口不变，内部 SQL 适配 |
| 迁移工具 | 使用 Alembic 管理 schema 版本 |

### 4.2 技术栈变更

```txt
# requirements.txt 新增

# === 分布式基础设施 ===
redis[hiredis]>=5.0.0           # Redis 客户端（路由表 + Pub/Sub）

# === 数据库升级 ===
asyncpg>=0.29.0                 # PostgreSQL 异步驱动

# === 序列化 ===
orjson>=3.9.0                   # 高性能 JSON 序列化（状态快照）

# === 监控指标（可选） ===
prometheus-client>=0.19.0       # Prometheus 指标暴露
```

---

## 五、改写与不改写的边界

### 完全不需要改动

| 模块 | 原因 |
|------|------|
| `GameInterface` | 抽象接口与节点无关 |
| `GameSession` 内部逻辑 | 状态同步、消息路由逻辑完全不变 |
| `StateSync` | 版本控制逻辑不变 |
| `RoomManager` | 只管理本 Pod 的 WebSocket 连接 |
| `SendQueue` | 只管理单连接的发送队列 |
| `GameLoader` | 动态加载逻辑不变 |
| `game_factory` | 工厂函数不变 |
| 所有游戏模块 (`games/`) | 零改动 |

### 需要改动的模块

| 模块 | 改动范围 | 改动量 |
|------|----------|--------|
| `GameManager` | 增加 `_router`、`_draining`、`drain_all_games()` | 约 50 行 |
| `create_game()` | 增加路由注册 + 排空检查 | 约 15 行 |
| `destroy_game()` | 增加路由清理 | 约 5 行 |
| `WebSocket manager.py` | `_get_game_session()` 增加跨节点重定向 | 约 15 行 |
| `MessageBus` | 增加 `RedisMessageBridge` | 约 60 行 |
| `health.py` | `/health/ready` 增加 draining 检查 | 约 10 行 |
| `admin.py` | 增加 `/drain`, `/shutdown` | 约 20 行 |
| `Database` | `aiosqlite` → `asyncpg` | 约 80 行 |

### 新增模块

| 模块 | 职责 | 代码量 |
|------|------|--------|
| `router.py` | `DistributedRouter`: Redis 路由表管理 | 约 100 行 |
| `redis_client.py` | Redis 连接池 + 健康检查 | 约 40 行 |
| `metrics.py` | Prometheus 指标暴露 | 约 30 行 |
| `state_store.py` | 游戏状态 Redis 快照（可选，故障恢复） | 约 60 行 |

**总计新增/改动代码：约 500 行**，相对于现有代码库改动量很小。

---

## 六、迁移路线图

| 阶段 | 内容 | 改动量 | 风险 | 可独立上线 |
|------|------|:--:|:--:|:--:|
| **Phase 1** | 数据库迁移 SQLite → PostgreSQL（保持单节点） | ⭐ 小 | 低 | ✓ |
| **Phase 2** | 引入 Redis + 实现 DistributedRouter | ⭐⭐ 中 | 低 | ✓ |
| **Phase 3** | GameManager 增加路由注册/清理 + 排空机制 | ⭐⭐ 中 | 中 | — |
| **Phase 4** | WebSocket 跨节点重定向 | ⭐ 小 | 低 | — |
| **Phase 5** | MessageBus Redis Pub/Sub 桥接 | ⭐ 小 | 低 | ✓ |
| **Phase 6** | K8s 部署（Deployment + Service + Ingress + HPA） | ⭐⭐ 中 | 中 | — |
| **Phase 7** | Prometheus 指标 + HPA 精准伸缩 | ⭐ 小 | 低 | ✓ |
| **Phase 8** | 游戏状态外存 + 故障恢复（可选） | ⭐⭐⭐ 大 | 中 | ✓ |

- Phase 1-2 可以先合入主干，用 Docker Compose 验证
- Phase 3-5 是核心分布式逻辑，但改动集中在框架层
- Phase 6 是基础设施部署，不涉及代码改动
- 每个 Phase 都保持向后兼容：`_router` 为 None 时退化为单节点模式
