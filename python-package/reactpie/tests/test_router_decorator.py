import pytest
from reactpie import (
    RClass, reactive,
    ReactContext, ReactRouter,
    ReactiveDelta, DeltaType, MultiDelta,
)


class TestRouterDecorator:
    def test_router_sets_class_attributes(self):
        ctx = ReactContext()
        router = ctx.create_router("my")

        @router
        class Obj(RClass):
            x = reactive(int, default=0)

        assert Obj.__reactive_router__ is router
        assert Obj.__reactive_context__ is ctx

    def test_instance_uses_router(self):
        ctx = ReactContext()
        router = ctx.create_router("my")

        @router
        class Obj(RClass):
            x = reactive(int, default=0)

        obj = Obj()
        assert obj.__rp_router__ is router
        assert obj.__rp_context__ is ctx

    def test_default_router_without_decorator(self):
        class Obj(RClass):
            x = reactive(int, default=0)

        from reactpie import default_router, default_context
        obj = Obj()
        assert obj.__rp_router__ is default_router
        assert obj.__rp_context__ is default_context


class TestClientNoDeltaPush:
    def test_client_context_propagate_returns_early(self):
        ctx = ReactContext()
        ctx.is_client = True
        router = ctx.create_router("client")

        @router
        class Obj(RClass):
            x = reactive(int, default=0)
        ctx.include_type(Obj)

        deltas = []
        router.push_delta = lambda d: deltas.append(d)

        from reactpie.client import ReactClient
        client = ReactClient(context=ctx)
        client.include_type(Obj)
        tid = client._context.get_type_id(Obj)
        dump = Obj().reactive_dump()
        create_d = ReactiveDelta(1, tid, DeltaType.CREATE, dump)
        client.push(MultiDelta([create_d]).serialize())

        instance = client._context.get_live_react(1)
        instance.x = 99
        assert len(deltas) == 0
