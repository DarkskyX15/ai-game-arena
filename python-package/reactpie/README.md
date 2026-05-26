# ReactPie

Python 响应式状态管理框架，支持服务端/客户端增量同步。

## 核心概念

ReactPie 围绕 **Reactive Base** 构建：所有数据模型的基类是 `RClass`，每个实例有一个 `__rp_rid__`（reactive id），生命周期由 `ReactContext` 管理。`RList`、`RDict`、`RSet` 是原生的响应式容器。

属性变更、容器操作均产生 `ReactiveDelta`，通过 `ReactRouter` 推送。服务端通过 `ReactServer` 序列化并传输 `MultiDelta` 数据包，客户端 `ReactClient` 反序列化并在本地重建响应式状态镜像。

### 引用计数与生命周期

实例的生命周期由**引用计数**驱动，不依赖显式的 DELETE delta：

* `reactive_connect(child)` — 建立父子关系，父容器将子实例的 live count +1
* `reactive_disconnect(child)` — 解除关系，live count -1。当 live count 降为 0 时，实例从 context 中注销，并触发 `LifecycleEvent.DELETE` 回调
* `server.collect(root)` — 将顶层实例标记为**根**（`reactive_live(root=True)`），客户端收到后触发 `LifecycleEvent.CREATE` 回调
* 嵌套子实例通过容器操作自动 connect/disconnect，无需手动管理

## 安装

```bash
pip install -e python-package/reactpie
```

## 快速开始

```python
import asyncio
from reactpie import ReactServer, ReactClient, ReactContext, RClass, reactive, watch

ctx = ReactContext()
router = ctx.create_router("test").set_mode(0.1)

@router
class User(RClass):
    name = reactive(str, default="")
    age = reactive(int, default=0)

    def __rinit__(self, name: str = ""):
        self.name = name

server = ReactServer(context=ctx)
server.include_type(User)
server.append(router)

client = ReactClient()
client.include_type(User)

@client.on_create(User)
def on_create(instance: User):
    print(f"User created: {instance.name}")

    @watch(instance, "name")
    def on_name_change(instance, delta):
        print(f"Name changed to: {instance.name}")

async def main():
    async def runner():
        async for packet in server.serve():
            client.push(packet)

    task = asyncio.create_task(runner())

    user = User("Alice")
    server.collect(user)
    user.name = "Bob"

    await asyncio.sleep(1)
    task.cancel()
    await server.wait_stop()

asyncio.run(main())
```

## 示例

```
examples/
├── 01_simple_e2e.py     # 单文件端到端，asyncio.Queue 传输
├── game_schema.py        # 共享的 RClass 定义 (Player, Projectile, GameState)
├── game_server.py        # WebSocket 服务端（可独立运行或 import）
├── game_client.py        # WebSocket 客户端（可独立运行或 import）
└── run_game.py           # 单进程启动器，asyncio task 协调服务端+客户端
```

运行方式：

```bash
python examples/01_simple_e2e.py    # 单文件示例
python examples/run_game.py         # 多文件 WebSocket 示例
```

## 模块

| 模块 | 职责 |
|------|------|
| `reactpie.core` | 响应式基类（`RClass`, `RList`, `RDict`, `RSet`）、`ReactiveDelta` 序列化、`watch()` 回调、`MultiDelta` 多包、`ReactContext`/`ReactRouter` |
| `reactpie.server` | `ReactServer`：管理 router 和 queue，支持 instant/batch 模式，`serve()` 异步生成器 |
| `reactpie.client` | `ReactClient`：反序列化 MultiDelta、应用 ROOT/CREATE/UPDATE/容器 delta、`on_create`/`on_delete` 装饰器 |

## API

### RClass — 响应式数据模型

```python
from reactpie import RClass, reactive, reactive_self

class Player(RClass):
    hp = reactive(int, default=100)
    name = reactive(str, default="")
    inventory = reactive(list, default=[])
    target = reactive_self()

    def __rinit__(self, name: str = ""):
        self.name = name

    def __post_load__(self):
        print("Player reconstructed on client")
```

| 标记 | 说明 |
|------|------|
| `reactive(type, *, default, factory)` | 声明响应式字段。容器类型（list/dict/set）自动包装为 RList/RDict/RSet |
| `reactive_self(*, default, factory)` | 自引用字段，类型在 `__init_subclass__` 时解析为当前类自身 |

生命周期回调：

| 回调 | 说明 |
|------|------|
| `__rinit__(*args, **kwargs)` | `__init__` 末尾调用，接收构造参数。**在此期间 delta 生成被抑制**（`__rp_skip__` 标记），`__rinit__` 中对响应式字段的写入不会产生 UPDATE delta |
| `__post_load__()` | 客户端 `reactive_load()` 重建实例后调用 |

### watch — 变更监听

```python
from reactpie import watch, DeltaType

watch(obj, callback=cb)                          # 监听所有 delta
watch(obj, callback=cb, catch=DeltaType.UPDATE)  # 按类型过滤
watch(obj, callback=cb, field="hp")              # 按字段名过滤
watch(obj, callback=cb, depth=0)                 # 深度过滤（0=自身，1=子级）
watch(obj, callback=cb, priority=10)             # 优先级排序（小值优先）

# 装饰器形式
@watch(obj, field="x")
def on_x_change(instance, delta):
    ...
```

### ReactContext — 上下文与类型注册

```python
ctx = ReactContext()               # 服务端 context
ctx = ReactContext(is_client=True) # 客户端 context

router = ctx.create_router("name") # 创建 router
ctx.include_type(Player, Enemy)    # 注册 RClass 类型，分配 type id
ctx.register(instance)             # 注册实例到 live registry
ctx.unregister(rid)                # 注销实例（自动触发 LifecycleEvent.DELETE）
```

