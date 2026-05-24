import pytest
from tests.conftest import _test_ctx, _test_router
from reactpie import RClass, reactive, reactive_self, RList, RDict, RSet, ReactBase


class BasicAnchorInit(RClass):
    r_int = reactive(int, default=10)
    r_int_fac = reactive(int, factory=lambda: 100)
    r_float = reactive(float, default=10.0)
    r_float_fac = reactive(float, factory=lambda: 100.0)
    r_str = reactive(str, default="hello")
    r_str_fac = reactive(str, factory=lambda: "hello_fac")
    r_bool = reactive(bool, default=False)
    r_bool_fac = reactive(bool, factory=lambda: True)


class ContainerAnchorInit(RClass):
    r_list = reactive(list, default=[1, 2, 3])
    r_list_fac = reactive(list, factory=lambda: [4, 5, 6])
    r_dict = reactive(dict, default={"a": 1, "b": 2})
    r_dict_fac = reactive(dict, factory=lambda: {"a": 100, "b": 200})
    r_set = reactive(set, default={1, 2, 3})
    r_set_fac = reactive(set, factory=lambda: {4, 5, 6})


class RecursiveContainerAnchorInit(RClass):
    r_list = reactive(list, default=[1, [3, 4], [5, 6]])
    r_dict = reactive(dict, default={"a": 1, "b": {"c": 2}, "d": {3, 4}})
    r_set = reactive(set, default={1, 2, 3, 4, 5})


class SubclassReactInitBase(RClass):
    r_x = reactive(int, default=10)


class SubclassReactInit(SubclassReactInitBase):
    r_y = reactive(int, default=20)


@_test_router
class RecursiveReactInitBase(RClass):
    r_x = reactive(int, default=40)


@_test_router
class RecursiveReactInit(RClass):
    r_x = reactive(int, default=30)
    r_react = reactive(RecursiveReactInitBase, factory=RecursiveReactInitBase)


@_test_router
class RecursiveReactContainerInit(RClass):
    r_x = reactive(int, factory=lambda: 50)
    r_list = reactive(list, factory=lambda: [1, RecursiveReactInit(100), [3, 2]])
    r_self: "RecursiveReactContainerInit" = reactive_self()


@_test_router
class SelfRefInit(RClass):
    name = reactive(str, default="root")
    child: "SelfRefInit" = reactive_self()


class NoDefaultInit(RClass):
    a = reactive(int)
    b = reactive(str)


@_test_router
class MixedContainerReactiveInit(RClass):
    items = reactive(list, factory=list)
    metadata = reactive(dict, default={})
    owner = reactive(SelfRefInit, factory=SelfRefInit)


class TestBasicAnchorInit:
    def test_default_values(self):
        obj = BasicAnchorInit()
        assert obj.r_int == 10
        assert obj.r_float == 10.0
        assert obj.r_str == "hello"
        assert obj.r_bool is False

    def test_factory_values(self):
        obj = BasicAnchorInit()
        assert obj.r_int_fac == 100
        assert obj.r_float_fac == 100.0
        assert obj.r_str_fac == "hello_fac"
        assert obj.r_bool_fac is True

    def test_has_rid(self):
        obj = BasicAnchorInit()
        assert isinstance(obj.__rp_rid__, int)
        assert obj.__rp_rid__ > 0

    def test_no_default_or_factory_is_none(self):
        obj = NoDefaultInit()
        assert obj.a is None
        assert obj.b is None


class TestContainerAnchorInit:
    def test_rlist_wrapping(self):
        obj = ContainerAnchorInit()
        assert isinstance(obj.r_list, RList)
        assert list(obj.r_list) == [1, 2, 3]

    def test_rlist_factory_wrapping(self):
        obj = ContainerAnchorInit()
        assert isinstance(obj.r_list_fac, RList)
        assert list(obj.r_list_fac) == [4, 5, 6]

    def test_rdict_wrapping(self):
        obj = ContainerAnchorInit()
        assert isinstance(obj.r_dict, RDict)
        assert dict(obj.r_dict) == {"a": 1, "b": 2}

    def test_rdict_factory_wrapping(self):
        obj = ContainerAnchorInit()
        assert isinstance(obj.r_dict_fac, RDict)
        assert dict(obj.r_dict_fac) == {"a": 100, "b": 200}

    def test_rset_wrapping(self):
        obj = ContainerAnchorInit()
        assert isinstance(obj.r_set, RSet)
        assert obj.r_set == {1, 2, 3}

    def test_rset_factory_wrapping(self):
        obj = ContainerAnchorInit()
        assert isinstance(obj.r_set_fac, RSet)
        assert obj.r_set_fac == {4, 5, 6}

    def test_container_elements_are_not_reactive(self):
        obj = ContainerAnchorInit()
        assert not isinstance(obj.r_list[0], ReactBase)
        assert not isinstance(list(obj.r_dict.values())[0], ReactBase)


