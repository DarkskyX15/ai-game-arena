# ReactPie

Python 响应式状态管理框架，支持服务端/客户端增量同步。

## 核心概念

ReactPie 围绕 **Reactive Base** 构建：所有数据模型的基类是 `RClass`，每个实例有一个 `__rp_rid__`（reactive id），生命周期由 `ReactContext` 管理。`RList`、`RDict`、`RSet` 是原生的响应式容器。

属性变更、容器操作均产生 `ReactiveDelta`，通过 `ReactRouter` 推送，`watch()` 注册回调，`reactive_patch()` 在客户端应用变更。

## 安装

```bash
pip install -e python-package/reactpie
```

## 快速开始

```python
import asyncio
from reactpie.server import ReactServer
from reactpie.client import ReactClient
from reactpie.core import RClass, reactive, watch

server = ReactServer()
client = ReactClient()
router = server.create_router("test").set_mode(0.1)

@router
class User(RClass):
    name = reactive(str, default="")
    age = reactive(int, default=0)

server.append(router)
server.include_type(User)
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

    user = User()
    server.collect(user)
    user.name = "Alice"

    await asyncio.sleep(1)
    task.cancel()
    await server.wait_stop()

asyncio.run(main())
```

## 模块

| 模块 | 职责 |
|------|------|
| `reactpie.core` | 响应式基类（`RClass`, `RList`, `RDict`, `RSet`）、`ReactiveDelta` 序列化、`watch()` 回调、`MultiDelta` 多包 |
| `reactpie.server` | `ReactServer`：管理 router 和 queue，支持 instant/batch 模式，`serve()` 异步生成器 |
| `reactpie.client` | `ReactClient`：反序列化 MultiDelta、应用 CREATE/DELETE/UPDATE、`on_create`/`on_delete` 装饰器 |

## API

### RClass — 响应式数据模型

```python
from reactpie import RClass, reactive, reactive_self

class Player(RClass):
    hp = reactive(int, default=100)
    name = reactive(str, default="")
    inventory = reactive(list, default=[])
    target: "Player" = reactive_self()

    def __rinit__(self, name: str = ""):
        self.name = name
```

| 标记 | 说明 |
|------|------|
| `reactive(type, *, default, factory)` | 声明响应式字段。容器类型（list/dict/set）自动包装为 RList/RDict/RSet |
| `reactive_self(*, default, factory)` | 自引用字段，类型为当前类自身 |

生命周期回调：
| 回调 | 说明 |
|------|------|
| `__rinit__(*args, **kwargs)` | 初始化后调用，接收构造参数 |
| `__post_load__()` | 客户端 `reactive_load()` 后调用 |

### watch — 变更监听

```python
from reactpie import watch, DeltaType

watch(obj, callback=cb)                          # 监听所有 delta
watch(obj, callback=cb, catch=DeltaType.UPDATE)  # 按类型过滤
watch(obj, callback=cb, field="hp")              # 按字段名过滤
watch(obj, callback=cb, depth=0)                 # 深度过滤
watch(obj, callback=cb, priority=10)             # 优先级排序

# 装饰器形式
@watch(obj, field="x")
def on_x_change(instance, delta):
    ...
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
server = ReactServer()                    # 使用独立的 ReactContext
router = server.create_router("r1")
server.append(router)                     # 绑定 router
server.include_type(MyModel)              # 注册类型（用于 tid 分配）
server.collect(obj)                       # 触发 reactive_live，产生 CREATE delta

async for packet in server.serve():       # 异步 yield 序列化的 MultiDelta bytes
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

@client.on_create(MyModel)                # CREATE delta 到达时触发
def handle(instance):
    ...

@client.on_delete(MyModel)                # DELETE delta 到达时触发
def handle(instance):
    ...

client.push(raw_bytes)                    # 反序列化 MultiDelta 并应用
```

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
chunks = md.split(65536)   # 按字节数切片
```

### ReactiveDelta

| 字段 | 类型 | 说明 |
|------|------|------|
| `rid` | `int` | 实例的 reactive id |
| `tid` | `int` | 类型 id（由 `include_type` 分配） |
| `dtp` | `DeltaType` | 操作类型 |
| `data` | `Any` | 操作数据（Tagged Value） |

DeltaType 枚举：`UPDATE`, `CREATE`, `DELETE`, `CLEAR`, `REMOVE`, `INSERT`, `POP`, `SORT`, `REVERSE`, `APPEND`, `EXTEND`, `SET`

## 测试

```bash
cd python-package/reactpie
python -m pytest tests/ -v       # 243 个测试
```

详见 [tests/README.md](tests/README.md)

## 项目结构

```
reactpie/
├── reactpie/
│   ├── __init__.py    # 公共 API 导出
│   ├── core.py        # 框架核心（RClass, RContainer, ReactiveDelta, MultiDelta, watch）
│   ├── server.py      # ReactServer
│   └── client.py      # ReactClient
├── tests/
│   └── ...            # 16 个测试文件
├── test.py            # 集成示例
└── README.md
```
