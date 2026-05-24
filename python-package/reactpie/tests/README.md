# ReactPie 测试

## 运行

```bash
cd python-package/reactpie
python -m pytest tests/ -v
```

## 共享 fixture（conftest.py）

| Fixture | 说明 |
|---------|------|
| `ctx` | 模块级 `ReactContext` 实例，所有测试共享 |
| `router` | 模块级 `ReactRouter` 实例（`_test_ctx.create_router("test")`） |
| `captured_deltas` | 捕获 `_test_router.push_delta()` 的所有 delta 到列表，测试后自动恢复 |

模型类通过 `@_test_router` 装饰器绑定到测试 router，使 delta 被 `captured_deltas` 捕获。

## 测试文件

### 核心功能

| 文件 | 覆盖范围 | 测试类 |
|------|----------|--------|
| **test_rclass_init.py** | RClass 字段初始化 | `TestBasicAnchorInit` — 基本类型默认值/工厂<br>`TestContainerAnchorInit` — list/dict/set 自动包装为 RList/RDict/RSet<br>`TestRecursiveContainer` — 嵌套容器递归包装、父链接<br>`TestSubclassInheritance` — 继承链字段合并<br>`TestRecursiveReactInit` — 响应式子字段 connect<br>`TestSelfReferencing` — `reactive_self()` 自引用<br>`TestMixedContainerReactive` — 混合字段 |
| **test_rclass_mutation.py** | RClass 属性变更 | `TestRClassSetAttr` — 基础类型 setattr 触发 UPDATE delta<br>`TestReactiveChildMutation` — 响应式子字段赋值/替换/置None<br>`TestContainerFieldAssignment` — 容器字段赋值自动包装<br>`TestPropagationParent` — 子对象变更冒泡到父节点 |
| **test_lifecycle.py** | 响应式生命周期 | `TestReactiveLiveDie` — live/die 注册/注销、CREATE/DELETE delta<br>`TestConnectDisconnect` — connect/disconnect 父链接与引用计数<br>`TestCascadeDie` — 级联销毁<br>`TestContainerLifecycle` — 容器子元素生命周期<br>`TestRClassAutoLifecycle` — 赋值时自动 connect/disconnect |
| **test_watch.py** | watch 回调机制 | `TestWatchCallbackDirect` — 全类型/类型过滤/停止传播/深度过滤/优先级排序<br>`TestWatchDecorator` — `@watch()` 装饰器模式<br>`TestWatchCancel` — 取消注册<br>`TestWatchArgumentPassing` — 回调参数正确性 |
| **test_dump_load.py** | dump/load 往返 | `TestRClassDump` / `TestRClassLoad` — RClass dump→load 往返<br>`TestRListDumpLoad` / `TestRDictDumpLoad` / `TestRSetDumpLoad` — 容器 dump→load |

### 容器操作

| 文件 | 覆盖范围 | 测试类 |
|------|----------|--------|
| **test_rlist.py** | RList 全部操作 | `TestRListAppend` / `TestRListExtend` / `TestRListInsert` — 添加操作及其 delta<br>`TestRListRemove` / `TestRListPop` / `TestRListClear` — 删除操作<br>`TestRListSort` / `TestRListReverse` — 排序/反转<br>`TestRListSetItem` — `__setitem__` 索引/切片赋值<br>`TestRListRepresentation` — `__repr__` |
| **test_rdict.py** | RDict 全部操作 | `TestRDictSetItem` — `__setitem__` 触发 SET delta<br>`TestRDictPop` / `TestRDictPopitem` / `TestRDictClear` — 删除操作<br>`TestRDictRepresentation` |
| **test_rset.py** | RSet 全部操作 | `TestRSetAdd` / `TestRSetRemove` / `TestRSetClear`<br>`TestRSetBasicOperations` — contains/len/iter/discard<br>`TestRSetRepresentation` |

### 序列化

| 文件 | 覆盖范围 | 测试类 |
|------|----------|--------|
| **test_serialization.py** | 二进制编解码 | `TestZigZag` — zigzag 编解码 roundtrip<br>`TestLEB128` — LEB128 变长整数 roundtrip<br>`TestReactiveDeltaSerialize` — `ReactiveDelta.serialize()/deserialize()` 全覆盖<br>`TestReactiveDeltaDeserializeFrom` — 从偏移量解析<br>`TestMultiDeltaSerialize` — `MultiDelta.serialize()/deserialize()` roundtrip<br>`TestMultiDeltaSplit` — 按字节数切片 |

### 客户端同步（patch / unpackage / client / server / 端到端）

| 文件 | 覆盖范围 | 测试类 |
|------|----------|--------|
| **test_reactive_patch.py** | 客户端 patch 应用 | `TestRListPatch` — APPEND/EXTEND/INSERT/REMOVE/POP/CLEAR/SORT/REVERSE/SET<br>`TestRDictPatch` — SET/POP/REMOVE/CLEAR<br>`TestRSetPatch` — APPEND/REMOVE/CLEAR<br>`TestRClassPatch` — UPDATE |
| **test_reactive_unpackage.py** | ReactID 解包 | `TestReactiveUnpackage` — 基本类型直通 / ReactID 解析为实例 / 未知 rid 返回 None |
| **test_client.py** | ReactClient 功能 | `TestClientInit` — is_client 上下文<br>`TestClientIncludeType` — 类型注册<br>`TestClientPushCreate` — CREATE 处理 / on_create 回调 / ReactID 子字段<br>`TestClientPushDelete` — DELETE 处理 / on_delete 回调 / 注销<br>`TestClientPushUpdate` — UPDATE → reactive_patch<br>`TestClientPushMultiDelta` — 多条 delta 顺序处理 |
| **test_server.py** | ReactServer 功能 | `TestServerInit` — 默认/自定义 context<br>`TestServerAppend` — instant/batch router 绑定<br>`TestServerInstantMode` — delta 入 queue / MultiDelta 包装<br>`TestServerCollect` — collect 触发 CREATE delta<br>`TestServerIncludeType` — 类型注册<br>`TestServerSplit` — batch buffer split<br>`TestServerCreateRouter` — router 创建<br>`TestServerServe` — serve() 异步 yield |
| **test_router_decorator.py** | Router 装饰器 | `TestRouterDecorator` — `@router` 设置 `__rp_router__`/`__rp_context__`<br>`TestClientNoDeltaPush` — client 端 suppress delta |
| **test_end_to_end.py** | 端到端集成 | `TestEndToEnd` — CREATE+UPDATE 完整流程 / DELETE+on_delete 回调 / serve() 异步链路 |

**总计：243 个测试，覆盖 16 个测试文件。**
