import pytest
from reactpie import RDict, DeltaType, ReactID


def make_rdict(router, items=None):
    return RDict.reactive_from(router, items or {})


class TestRDictSetItem:
    def test_setitem_primitive(self, captured_deltas, router):
        d = make_rdict(router, {"a": 1})
        captured_deltas.clear()
        d["b"] = 2
        assert dict(d) == {"a": 1, "b": 2}
        assert len(captured_deltas) >= 1
        delta = captured_deltas[0]
        assert delta.dtp == DeltaType.SET
        assert delta.data == ("b", 2)

    def test_setitem_override(self, captured_deltas, router):
        d = make_rdict(router, {"a": 1})
        captured_deltas.clear()
        d["a"] = 99
        assert d["a"] == 99
        assert len(captured_deltas) >= 1
        delta = captured_deltas[0]
        assert delta.dtp == DeltaType.SET
        assert delta.data == ("a", 99)

    def test_setitem_list_auto_wraps(self, captured_deltas, router):
        d = make_rdict(router, {"a": 1})
        captured_deltas.clear()
        d["b"] = [1, 2]
        from reactpie import RList
        assert isinstance(d["b"], RList)
        assert list(d["b"]) == [1, 2]

    def test_setitem_dict_auto_wraps(self, captured_deltas, router):
        d = make_rdict(router, {"a": 1})
        captured_deltas.clear()
        d["b"] = {"nested": "val"}
        from reactpie import RDict
        assert isinstance(d["b"], RDict)
        assert dict(d["b"]) == {"nested": "val"}

    def test_setitem_reactive_child(self, captured_deltas, router, ctx):
        from reactpie import RClass, reactive
        class Child(RClass):
            val = reactive(int, default=0)
        ctx.include_type(Child)
        child = Child()
        d = make_rdict(router, {"a": 1})
        captured_deltas.clear()
        d["child"] = child
        assert d["child"] is child
        assert child.__rp_parent__ is d
        set_delta = next(delta for delta in captured_deltas if delta.dtp == DeltaType.SET)
        assert isinstance(set_delta.data[1], ReactID)


class TestRDictPop:
    def test_pop_existing_key(self, captured_deltas, router):
        d = make_rdict(router, {"a": 1, "b": 2})
        captured_deltas.clear()
        val = d.pop("a")
        assert val == 1
        assert "a" not in d
        assert len(captured_deltas) >= 1
        delta = captured_deltas[0]
        assert delta.dtp == DeltaType.REMOVE

    def test_pop_with_default(self, router):
        d = make_rdict(router, {"a": 1})
        val = d.pop("b", "default")
        assert val == "default"

    def test_pop_key_error(self, router):
        d = make_rdict(router, {"a": 1})
        with pytest.raises(KeyError):
            d.pop("nonexistent")


class TestRDictPopitem:
    def test_popitem(self, captured_deltas, router):
        d = make_rdict(router, {"a": 1})
        captured_deltas.clear()
        item = d.popitem()
        assert item == ("a", 1)
        assert len(d) == 0
        assert len(captured_deltas) >= 1
        delta = captured_deltas[0]
        assert delta.dtp == DeltaType.POP

    def test_popitem_empty(self, router):
        d = make_rdict(router, {})
        with pytest.raises(KeyError):
            d.popitem()

    def test_popitem_lifo(self, router):
        d = make_rdict(router, {"a": 1, "b": 2})
        items = []
        while d:
            items.append(d.popitem())
        assert len(items) == 2


class TestRDictClear:
    def test_clear(self, captured_deltas, router):
        d = make_rdict(router, {"a": 1, "b": 2})
        captured_deltas.clear()
        d.clear()
        assert dict(d) == {}
        assert len(captured_deltas) >= 1
        delta = captured_deltas[0]
        assert delta.dtp == DeltaType.CLEAR
        assert delta.data is None

    def test_clear_empty(self, captured_deltas, router):
        d = make_rdict(router, {})
        captured_deltas.clear()
        d.clear()
        assert dict(d) == {}


class TestRDictRepresentation:
    def test_repr(self, router):
        d = make_rdict(router, {"a": 1, "b": 2})
        r = repr(d)
        assert r.startswith("RDict(")

    def test_empty_repr(self, router):
        d = make_rdict(router, {})
        assert "RDict({})" in repr(d)
