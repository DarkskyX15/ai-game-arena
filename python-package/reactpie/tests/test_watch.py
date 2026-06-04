import pytest
from reactpie import RClass, reactive, watch, ReactBase, ReactiveDelta, DeltaType
from tests.conftest import _test_router, _test_ctx


@_test_router
class WatchedObj(RClass):
    x = reactive(int, default=0)
    y = reactive(str, default="")

_test_ctx.include_type(WatchedObj)


class TestWatchCallbackDirect:
    def test_watch_all_delta_types(self, captured_deltas):
        obj = WatchedObj()
        calls = []

        def cb(instance, delta):
            calls.append(delta)
            return False

        watch(obj, callback=cb)
        obj.x = 1
        obj.y = "a"
        obj.x = 2
        assert len(calls) == 3

    def test_watch_stop_propagation(self, captured_deltas):
        obj = WatchedObj()
        calls = []

        def cb(instance, delta):
            calls.append(delta)
            return True

        watch(obj, callback=cb)
        obj.x = 1
        assert len(calls) == 1

    def test_watch_typed_callback(self, captured_deltas):
        obj = WatchedObj()
        update_calls = []

        def on_update(instance, delta):
            update_calls.append(delta)

        watch(obj, callback=on_update, catch=DeltaType.UPDATE)
        obj.x = 1
        obj.y = "hello"
        assert len(update_calls) == 2

    def test_watch_typed_does_not_catch_other_types(self, captured_deltas):
        obj = WatchedObj()
        calls = []

        def on_clear(instance, delta):
            calls.append(delta)

        watch(obj, callback=on_clear, catch=DeltaType.CLEAR)
        obj.x = 1
        obj.y = "test"
        assert len(calls) == 0

    def test_watch_depth_filter(self, captured_deltas):
        obj = WatchedObj()
        shallow = []
        deep = []

        def cb_shallow(instance, delta):
            shallow.append(delta)

        def cb_deep(instance, delta):
            deep.append(delta)

        watch(obj, callback=cb_shallow, depth=0)
        watch(obj, callback=cb_deep, depth=10)
        obj.x = 1
        assert len(shallow) == 1
        assert len(deep) == 1

    def test_watch_priority_ordering(self, captured_deltas):
        obj = WatchedObj()
        order = []

        def cb_high(instance, delta):
            order.append("high")

        def cb_low(instance, delta):
            order.append("low")

        watch(obj, callback=cb_low, priority=100)
        watch(obj, callback=cb_high, priority=0)
        obj.x = 1
        assert order[0] == "high"
        assert order[1] == "low"


class TestWatchDecorator:
    def test_decorator_pattern(self, captured_deltas):
        obj = WatchedObj()
        calls = []

        @watch(obj, priority=10, depth=5)
        def handler(instance, delta):
            calls.append(delta)
            return None

        obj.x = 1
        assert len(calls) == 1
        assert calls[0].dtp == DeltaType.UPDATE

    def test_decorator_with_type_filter(self, captured_deltas):
        obj = WatchedObj()
        calls = []

        @watch(obj, catch=DeltaType.UPDATE)
        def on_update(instance, delta):
            calls.append(delta)

        obj.x = 42
        assert len(calls) == 1


class TestWatchCancel:
    def test_cancel_removes_callback(self, captured_deltas):
        obj = WatchedObj()
        calls = []

        def cb(instance, delta):
            calls.append(delta)

        watch(obj, callback=cb)
        obj.x = 1
        assert len(calls) == 1

        obj.reactive_cancel(cb)
        obj.x = 2
        assert len(calls) == 1

    def test_cancel_typed_callback(self, captured_deltas):
        obj = WatchedObj()
        calls = []

        def cb(instance, delta):
            calls.append(delta)

        watch(obj, callback=cb, catch=DeltaType.UPDATE)
        obj.x = 1
        assert len(calls) == 1

        obj.reactive_cancel(cb)
        obj.x = 2
        assert len(calls) == 1


class TestWatchArgumentPassing:
    def test_instance_matches(self, captured_deltas):
        obj = WatchedObj()
        received_instance = []

        def cb(instance, delta):
            received_instance.append(instance)

        watch(obj, callback=cb)
        obj.x = 1
        assert received_instance[0] is obj

    def test_delta_has_correct_fields(self, captured_deltas):
        obj = WatchedObj()
        received_deltas = []

        def cb(instance, delta):
            received_deltas.append(delta)

        watch(obj, callback=cb)
        obj.x = 42
        d = received_deltas[0]
        assert d.rid == obj.__rp_rid__
        assert d.dtp == DeltaType.UPDATE
        assert d.data == 42
