import pytest
from reactpie import (
    RClass, reactive,
    ReactID, ReactBase,
    RList,
)


class TestReactiveUnpackage:
    def test_unpackage_primitive_int(self, router):
        lst = RList.reactive_from(router, [1])
        result = lst.reactive_unpackage(42)
        assert result == 42

    def test_unpackage_primitive_str(self, router):
        lst = RList.reactive_from(router, [1])
        result = lst.reactive_unpackage("hello")
        assert result == "hello"

    def test_unpackage_none(self, router):
        lst = RList.reactive_from(router, [1])
        result = lst.reactive_unpackage(None)
        assert result is None

    def test_unpackage_react_id_resolves(self, ctx, router):
        lst = RList.reactive_from(router, [1])
        class Child(RClass):
            name = reactive(str, default="x")
        ctx.include_type(Child)
        child = Child()
        ctx.register(child)
        result = lst.reactive_unpackage(ReactID(child.__rp_rid__))
        assert result is child

    def test_unpackage_unknown_rid_returns_none(self, router):
        lst = RList.reactive_from(router, [1])
        result = lst.reactive_unpackage(ReactID(99999))
        assert result is None
