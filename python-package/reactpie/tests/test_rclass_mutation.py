import pytest
from tests.conftest import _test_ctx
from reactpie import RClass, reactive, reactive_self, DeltaType, ReactID
from tests.conftest import _test_router


@_test_router
class SimpleMut(RClass):
    x = reactive(int, default=0)
    y = reactive(str, default="")


@_test_router
class HasReactiveChild(RClass):
    name = reactive(str, default="parent")
    child = reactive(SimpleMut)


@_test_router
class HasContainer(RClass):
    items = reactive(list, default=[1, 2, 3])


@_test_router
class HasDictField(RClass):
    data = reactive(dict, default={})


@_test_router
class HasSetField(RClass):
    tags = reactive(set, default=set())


class TestRClassSetAttr:
    def test_change_primitive_field(self, captured_deltas):
        obj = SimpleMut()
        captured_deltas.clear()
        obj.x = 42
        assert obj.x == 42
        assert len(captured_deltas) == 1
        d = captured_deltas[0]
        assert d.rid == obj.__rp_rid__
        assert d.dtp == DeltaType.UPDATE
        assert d.data == 42

    def test_change_string_field(self, captured_deltas):
        obj = SimpleMut()
        captured_deltas.clear()
        obj.y = "new_value"
        assert obj.y == "new_value"
        assert len(captured_deltas) == 1
        assert captured_deltas[0].dtp == DeltaType.UPDATE
        assert captured_deltas[0].data == "new_value"

    def test_change_multiple_times(self, captured_deltas):
        obj = SimpleMut()
        captured_deltas.clear()
        obj.x = 1
        obj.x = 2
        obj.x = 3
        assert obj.x == 3
        assert len(captured_deltas) == 3

    def test_set_same_value_still_emits_delta(self, captured_deltas):
        obj = SimpleMut()
        captured_deltas.clear()
        obj.x = 0
        assert len(captured_deltas) == 1

    def test_setattr_does_not_intercept_non_reactive_attrs(self, captured_deltas):
        obj = SimpleMut()
        captured_deltas.clear()
        obj.__dict__["extra"] = "hidden"
        assert obj.__dict__["extra"] == "hidden"
        assert len(captured_deltas) == 0


class TestReactiveChildMutation:
    def test_assign_reactive_child(self, captured_deltas):
        parent = HasReactiveChild()
        child = SimpleMut()
        captured_deltas.clear()
        parent.child = child
        assert parent.child is child
        assert child.__rp_parent__ is parent
        deltas = captured_deltas
        assert len(deltas) >= 1
        assert deltas[-1].dtp == DeltaType.UPDATE
        assert isinstance(deltas[-1].data, ReactID)

    def test_replace_reactive_child(self, captured_deltas):
        parent = HasReactiveChild()
        child1 = SimpleMut()
        child2 = SimpleMut()
        parent.child = child1
        captured_deltas.clear()
        parent.child = child2
        assert parent.child is child2
        assert child2.__rp_parent__ is parent
        assert child1.__rp_parent__ is None
        assert child1.__rp_live__ == 0
        update_deltas = [d for d in captured_deltas if d.dtp == DeltaType.UPDATE]
        assert len(update_deltas) >= 1
        assert isinstance(update_deltas[-1].data, ReactID)
        assert update_deltas[-1].data.rid == child2.__rp_rid__

    def test_set_child_to_none(self, captured_deltas):
        parent = HasReactiveChild()
        child = SimpleMut()
        parent.child = child
        captured_deltas.clear()
        parent.child = None
        assert parent.child is None
        assert child.__rp_parent__ is None
        assert child.__rp_live__ == 0


class TestContainerFieldAssignment:
    def test_assign_raw_list_auto_wraps(self, captured_deltas):
        obj = HasContainer()
        captured_deltas.clear()
        obj.items = [4, 5, 6]
        from reactpie import RList
        assert isinstance(obj.items, RList)
        assert list(obj.items) == [4, 5, 6]
        assert len(captured_deltas) >= 1

    def test_assign_rlist_directly(self, captured_deltas, router):
        from reactpie import RList
        obj = HasContainer()
        lst = RList.reactive_from(router, [])
        captured_deltas.clear()
        obj.items = lst
        assert obj.items is lst
        assert len(captured_deltas) >= 1

    def test_assign_raw_dict_auto_wraps(self, captured_deltas):
        obj = HasDictField()
        captured_deltas.clear()
        obj.data = {"key": "value"}
        from reactpie import RDict
        assert isinstance(obj.data, RDict)
        assert dict(obj.data) == {"key": "value"}

    def test_assign_raw_set_auto_wraps(self, captured_deltas):
        obj = HasSetField()
        captured_deltas.clear()
        obj.tags = {1, 2, 3}
        from reactpie import RSet
        assert isinstance(obj.tags, RSet)
        assert obj.tags == {1, 2, 3}


class TestPropagationParent:
    def test_child_mutation_propagates_to_parent(self, captured_deltas):
        parent = HasReactiveChild()
        child = SimpleMut()
        parent.child = child
        captured_deltas.clear()
        child.x = 99
        delta_rids = {d.rid for d in captured_deltas}
        assert child.__rp_rid__ in delta_rids
        assert child.__rp_parent__ is parent

    def test_deeply_nested_propagation(self, captured_deltas):
        grandparent = HasReactiveChild(name="gp")
        parent = HasReactiveChild(name="p")
        child = SimpleMut()
        grandparent.child = parent
        parent.child = child
        captured_deltas.clear()
        child.x = 999
        delta_rids = {d.rid for d in captured_deltas}
        assert child.__rp_rid__ in delta_rids
        assert child.__rp_parent__ is parent
        assert parent.__rp_parent__ is grandparent

_test_ctx.include_type(SimpleMut, HasReactiveChild, HasContainer, HasDictField, HasSetField)
