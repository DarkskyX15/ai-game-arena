import pytest
from tests.conftest import _test_ctx
from reactpie import (
    RClass, reactive, reactive_self,
    ReactBase, ReactContext, ReactRouter,
    DeltaType, ReactID, RList, RDict, RSet,
)
from tests.conftest import _test_router


@_test_router
class Leaf(RClass):
    val = reactive(int, default=0)


@_test_router
class Branch(RClass):
    name = reactive(str, default="branch")
    leaf = reactive(Leaf)


@_test_router
class Tree(RClass):
    name = reactive(str, default="tree")
    branch = reactive(Branch)


class TestReactiveLiveDie:
    def test_live_increments_count(self):
        obj = Leaf()
        assert obj.__rp_live__ == 0
        obj.reactive_live()
        assert obj.__rp_live__ == 1

    def test_live_registers_in_context(self, ctx):
        obj = Leaf()
        assert not ctx.has_live_react(obj.__rp_rid__)
        obj.reactive_live()
        assert ctx.has_live_react(obj.__rp_rid__)

    def test_die_unregisters_from_context(self, ctx):
        obj = Leaf()
        obj.reactive_live()
        rid = obj.__rp_rid__
        assert ctx.has_live_react(rid)
        obj.reactive_die()
        assert not ctx.has_live_react(rid)

    def test_live_emits_create_delta(self, captured_deltas):
        captured_deltas.clear()
        obj = Leaf()
        obj.reactive_live()
        create_deltas = [d for d in captured_deltas if d.dtp == DeltaType.CREATE]
        assert len(create_deltas) == 1
        assert create_deltas[0].rid == obj.__rp_rid__

    def test_die_emits_delete_delta(self, captured_deltas):
        obj = Leaf()
        obj.reactive_live()
        captured_deltas.clear()
        obj.reactive_die()
        delete_deltas = [d for d in captured_deltas if d.dtp == DeltaType.DELETE]
        assert len(delete_deltas) == 1
        assert delete_deltas[0].rid == obj.__rp_rid__


class TestConnectDisconnect:
    def test_connect_sets_parent(self):
        parent = Branch()
        child = Leaf()
        pair = parent.reactive_connect(child)
        assert child.__rp_parent__ is parent
        assert pair is child

    def test_connect_calls_live(self, ctx):
        parent = Branch()
        child = Leaf()
        assert child.__rp_live__ == 0
        assert not ctx.has_live_react(child.__rp_rid__)
        parent.reactive_connect(child)
        assert child.__rp_live__ == 1
        assert ctx.has_live_react(child.__rp_rid__)

    def test_disconnect_clears_parent(self, ctx):
        parent = Branch()
        child = Leaf()
        parent.reactive_connect(child)
        parent.reactive_disconnect(child)
        assert child.__rp_parent__ is None
        assert child.__rp_live__ == 0
        assert not ctx.has_live_react(child.__rp_rid__)

    def test_disconnect_multiple_times(self):
        parent = Branch()
        child = Leaf()
        parent.reactive_connect(child)
        assert child.__rp_live__ == 1
        parent.reactive_connect(child)
        assert child.__rp_live__ == 2
        parent.reactive_disconnect(child)
        assert child.__rp_live__ == 1

    def test_disconnect_does_not_die_when_still_live(self, ctx):
        parent1 = Branch()
        parent2 = Branch()
        child = Leaf()
        parent1.reactive_connect(child)
        parent2.reactive_connect(child)
        assert child.__rp_live__ == 2
        parent1.reactive_disconnect(child)
        assert child.__rp_live__ == 1
        assert ctx.has_live_react(child.__rp_rid__)


class TestCascadeDie:
    def test_parent_die_cascades_to_child(self, ctx):
        parent = Branch()
        child = Leaf()
        parent.reactive_live()
        parent.leaf = child
        child_rid = child.__rp_rid__
        assert ctx.has_live_react(child_rid)
        parent.reactive_die()
        assert not ctx.has_live_react(parent.__rp_rid__)
        assert not ctx.has_live_react(child_rid)

    def test_deep_cascade(self, ctx):
        tree = Tree()
        branch = Branch()
        leaf = Leaf()
        tree.reactive_live()
        tree.branch = branch
        branch.leaf = leaf
        leaf_rid = leaf.__rp_rid__
        branch_rid = branch.__rp_rid__
        tree_rid = tree.__rp_rid__
        tree.reactive_die()
        assert not ctx.has_live_react(tree_rid)
        assert not ctx.has_live_react(branch_rid)
        assert not ctx.has_live_react(leaf_rid)

    def test_die_only_when_live_zero(self, ctx):
        child = Leaf()
        child.reactive_live()
        rid = child.__rp_rid__
        child.__rp_live__ = 2
        child.reactive_die()
        assert child.__rp_live__ == 1
        assert ctx.has_live_react(rid)
        child.reactive_die()
        assert child.__rp_live__ == 0
        assert not ctx.has_live_react(rid)


class TestContainerLifecycle:
    def test_container_children_connected_on_append(self, router, captured_deltas):
        lst = RList.reactive_from(router, [])
        child = Leaf()
        captured_deltas.clear()
        lst.append(child)
        assert child.__rp_parent__ is lst
        create_deltas = [d for d in captured_deltas if d.dtp == DeltaType.CREATE]
        assert len(create_deltas) >= 1

    def test_container_die_cascades_to_children(self, ctx, router):
        lst = RList.reactive_from(router, [])
        child = Leaf()
        lst.reactive_live()
        lst.append(child)
        child_rid = child.__rp_rid__
        assert ctx.has_live_react(child_rid)
        lst.reactive_die()
        assert not ctx.has_live_react(child_rid)


class TestRClassAutoLifecycle:
    def test_assign_reactive_field_connects(self, ctx):
        parent = Branch()
        child = Leaf()
        assert child.__rp_live__ == 0
        parent.leaf = child
        assert child.__rp_parent__ is parent
        assert child.__rp_live__ == 1
        assert ctx.has_live_react(child.__rp_rid__)

    def test_replace_reactive_field_disconnects_old(self, ctx):
        parent = Branch()
        child1 = Leaf()
        child2 = Leaf()
        parent.leaf = child1
        old_rid = child1.__rp_rid__
        parent.leaf = child2
        assert child1.__rp_parent__ is None
        assert child1.__rp_live__ == 0
        assert not ctx.has_live_react(old_rid)
        assert child2.__rp_parent__ is parent

_test_ctx.include_type(Leaf, Branch, Tree)
