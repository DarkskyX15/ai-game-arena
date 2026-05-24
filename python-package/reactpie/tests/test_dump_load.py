import pytest
from tests.conftest import _test_ctx
from reactpie import (
    RClass, reactive, reactive_self,
    ReactContext, ReactRouter,
    RList, RDict, RSet, ReactID,
)
from tests.conftest import _test_router


@_test_router
class SimpleDumpLoad(RClass):
    a = reactive(int, default=10)
    b = reactive(str, default="hello")
    c = reactive(float, default=3.14)
    d = reactive(bool, default=True)


@_test_router
class NestedDumpLoad(RClass):
    name = reactive(str, default="outer")
    inner = reactive(SimpleDumpLoad, factory=SimpleDumpLoad)


@_test_router
class ContainerDumpLoad(RClass):
    items = reactive(list, default=[1, 2, 3])
    metadata = reactive(dict, default={"version": 1, "tags": ["a", "b"]})
    tags = reactive(set, default={1, 2})


class TestRClassDump:
    def test_dump_basic_types(self, router):
        obj = SimpleDumpLoad()
        data = obj.reactive_dump()
        assert isinstance(data, tuple)
        assert data[0] == 10
        assert data[1] == "hello"
        assert abs(data[2] - 3.14) < 1e-9
        assert data[3] is True

    def test_dump_with_react_id(self, router):
        obj = NestedDumpLoad()
        data = obj.reactive_dump()
        assert data[0] == "outer"
        assert isinstance(data[1], ReactID)
        assert data[1].rid == obj.inner.__rp_rid__

    def test_dump_after_field_change(self, router):
        obj = SimpleDumpLoad()
        obj.a = 999
        data = obj.reactive_dump()
        assert data[0] == 999

    def test_dump_ignores_non_reactive_attrs(self, router):
        obj = SimpleDumpLoad()
        obj.__dict__["extra"] = "hidden"
        data = obj.reactive_dump()
        assert "hidden" not in data


class TestRClassLoad:
    def test_load_basic_types(self, router):
        obj = SimpleDumpLoad()
        data = obj.reactive_dump()
        del obj
        loaded = SimpleDumpLoad.reactive_load(router, data)
        assert loaded.a == 10
        assert loaded.b == "hello"
        assert abs(loaded.c - 3.14) < 1e-9
        assert loaded.d is True

    def test_load_with_reactive_field(self, router):
        obj = NestedDumpLoad()
        data = obj.reactive_dump()
        inner_rid = obj.inner.__rp_rid__
        del obj
        loaded = NestedDumpLoad.reactive_load(router, data)
        assert loaded.name == "outer"
        assert loaded.inner is not None
        assert loaded.inner.__rp_rid__ == inner_rid

    def test_dump_load_roundtrip(self, router):
        obj = SimpleDumpLoad()
        obj.a = 42
        obj.b = "world"
        data = obj.reactive_dump()
        loaded = SimpleDumpLoad.reactive_load(router, data)
        assert loaded.a == 42
        assert loaded.b == "world"


class TestRListDumpLoad:
    def test_dump_primitives(self, router):
        lst = RList.reactive_from(router, [1, 2, 3])
        data = lst.reactive_dump()
        assert data == [1, 2, 3]

    def test_dump_with_reactive_children(self, router):
        child = SimpleDumpLoad()
        lst = RList.reactive_from(router, [])
        lst.append(child)
        data = lst.reactive_dump()
        assert isinstance(data[0], ReactID)
        assert data[0].rid == child.__rp_rid__

    def test_load_primitives(self, router):
        lst = RList.reactive_from(router, [1, 2, 3])
        data = lst.reactive_dump()
        loaded = RList.reactive_load(router, data)
        assert list(loaded) == [1, 2, 3]

    def test_dump_load_mixed(self, router):
        child = SimpleDumpLoad()
        lst = RList.reactive_from(router, [1, "a"])
        lst.append(child)
        data = lst.reactive_dump()
        loaded = RList.reactive_load(router, data)
        assert loaded[0] == 1
        assert loaded[1] == "a"
        assert loaded[2] is child


class TestRDictDumpLoad:
    def test_dump_primitives(self, router):
        d = RDict.reactive_from(router, {"a": 1, "b": 2})
        data = d.reactive_dump()
        assert data == {"a": 1, "b": 2}

    def test_dump_with_reactive_children(self, router):
        child = SimpleDumpLoad()
        d = RDict.reactive_from(router, {"a": 1})
        d["child"] = child
        data = d.reactive_dump()
        assert data["a"] == 1
        assert isinstance(data["child"], ReactID)

    def test_load_primitives(self, router):
        d = RDict.reactive_from(router, {"a": 1, "b": 2})
        data = d.reactive_dump()
        loaded = RDict.reactive_load(router, data)
        assert dict(loaded) == {"a": 1, "b": 2}


class TestRSetDumpLoad:
    def test_dump_primitives(self, router):
        s = RSet.reactive_from(router, {1, 2, 3})
        data = s.reactive_dump()
        assert data == {1, 2, 3}

    def test_dump_with_reactive_children(self, router):
        child = SimpleDumpLoad()
        s = RSet.reactive_from(router, {1})
        s.add(child)
        data = s.reactive_dump()
        has_react_id = any(isinstance(x, ReactID) for x in data)
        has_primitive = any(x == 1 for x in data)
        assert has_react_id
        assert has_primitive

_test_ctx.include_type(SimpleDumpLoad, NestedDumpLoad, ContainerDumpLoad)
