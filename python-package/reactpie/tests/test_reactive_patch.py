import pytest
from reactpie import (
    RClass, reactive,
    RList, RDict, RSet, ReactiveDelta, DeltaType, ReactID,
    ReactContext,
)
from tests.conftest import _test_router


def make_rlist(items=None):
    return RList.reactive_from(_test_router, items or [])


def make_rdict(items=None):
    return RDict.reactive_from(_test_router, items or {})


def make_rset(items=None):
    return RSet.reactive_from(_test_router, items or set())


class TestRListPatch:
    def test_patch_append_primitive(self):
        lst = make_rlist([1, 2])
        d = ReactiveDelta(0, 0, DeltaType.APPEND, 3)
        lst.reactive_patch(d)
        assert list(lst) == [1, 2, 3]

    def test_patch_append_via_unpackage(self, ctx):
        class Child(RClass):
            name = reactive(str, default="x")
        ctx.include_type(Child)
        child = Child()
        ctx.register(child)
        lst = make_rlist([1])
        d = ReactiveDelta(0, 0, DeltaType.APPEND, ReactID(child.__rp_rid__))
        lst.reactive_patch(d)
        assert len(lst) == 2
        assert lst[1] is child

    def test_patch_append_rlist_via_unpackage(self, ctx):
        child_rlist = RList.reactive_from(_test_router, [99])
        ctx.register(child_rlist)
        lst = make_rlist([1])
        d = ReactiveDelta(0, 0, DeltaType.APPEND, ReactID(child_rlist.__rp_rid__))
        lst.reactive_patch(d)
        assert len(lst) == 2
        assert lst[1] is child_rlist
        assert list(lst[1]) == [99]

    def test_patch_extend(self):
        lst = make_rlist([1])
        d = ReactiveDelta(0, 0, DeltaType.EXTEND, [2, 3])
        lst.reactive_patch(d)
        assert list(lst) == [1, 2, 3]

    def test_patch_insert(self):
        lst = make_rlist([1, 3])
        d = ReactiveDelta(0, 0, DeltaType.INSERT, (1, 2))
        lst.reactive_patch(d)
        assert list(lst) == [1, 2, 3]

    def test_patch_remove(self):
        lst = make_rlist([1, 2, 3])
        d = ReactiveDelta(0, 0, DeltaType.REMOVE, 2)
        lst.reactive_patch(d)
        assert list(lst) == [1, 3]

    def test_patch_pop_last(self):
        lst = make_rlist([1, 2, 3])
        d = ReactiveDelta(0, 0, DeltaType.POP, -1)
        lst.reactive_patch(d)
        assert list(lst) == [1, 2]

    def test_patch_pop_index(self):
        lst = make_rlist([1, 2, 3])
        d = ReactiveDelta(0, 0, DeltaType.POP, 0)
        lst.reactive_patch(d)
        assert list(lst) == [2, 3]

    def test_patch_clear(self):
        lst = make_rlist([1, 2, 3])
        d = ReactiveDelta(0, 0, DeltaType.CLEAR, None)
        lst.reactive_patch(d)
        assert list(lst) == []

    def test_patch_sort(self):
        lst = make_rlist([3, 1, 2])
        d = ReactiveDelta(0, 0, DeltaType.SORT, False)
        lst.reactive_patch(d)
        assert list(lst) == [1, 2, 3]

    def test_patch_sort_reverse(self):
        lst = make_rlist([1, 2, 3])
        d = ReactiveDelta(0, 0, DeltaType.SORT, True)
        lst.reactive_patch(d)
        assert list(lst) == [3, 2, 1]

    def test_patch_reverse(self):
        lst = make_rlist([1, 2, 3])
        d = ReactiveDelta(0, 0, DeltaType.REVERSE, None)
        lst.reactive_patch(d)
        assert list(lst) == [3, 2, 1]

    def test_patch_setitem(self):
        lst = make_rlist([1, 2, 3])
        d = ReactiveDelta(0, 0, DeltaType.SET, (1, 99))
        lst.reactive_patch(d)
        assert list(lst) == [1, 99, 3]

    def test_patch_mixed_operations(self):
        lst = make_rlist([1, 2, 3, 4])
        lst.reactive_patch(ReactiveDelta(0, 0, DeltaType.REMOVE, 2))
        assert list(lst) == [1, 3, 4]
        lst.reactive_patch(ReactiveDelta(0, 0, DeltaType.APPEND, 5))
        assert list(lst) == [1, 3, 4, 5]
        lst.reactive_patch(ReactiveDelta(0, 0, DeltaType.POP, 0))
        assert list(lst) == [3, 4, 5]


class TestRDictPatch:
    def test_patch_setitem(self):
        d = make_rdict({"a": 1})
        delta = ReactiveDelta(0, 0, DeltaType.SET, ("b", 2))
        d.reactive_patch(delta)
        assert dict(d) == {"a": 1, "b": 2}

    def test_patch_popitem(self):
        d = make_rdict({"a": 1})
        delta = ReactiveDelta(0, 0, DeltaType.POP, None)
        d.reactive_patch(delta)
        assert dict(d) == {}

    def test_patch_remove(self):
        d = make_rdict({"a": 1, "b": 2})
        delta = ReactiveDelta(0, 0, DeltaType.REMOVE, "a")
        d.reactive_patch(delta)
        assert dict(d) == {"b": 2}

    def test_patch_clear(self):
        d = make_rdict({"a": 1, "b": 2})
        delta = ReactiveDelta(0, 0, DeltaType.CLEAR, None)
        d.reactive_patch(delta)
        assert dict(d) == {}


class TestRSetPatch:
    def test_patch_append(self):
        s = make_rset({1, 2})
        delta = ReactiveDelta(0, 0, DeltaType.APPEND, 3)
        s.reactive_patch(delta)
        assert s == {1, 2, 3}

    def test_patch_remove(self):
        s = make_rset({1, 2, 3})
        delta = ReactiveDelta(0, 0, DeltaType.REMOVE, 2)
        s.reactive_patch(delta)
        assert s == {1, 3}

    def test_patch_clear(self):
        s = make_rset({1, 2, 3})
        delta = ReactiveDelta(0, 0, DeltaType.CLEAR, None)
        s.reactive_patch(delta)
        assert s == set()


class PatchTarget(RClass):
    a = reactive(int, default=0)
    b = reactive(str, default="")


class TestRClassPatch:
    def test_patch_update_primitive(self):
        obj = PatchTarget()
        tid = PatchTarget.__reactive_types__["a"]
        d = ReactiveDelta(0, tid, DeltaType.UPDATE, 42)
        obj.reactive_patch(d)
        assert obj.a == 42

    def test_patch_update_string_field(self):
        obj = PatchTarget()
        tid = PatchTarget.__reactive_types__["b"]
        d = ReactiveDelta(0, tid, DeltaType.UPDATE, "hello")
        obj.reactive_patch(d)
        assert obj.b == "hello"

    def test_patch_multiple_updates(self):
        obj = PatchTarget()
        tid_a = PatchTarget.__reactive_types__["a"]
        tid_b = PatchTarget.__reactive_types__["b"]
        obj.reactive_patch(ReactiveDelta(0, tid_a, DeltaType.UPDATE, 10))
        obj.reactive_patch(ReactiveDelta(0, tid_b, DeltaType.UPDATE, "world"))
        assert obj.a == 10
        assert obj.b == "world"
