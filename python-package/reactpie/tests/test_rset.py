import pytest
from reactpie import RSet, DeltaType, ReactID


def make_rset(router, items=None):
    return RSet.reactive_from(router, items or set())


class TestRSetAdd:
    def test_add_primitive(self, captured_deltas, router):
        s = make_rset(router, {1, 2})
        captured_deltas.clear()
        s.add(3)
        assert s == {1, 2, 3}
        assert len(captured_deltas) >= 1
        d = captured_deltas[0]
        assert d.dtp == DeltaType.APPEND
        assert d.data == 3

    def test_add_duplicate(self, captured_deltas, router):
        s = make_rset(router, {1, 2})
        captured_deltas.clear()
        s.add(1)
        assert s == {1, 2}

    def test_add_reactive_child(self, captured_deltas, router, ctx):
        from reactpie import RClass, reactive
        class Child(RClass):
            val = reactive(int, default=0)
        ctx.include_type(Child)
        child = Child()
        s = make_rset(router)
        captured_deltas.clear()
        s.add(child)
        assert child in s
        assert child.__rp_parent__ is s
        append_delta = next(d for d in captured_deltas if d.dtp == DeltaType.APPEND)
        assert isinstance(append_delta.data, ReactID)

    def test_add_list_auto_wraps(self, captured_deltas, router):
        s = make_rset(router)
        captured_deltas.clear()
        with pytest.raises(TypeError):
            s.add([1, 2])


class TestRSetRemove:
    def test_remove_primitive(self, captured_deltas, router):
        s = make_rset(router, {1, 2, 3})
        captured_deltas.clear()
        s.remove(2)
        assert s == {1, 3}
        d = captured_deltas[0]
        assert d.dtp == DeltaType.REMOVE
        assert d.data == 2

    def test_remove_key_error(self, router):
        s = make_rset(router, {1, 2})
        with pytest.raises(KeyError):
            s.remove(99)


class TestRSetClear:
    def test_clear(self, captured_deltas, router):
        s = make_rset(router, {1, 2, 3})
        captured_deltas.clear()
        s.clear()
        assert s == set()
        d = captured_deltas[0]
        assert d.dtp == DeltaType.CLEAR
        assert d.data is None

    def test_clear_empty(self, captured_deltas, router):
        s = make_rset(router, set())
        captured_deltas.clear()
        s.clear()
        assert s == set()


class TestRSetBasicOperations:
    def test_contains(self, router):
        s = make_rset(router, {1, 2, 3})
        assert 1 in s
        assert 99 not in s

    def test_len(self, router):
        s = make_rset(router, {1, 2, 3})
        assert len(s) == 3

    def test_iter(self, router):
        s = make_rset(router, {1, 2, 3})
        assert set(s) == {1, 2, 3}

    def test_discard_existing(self, captured_deltas, router):
        s = make_rset(router, {1, 2, 3})
        captured_deltas.clear()
        s.discard(2)
        assert s == {1, 3}

    def test_discard_nonexistent(self, captured_deltas, router):
        s = make_rset(router, {1, 2})
        captured_deltas.clear()
        s.discard(99)
        assert s == {1, 2}


class TestRSetRepresentation:
    def test_repr(self, router):
        s = make_rset(router, {1, 2})
        r = repr(s)
        assert r.startswith("RSet(")

    def test_empty_repr(self, router):
        s = make_rset(router, set())
        assert "RSet(" in repr(s)