class TestRecursiveContainer:
    def test_nested_list_wrapping(self):
        obj = RecursiveContainerAnchorInit()
        assert isinstance(obj.r_list, RList)
        assert isinstance(obj.r_list[1], RList)
        assert isinstance(obj.r_list[2], RList)

    def test_nested_list_values(self):
        obj = RecursiveContainerAnchorInit()
        assert obj.r_list[0] == 1
        assert list(obj.r_list[1]) == [3, 4]
        assert list(obj.r_list[2]) == [5, 6]

    def test_nested_dict_wrapping(self):
        obj = RecursiveContainerAnchorInit()
        assert isinstance(obj.r_dict, RDict)
        assert isinstance(obj.r_dict["b"], RDict)

    def test_nested_dict_values(self):
        obj = RecursiveContainerAnchorInit()
        assert obj.r_dict["a"] == 1
        assert dict(obj.r_dict["b"]) == {"c": 2}
        assert isinstance(obj.r_dict["d"], RSet)
        assert obj.r_dict["d"] == {3, 4}

    def test_nested_set(self):
        obj = RecursiveContainerAnchorInit()
        assert isinstance(obj.r_set, RSet)
        assert obj.r_set == {1, 2, 3, 4, 5}

    def test_nested_container_parent_links(self):
        obj = RecursiveContainerAnchorInit()
        assert obj.r_dict["b"].__rp_parent__ is obj.r_dict


class TestSubclassInheritance:
    def test_base_fields_inherited(self):
        obj = SubclassReactInit()
        assert obj.r_x == 10
        assert obj.r_y == 20

    def test_has_both_fields(self):
        obj = SubclassReactInit()
        assert "r_x" in obj.__reactive__
        assert "r_y" in obj.__reactive__

    def test_child_class_separate_from_parent(self):
        base = SubclassReactInitBase()
        child = SubclassReactInit()
        assert "r_y" not in base.__reactive__
        assert "r_y" in child.__reactive__


class TestRecursiveReactInit:
    def test_basic_recursive(self):
        obj = RecursiveReactInit()
        assert obj.r_x == 30
        assert isinstance(obj.r_react, RecursiveReactInitBase)

    def test_recursive_with_arg(self):
        obj = RecursiveReactInit(arg=100)
        assert obj.r_x == 30
        assert obj.r_react.r_x == 40

    def test_reactive_field_is_connected(self):
        obj = RecursiveReactInit()
        assert obj.r_react.__rp_parent__ is obj
        assert obj.r_react.__rp_live__ >= 1

    def test_reacts_list(self):
        obj = RecursiveReactInit()
        reacts = obj.reactive_reacts()
        assert obj.r_react in reacts


class TestSelfReferencing:
    def test_self_ref_default_none(self):
        obj = SelfRefInit()
        assert obj.name == "root"
        assert obj.child is None

    def test_self_ref_assignment(self):
        a = SelfRefInit()
        b = SelfRefInit(name="child")
        a.child = b
        assert a.child is b
        assert b.__rp_parent__ is a


class TestMixedContainerReactive:
    def test_mixed_fields(self):
        obj = MixedContainerReactiveInit()
        assert isinstance(obj.items, RList)
        assert isinstance(obj.metadata, RDict)
        assert isinstance(obj.owner, SelfRefInit)

    def test_default_empty_list(self):
        obj = MixedContainerReactiveInit()
        assert list(obj.items) == []

    def test_default_empty_dict(self):
        obj = MixedContainerReactiveInit()
        assert dict(obj.metadata) == {}

_test_ctx.include_type(BasicAnchorInit, ContainerAnchorInit, RecursiveContainerAnchorInit, SubclassReactInitBase, SubclassReactInit, RecursiveReactInitBase, RecursiveReactInit, RecursiveReactContainerInit, SelfRefInit, NoDefaultInit, MixedContainerReactiveInit)