### ReactRouter — Delta 路由

```python
router = context.create_router("name")
router.set_mode(0.1)     # batch 模式（interval 秒）
router.set_mode()         # instant 模式（默认）

@router                  # 装饰器绑定 RClass 到 router
class MyModel(RClass):
    ...
```

### ReactServer — 服务端

```python
server = ReactServer(context=ctx)       # 使用指定的 ReactContext
router = server.create_router("r1")
server.append(router)                   # 绑定 router 到 server
server.include_type(MyModel)            # 注册类型（用于 tid 分配）
server.collect(obj)                     # 调用 reactive_live(root=True)，产生 ROOT delta

async for packet in server.serve():     # 异步 yield MultiDelta 字节包
    websocket.send(packet)
```

| 模式 | `set_mode()` | 行为 |
|------|-------------|------|
| Instant | 默认或无参 | 每条 delta 立即包装为 count=1 的 MultiDelta |
| Batch | `set_mode(0.1)` | 按 interval 累积，flush 时合并为 MultiDelta 并按 64KB 切片 |

### ReactClient — 客户端

```python
client = ReactClient()
client.include_type(MyModel)

@client.on_create(MyModel)                # 顶层实例创建时触发（ROOT delta）
def handle(instance):
    ...

@client.on_delete(MyModel)                # 实例注销时触发（引用计数归零）
def handle(instance):
    ...

client.push(raw_bytes)                    # 反序列化 MultiDelta 并应用
```

`push()` 对不同 delta 类型的处理逻辑：

| Delta 类型 | 客户端行为 |
|-----------|----------|
| `DeltaType.ROOT` | `reactive_load` + `reactive_live` → 触发 `LifecycleEvent.CREATE` → `on_create` 回调 |
| `DeltaType.CREATE` | `reactive_load` + `register`（仅注册，不触发回调） |
| `DeltaType.UPDATE` / 容器 delta | 调用 `reactive_patch` 在已有实例上应用变更 |

### 响应式容器 — RList / RDict / RSet

```python
from reactpie import RList, RDict, RSet

# 容器操作自动管理子实例的引用计数
alice = Player("Alice")
party = RList()
party.append(alice)    # → reactive_connect(alice)，live count +1
party.remove(alice)    # → reactive_disconnect(alice)，live count -1
                       #   若 live count 降为 0 → unregister → LifecycleEvent.DELETE
party.clear()          # → 遍历所有元素 disconnect

d = RDict()
d["player"] = alice    # → connect(alice)
del d["player"]        # → disconnect(alice)

s = RSet()
s.add(alice)           # → connect(alice)
s.remove(alice)        # → disconnect(alice)
```

所有容器变更（APPEND, EXTEND, INSERT, REMOVE, POP, CLEAR, SORT, REVERSE, SET）均产生对应的 `ReactiveDelta`，通过 delta 传播链发送到客户端。

### MultiDelta — 多 Delta 数据包

```
┌──────────┬──────────┬───────────┬─────────────────────┐
│ Magic (2)│ Ver  (1) │ Count (2) │  Delta × Count      │
│ "RD"     │  0x01    │ u16 LE    │                     │
└──────────┴──────────┴───────────┴─────────────────────┘
```

```python
md = MultiDelta([delta1, delta2])
packet = md.serialize()
md2 = MultiDelta.deserialize(packet)
for delta in md2:          # __iter__ 遍历
    ...
chunks = md.split(65536)   # 按字节数切片（默认 64KB）
```

### ReactiveDelta

| 字段 | 类型 | 说明 |
|------|------|------|
| `rid` | `int` | 实例的 reactive id |
| `tid` | `int` | UPDATE 时为字段 id，CREATE/ROOT 时为类型 id |
| `dtp` | `DeltaType` | 操作类型 |
| `data` | `Any` | 操作数据（二进制 Tagged Value） |

### DeltaType — 变更类型枚举

```python
class DeltaType(Enum):
    UPDATE  = 0   # RClass 字段变更
    CREATE  = 1   # 嵌套子实例创建（仅注册，不触发回调）
    ROOT    = 2   # 顶层根实例创建（触发 LifecycleEvent.CREATE）
    CLEAR   = 3   # 容器清空
    REMOVE  = 4   # 容器移除元素
    INSERT  = 5   # 容器插入元素
    POP     = 6   # 容器弹出元素
    SORT    = 7   # 容器排序
    REVERSE = 8   # 容器反转
    APPEND  = 9   # 容器追加元素
    EXTEND  = 10  # 容器扩展
    SET     = 11  # 容器/字典设置元素
```

### LifecycleEvent — 客户端生命周期事件

```python
class LifecycleEvent(Enum):
    CREATE = 0   # 实例注册时触发（由 ROOT delta 驱动）
    DELETE = 1   # 实例注销时触发（由引用计数归零驱动）
```

## 测试

```bash
cd python-package/reactpie
python -m pytest tests/ -v       # 242 个测试
```

## 项目结构

```
reactpie/
├── reactpie/
│   ├── __init__.py    # 公共 API 导出
│   ├── core.py        # 框架核心（RClass, RContainer, ReactiveDelta, MultiDelta, watch）
│   ├── server.py      # ReactServer
│   └── client.py      # ReactClient
├── examples/
│   ├── 01_simple_e2e.py     # 单文件端到端示例
│   ├── game_schema.py       # 共享数据模型
│   ├── game_server.py       # WebSocket 服务端
│   ├── game_client.py       # WebSocket 客户端
│   └── run_game.py          # 单进程启动器
├── tests/
│   └── ...            # 16 个测试文件
├── pyproject.toml     # 包配置
└── README.md
```
