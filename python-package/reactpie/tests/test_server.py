import asyncio
import pytest
from reactpie import (
    RClass, reactive,
    ReactiveDelta, DeltaType, MultiDelta,
)
from reactpie.server import ReactServer


def make_router(server, name="test", interval=None):
    router = server.create_router(name)
    if interval is not None:
        router.set_mode(interval)
    return router


class TestServerInit:
    def test_default_context(self):
        server = ReactServer(context=None)
        assert server._context.is_client is False
        assert len(server._routers) == 0
        assert len(server._buffers) == 0

    def test_custom_context(self):
        from reactpie import ReactContext
        ctx = ReactContext()
        server = ReactServer(context=ctx)
        assert server._context is ctx


class TestServerAppend:
    def test_append_instant_router(self):
        server = ReactServer(context=None)
        router = make_router(server)
        server.append(router)
        assert len(server._routers) == 1
        assert len(server._buffers) == 0

    def test_append_batch_router(self):
        server = ReactServer(context=None)
        router = make_router(server, interval=0.1)
        server.append(router)
        assert len(server._routers) == 1
        assert len(server._buffers) == 1


class TestServerInstantMode:
    def test_delta_goes_to_queue(self):
        server = ReactServer(context=None)
        router = make_router(server)
        server.append(router)

        @router
        class Obj(RClass):
            x = reactive(int, default=0)
        server.include_type(Obj)
        obj = Obj()
        obj.x = 42
        assert not server._queue.empty()

    def test_delta_is_multi_delta_packet(self):
        server = ReactServer(context=None)
        router = make_router(server)
        server.append(router)

        @router
        class Obj(RClass):
            x = reactive(int, default=0)
        server.include_type(Obj)
        obj = Obj()
        obj.x = 99
        packet = server._queue.get_nowait()
        md = MultiDelta.deserialize(packet)
        assert len(md.deltas) == 1
        assert md.deltas[0].dtp == DeltaType.UPDATE

    def test_multiple_deltas_queued(self):
        server = ReactServer(context=None)
        router = make_router(server)
        server.append(router)

        @router
        class Obj(RClass):
            x = reactive(int, default=0)
        server.include_type(Obj)
        obj = Obj()
        obj.x = 1
        obj.x = 2
        obj.x = 3
        count = 0
        while not server._queue.empty():
            server._queue.get_nowait()
            count += 1
        assert count == 3


class TestServerCollect:
    def test_collect_emits_create_delta(self):
        server = ReactServer(context=None)
        router = make_router(server)
        server.append(router)

        @router
        class Obj(RClass):
            x = reactive(int, default=0)
        server.include_type(Obj)
        obj = Obj()
        while not server._queue.empty():
            server._queue.get_nowait()
        server.collect(obj)
        create_count = 0
        while not server._queue.empty():
            d = server._queue.get_nowait()
            if MultiDelta.deserialize(d).deltas[0].dtp == DeltaType.CREATE:
                create_count += 1
        assert create_count == 1


class TestServerIncludeType:
    def test_include_type_registers(self):
        server = ReactServer(context=None)

        class TmpObj(RClass):
            y = reactive(int, default=-1)
        server.include_type(TmpObj)
        tid = server._context.get_type_id(TmpObj)
        assert tid != -1


class TestServerSplit:
    def test_batch_buffer_split(self):
        server = ReactServer(context=None)
        router = make_router(server, interval=0.01)
        server.append(router)

        @router
        class Obj(RClass):
            x = reactive(int, default=0)
        server.include_type(Obj)
        obj = Obj()
        for i in range(10):
            obj.x = i
        buffer = server._buffers[0]
        multi = MultiDelta(list(buffer))
        chunks = multi.split(server.MAX_PACKET_BYTES)
        for chunk in chunks:
            md = MultiDelta.deserialize(chunk)
            assert len(md.deltas) > 0


class TestServerCreateRouter:
    def test_create_router_uses_server_context(self):
        server = ReactServer(context=None)
        router = server.create_router("my_router")
        assert router.name == "my_router"
        assert router.context is server._context


class TestServerServe:
    def test_serve_yields_from_instant_router(self):
        import asyncio

        async def run():
            server = ReactServer(context=None)
            router = server.create_router("serve_inst")
            server.append(router)

            @router
            class Obj(RClass):
                x = reactive(int, default=0)
            server.include_type(Obj)

            obj = Obj()
            obj.x = 1
            obj.x = 2

            packets = []

            async def consumer():
                async for packet in server.serve():
                    packets.append(packet)

            task = asyncio.ensure_future(consumer())
            await asyncio.sleep(0.05)
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
            await server.wait_stop()

            assert len(packets) >= 2
            for p in packets:
                md = MultiDelta.deserialize(p)
                assert len(md.deltas) == 1

        asyncio.run(run())
