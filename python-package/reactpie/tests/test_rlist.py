import pytest
from reactpie import RList, RDict, RSet, ReactiveDelta, DeltaType, ReactID, ReactBase, ReactRouter


def make_rlist(router, items=None):
    return RList.reactive_from(router, items or [])


def make_rdict(router, items=None):
    return RDict.reactive_from(router, items or {})


def make_rset(router, items=None):
    return RSet.reactive_from(router, items or set())


class TestRListAppend:
    def test_append_primitive(self, captured_deltas, router):
        lst = make_rlist(router, [1, 2])
        captured_deltas.clear()
        lst.append(3)
        assert list(lst) == [1, 2, 3]
        assert len(captured_deltas) >= 1
        d = captured_deltas[0]
        assert d.dtp == DeltaType.APPEND
        assert d.data == 3

    def test_append_reactive_child(self, captured_deltas, router, ctx):
        lst = make_rlist(router)
        from reactpie import RClass, reactive
        class Child(RClass):
            val = reactive(int, default=1)
        ctx.include_type(Child)
        child = Child()
        captured_deltas.clear()
        lst.append(child)
        assert len(lst) == 1
        assert lst[0] is child
        assert child.__rp_parent__ is lst
        delta_types = {d.dtp for d in captured_deltas}
        assert DeltaType.APPEND in delta_types
        append_delta = next(d for d in captured_deltas if d.dtp == DeltaType.APPEND)
        assert isinstance(append_delta.data, ReactID)
        assert append_delta.data.rid == child.__rp_rid__

    def test_append_list_auto_wraps(self, captured_deltas, router):
        lst = make_rlist(router, [1])
        captured_deltas.clear()
        lst.append([2, 3])
        assert isinstance(lst[1], RList)
        assert list(lst[1]) == [2, 3]
        delta_types = {d.dtp for d in captured_deltas}
        assert DeltaType.APPEND in delta_types
        append_delta = next(d for d in captured_deltas if d.dtp == DeltaType.APPEND)
        assert isinstance(append_delta.data, ReactID)

    def test_append_dict_auto_wraps(self, captured_deltas, router):
        lst = make_rlist(router, [1])
        captured_deltas.clear()
        lst.append({"a": 1})
        assert isinstance(lst[1], RDict)
        assert dict(lst[1]) == {"a": 1}


class TestRListExtend:
    def test_extend_primitives(self, captured_deltas, router):
        lst = make_rlist(router, [1])
        captured_deltas.clear()
        lst.extend([2, 3, 4])
        assert list(lst) == [1, 2, 3, 4]
        assert len(captured_deltas) >= 1
        d = captured_deltas[0]
        assert d.dtp == DeltaType.EXTEND
        assert d.data == [2, 3, 4]

    def test_extend_with_reactive(self, captured_deltas, router, ctx):
        from reactpie import RClass, reactive
        class Child(RClass):
            val = reactive(int, default=0)
        ctx.include_type(Child)
        child1 = Child()
        child2 = Child()
        lst = make_rlist(router)
        captured_deltas.clear()
        lst.extend([child1, child2])
        assert len(lst) == 2
        assert lst[0] is child1
        assert lst[1] is child2
        delta_types = {d.dtp for d in captured_deltas}
        assert DeltaType.EXTEND in delta_types
        extend_delta = next(d for d in captured_deltas if d.dtp == DeltaType.EXTEND)
        assert isinstance(extend_delta.data, list)
        assert all(isinstance(x, ReactID) for x in extend_delta.data)

    def test_extend_empty(self, captured_deltas, router):
        lst = make_rlist(router, [1, 2])
        captured_deltas.clear()
        lst.extend([])
        assert list(lst) == [1, 2]
        assert len(captured_deltas) >= 1


class TestRListInsert:
    def test_insert_at_beginning(self, captured_deltas, router):
        lst = make_rlist(router, [2, 3, 4])
        captured_deltas.clear()
        lst.insert(0, 1)
        assert list(lst) == [1, 2, 3, 4]
        d = captured_deltas[0]
        assert d.dtp == DeltaType.INSERT
        assert d.data == (0, 1)

    def test_insert_at_middle(self, captured_deltas, router):
        lst = make_rlist(router, [1, 3])
        captured_deltas.clear()
        lst.insert(1, 2)
        assert list(lst) == [1, 2, 3]
        d = captured_deltas[0]
        assert d.dtp == DeltaType.INSERT
        assert d.data == (1, 2)

    def test_insert_reactive_child(self, captured_deltas, router, ctx):
        from reactpie import RClass, reactive
        class Child(RClass):
            val = reactive(int, default=0)
        ctx.include_type(Child)
        child = Child()
        lst = make_rlist(router, [1, 2])
        captured_deltas.clear()
        lst.insert(1, child)
        assert lst[1] is child
        insert_delta = next(d for d in captured_deltas if d.dtp == DeltaType.INSERT)
        assert isinstance(insert_delta.data[1], ReactID)


