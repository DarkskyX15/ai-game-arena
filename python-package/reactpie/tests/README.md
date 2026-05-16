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
| `router` | 模块级 `ReactRouter` 实例（`ctx.create_router("test")`） |
| `captured_deltas` | 捕获 `router.push_delta()` 的所有 delta 到列表，测试后自动恢复 |

模型类通过 `@_test_router` 装饰器绑定到测试 router，使 delta 被 `captured_deltas` 捕获。

## 测试文件

| 文件 | 覆盖范围 | 测试类 |
|------|----------|--------|
| **test_rclass_init.py** | RClass 字段初始化 | `TestBasicAnchorInit` — 基本类型默认值/工厂<br>`TestContainerAnchorInit` — list/dict/set 自动包装为 RList/RDict/RSet<br>`TestRecursiveContainer` — 嵌套容器递归包装、父链接<br>`TestSubclassInheritance` — 继承链字段合并<br>`TestRecursiveReactInit` — 响应式子字段 connect<br>`TestSelfReferencing` — `reactive_self()` 自引用<br>`TestMixedContainerReactive` — 混合字段 |
| **test_rclass_mutation.py** | RClass 属性变更 | `TestRClassSetAttr` — 基础类型 setattr 触发 UPDATE delta<br>`TestReactiveChildMutation` — 响应式子字段赋值/替换/置None<br>`TestContainerFieldAssignment` — 容器字段赋值自动包装<br>`TestPropagationParent` — 子对象变更冒泡到父节点 |
| **test_lifecycle.py** | 响应式生命周期 | `TestReactiveLiveDie` — live/die 注册/注销、CREATE/DELETE delta<br>`TestConnectDisconnect` — connect/disconnect 父链接与引用计数<br>`TestCascadeDie` — 级联销毁<br>`TestContainerLifecycle` — 容器子元素生命周期<br>`TestRClassAutoLifecycle` — 赋值时自动 connect/disconnect |
| **test_rlist.py** | RList 全部操作 | `TestRListAppend` / `TestRListExtend` / `TestRListInsert` — 添加操作及其 delta<br>`TestRListRemove` / `TestRListPop` / `TestRListClear` — 删除操作<br>`TestRListSort` / `TestRListReverse` — 排序/反转<br>`TestRListSetItem` — `__setitem__` 索引/切片赋值<br>`TestRListRepresentation` — `__repr__` |
| **test_rdict.py** | RDict 全部操作 | `TestRDictSetItem` — `__setitem__` 触发 SET delta<br>`TestRDictPop` / `TestRDictPopitem` / `TestRDictClear` — 删除操作<br>`TestRDictRepresentation` |
| **test_rset.py** | RSet 全部操作 | `TestRSetAdd` / `TestRSetRemove` / `TestRSetClear`<br>`TestRSetBasicOperations` — contains/len/iter/discard<br>`TestRSetRepresentation` |
| **test_serialization.py** | 二进制编解码 | `TestZigZag` — zigzag 编解码 roundtrip<br>`TestLEB128` — LEB128 变长整数 roundtrip<br>`TestReactiveDeltaSerialize` — `ReactiveDelta.serialize()/deserialize()` 全覆盖：null/bool/int/float/str/bytes/list/dict/tuple/set/ReactID/嵌套结构 |
| **test_watch.py** | watch 回调机制 | `TestWatchCallbackDirect` — 全类型/类型过滤/停止传播/深度过滤/优先级排序<br>`TestWatchDecorator` — `@watch()` 装饰器模式<br>`TestWatchCancel` — 取消注册<br>`TestWatchArgumentPassing` — 回调参数正确性 |
| **test_dump_load.py** | dump/load 往返 | `TestRClassDump` / `TestRClassLoad` — RClass dump→load 往返<br>`TestRListDumpLoad` / `TestRDictDumpLoad` / `TestRSetDumpLoad` — 容器 dump→load |

**总计：169 个测试，覆盖 9 个模块功能域。**
