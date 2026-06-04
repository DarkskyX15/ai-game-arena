<div align="center">

<img src="reactpie_with_bg.jpg" alt="ReactPie" width="200" />

# ReactPie

**Python 响应式状态管理框架，支持服务端/客户端增量同步。**

[![PyPI version](https://img.shields.io/pypi/v/reactpie)](https://pypi.org/project/reactpie/)
[![Python](https://img.shields.io/pypi/pyversions/reactpie)](https://pypi.org/project/reactpie/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../LICENSE)
[![Tests](https://img.shields.io/badge/tests-242%20passed-brightgreen)](#测试)

[English](../README.md) | 中文

</div>

---

## 简介

ReactPie 让游戏服务端的数据变更像切派一样——每次属性修改或容器操作只产生一小块精确的增量数据（delta），通过自研紧凑二进制协议序列化，经 WebSocket 实时推送给客户端，客户端自动重建出完全一致的状态镜像。

**零外部依赖，纯 Python 标准库实现。**

## 核心特性

- **字段级增量** — mutation 发生时即生成 delta，无需事后 diff 计算
- **响应式容器** — `RList` / `RDict` / `RSet` 自动包装原生容器，操作即同步
- **二进制协议** — 自研 TAG + zigzag + LEB128 编码，比 JSON 更紧凑
- **生命周期管理** — 引用计数驱动的自动 connect / disconnect / die
- **声明式回调** — `watch()` 监听字段变更，`on_create` / `on_delete` 管理实体生命周期

## 安装

```bash
pip install reactpie
```

开发模式：

```bash
git clone https://github.com/Darksky/ai-game-arena
cd ai-game-arena/python-package/reactpie
pip install -e ".[dev]"
```

## 快速开始

```python
import asyncio
from reactpie import ReactServer, ReactClient, RClass, reactive, watch

# ── 定义数据模型 ──

@router
class User(RClass):
    name = reactive(str, default="")
    hp = reactive(int, default=100)

    def __rinit__(self, name: str = ""):
        self.name = name

# ── 服务端 ──

server = ReactServer()
server.include_type(User)
server.append(router)

client = ReactClient()
client.include_type(User)

# ── 客户端监听 ──

@client.on_create(User)
def on_create(instance: User):
    print(f"Player created: {instance.name}")

    @watch(instance, "hp")
    def on_hp_change(inst, delta):
        print(f"{inst.name} HP: {inst.hp}")

# ── 运行 ──

async def main():
    async def runner():
        async for packet in server.serve():
            client.push(packet)

    task = asyncio.create_task(runner())

    user = User("Alice")
    server.collect(user)
    user.hp -= 20    # 客户端自动收到 HP 变更

    await asyncio.sleep(1)
    task.cancel()
    await server.wait_stop()

asyncio.run(main())
```

## 模块

| 模块 | 职责 |
|------|------|
| `reactpie.core` | 响应式基类、序列化协议、`watch()` 回调、上下文与路由 |
| `reactpie.server` | `ReactServer` — instant/batch 模式推送，`serve()` 异步生成器 |
| `reactpie.client` | `ReactClient` — 反序列化、状态镜像、生命周期回调 |

## API 概览

### RClass — 响应式数据模型

```python
from reactpie import RClass, reactive, reactive_self

class Player(RClass):
    hp = reactive(int, default=100)
    name = reactive(str, default="")
    inventory = reactive(list, default=[])   # 自动包装为 RList
    target = reactive_self()                 # 自引用

    def __rinit__(self, name: str = ""):     # 替代 __init__
        self.name = name

    def __post_load__(self):                 # 客户端重建后回调
        ...
```

### watch — 变更监听

```python
from reactpie import watch, DeltaType

watch(obj, callback=cb)                          # 监听所有 delta
watch(obj, callback=cb, catch=DeltaType.UPDATE)  # 按类型过滤
watch(obj, callback=cb, field="hp")              # 按字段过滤
watch(obj, callback=cb, depth=0)                 # 深度过滤

@watch(obj, field="x")                           # 装饰器形式
def on_x_change(instance, delta):
    ...
```

### ReactServer / ReactClient

```python
# 服务端
server = ReactServer()
server.include_type(MyModel)
server.collect(root_instance)             # 标记根实例，触发客户端 on_create

async for packet in server.serve():       # yield MultiDelta 字节包
    await websocket.send(packet)

# 客户端
client = ReactClient()
client.include_type(MyModel)

@client.on_create(MyModel)               # 实例创建回调
def handle(instance): ...

@client.on_delete(MyModel)               # 实例销毁回调
def handle(instance): ...

client.push(raw_bytes)                    # 反序列化并应用
```

### 响应式容器

```python
from reactpie import RList, RDict, RSet

party = RList()
party.append(alice)     # → reactive_connect, live count +1
party.remove(alice)     # → reactive_disconnect, live count -1
party.clear()           # → 遍历所有元素 disconnect

# RDict, RSet 同理
```

### 二进制协议

```
MultiDelta 数据包格式:
┌──────────┬──────────┬───────────┬─────────────────────┐
│ Magic (2)│ Ver  (1) │ Count (2) │  Delta × Count      │
│ "RD"     │  0x01    │ u16 LE    │                     │
└──────────┴──────────┴───────────┴─────────────────────┘
```

| DeltaType | 说明 |
|-----------|------|
| `UPDATE` | 字段赋值 |
| `ROOT` / `CREATE` | 实例创建（ROOT 触发 `on_create`，CREATE 仅注册） |
| `APPEND` / `EXTEND` / `INSERT` | 列表追加 |
| `REMOVE` / `POP` / `CLEAR` | 容器移除 |
| `SET` | 按索引/键设置 |

## 示例

| 示例 | 说明 |
|------|------|
| [`01_simple_e2e.py`](../examples/01_simple_e2e.py) | 单文件端到端，asyncio.Queue 传输 |
| [`game_schema.py`](../examples/game_schema.py) | 共享数据模型 (Player, Projectile, GameState) |
| [`game_server.py`](../examples/game_server.py) | WebSocket 游戏服务端 |
| [`game_client.py`](../examples/game_client.py) | WebSocket 游戏客户端 |
| [`run_game.py`](../examples/run_game.py) | 单进程启动器 |

```bash
python examples/01_simple_e2e.py    # 单文件示例
python examples/run_game.py         # 多文件 WebSocket 示例
```

## 测试

```bash
python -m pytest tests/ -v       # 242 个测试
```

## 项目结构

```
reactpie/
├── reactpie/
│   ├── __init__.py    # 公共 API 导出
│   ├── core.py        # 框架核心
│   ├── server.py      # ReactServer
│   └── client.py      # ReactClient
├── examples/          # 示例代码
├── tests/             # 242 个单元测试
├── docs/              # Logo & 文档
├── pyproject.toml
└── README.md
```

## License

[MIT](../LICENSE)