class TestRListRemove:
    def test_remove_primitive(self, captured_deltas, router):
        lst = make_rlist(router, [1, 2, 3])
        captured_deltas.clear()
        lst.remove(2)
        assert list(lst) == [1, 3]
        d = captured_deltas[0]
        assert d.dtp == DeltaType.REMOVE
        assert d.data == 2

    def test_remove_value_error(self, router):
        lst = make_rlist(router, [1, 2])
        with pytest.raises(ValueError):
            lst.remove(99)


class TestRListPop:
    def test_pop_last(self, captured_deltas, router):
        lst = make_rlist(router, [1, 2, 3])
        captured_deltas.clear()
        val = lst.pop()
        assert val == 3
        assert list(lst) == [1, 2]
        d = captured_deltas[0]
        assert d.dtp == DeltaType.POP
        assert d.data == -1

    def test_pop_index(self, captured_deltas, router):
        lst = make_rlist(router, [1, 2, 3])
        captured_deltas.clear()
        val = lst.pop(0)
        assert val == 1
        assert list(lst) == [2, 3]
        d = captured_deltas[0]
        assert d.dtp == DeltaType.POP
        assert d.data == 0

    def test_pop_empty(self, router):
        lst = make_rlist(router, [])
        with pytest.raises(IndexError):
            lst.pop()

    def test_pop_out_of_range(self, router):
        lst = make_rlist(router, [1])
        with pytest.raises(IndexError):
            lst.pop(5)


class TestRListClear:
    def test_clear(self, captured_deltas, router):
        lst = make_rlist(router, [1, 2, 3])
        captured_deltas.clear()
        lst.clear()
        assert list(lst) == []
        d = captured_deltas[0]
        assert d.dtp == DeltaType.CLEAR
        assert d.data is None

    def test_clear_empty(self, captured_deltas, router):
        lst = make_rlist(router, [])
        captured_deltas.clear()
        lst.clear()
        assert list(lst) == []


class TestRListSort:
    def test_sort_default(self, captured_deltas, router):
        lst = make_rlist(router, [3, 1, 2])
        captured_deltas.clear()
        lst.sort()
        assert list(lst) == [1, 2, 3]
        d = captured_deltas[0]
        assert d.dtp == DeltaType.SORT
        assert d.data is False

    def test_sort_reverse(self, captured_deltas, router):
        lst = make_rlist(router, [1, 2, 3])
        captured_deltas.clear()
        lst.sort(reverse=True)
        assert list(lst) == [3, 2, 1]
        d = captured_deltas[0]
        assert d.dtp == DeltaType.SORT
        assert d.data is True


class TestRListReverse:
    def test_reverse(self, captured_deltas, router):
        lst = make_rlist(router, [1, 2, 3])
        captured_deltas.clear()
        lst.reverse()
        assert list(lst) == [3, 2, 1]
        d = captured_deltas[0]
        assert d.dtp == DeltaType.REVERSE
        assert d.data is None


class TestRListSetItem:
    def test_setitem_index(self, captured_deltas, router):
        lst = make_rlist(router, [1, 2, 3])
        captured_deltas.clear()
        lst[1] = 99
        assert list(lst) == [1, 99, 3]
        d = captured_deltas[0]
        assert d.dtp == DeltaType.SET
        assert d.data == (1, 99)

    def test_setitem_slice(self, captured_deltas, router):
        lst = make_rlist(router, [1, 2, 3])
        captured_deltas.clear()
        lst[1:3] = [8, 9]
        assert list(lst) == [1, 8, 9]

    def test_setitem_index_error(self, router):
        lst = make_rlist(router, [1, 2])
        with pytest.raises(IndexError):
            lst[5] = 99

    def test_setitem_reactive_child(self, captured_deltas, router, ctx):
        from reactpie import RClass, reactive
        class Child(RClass):
            val = reactive(int, default=0)
        ctx.include_type(Child)
        child = Child()
        lst = make_rlist(router, [1, 2])
        captured_deltas.clear()
        lst[1] = child
        assert lst[1] is child
        set_delta = next(d for d in captured_deltas if d.dtp == DeltaType.SET)
        assert set_delta.dtp == DeltaType.SET
        assert isinstance(set_delta.data[1], ReactID)


class TestRListRepresentation:
    def test_repr(self, router):
        lst = make_rlist(router, [1, 2, 3])
        assert repr(lst).startswith("RList(")
        assert "1, 2, 3" in repr(lst)

    def test_empty_repr(self, router):
        lst = make_rlist(router, [])
        assert "RList([])" in repr(lst)
