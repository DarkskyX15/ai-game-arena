import logging
import asyncio
import pytest
from reactpie import (
    RClass, reactive, RList,
    ReactiveDelta, DeltaType, MultiDelta, ReactID,
)
from reactpie.server import ReactServer
from reactpie.client import ReactClient


class TestEndToEnd:
    def test_create_and_update_via_queue(self):
        server = ReactServer(context=None)
        client = ReactClient()
        router = server.create_router("e2e")
        server.append(router)

        @router
        class Obj(RClass):
            name = reactive(str, default="init")
            val = reactive(int, default=0)

        server.include_type(Obj)
        client.include_type(Obj)

        created = []

        @client.on_create(Obj)
        def handle(instance):
            created.append(instance)

        obj = Obj()
        server.collect(obj)
        obj.val = 42
        obj.name = "updated"

        while not server._queue.empty():
            packet = server._queue.get_nowait()
            client.push(packet)

        assert len(created) == 1
        inst = created[0]
        assert inst.val == 42
        assert inst.name == "updated"

    def test_delete_with_on_delete_callback(self):
        server = ReactServer(context=None)
        client = ReactClient()
        router = server.create_router("e2e_del_cb")
        server.append(router)

        @router
        class Obj(RClass):
            x = reactive(int, default=0)

        server.include_type(Obj)
        client.include_type(Obj)

        deleted = []

        @client.on_delete(Obj)
        def handle(instance):
            deleted.append(instance)

        obj = Obj()
        obj.x = 99
        holder = RList.reactive_from(router, [obj])
        server.collect(holder)

        rid = obj.__rp_rid__
        holder.remove(obj)

        while not server._queue.empty():
            packet = server._queue.get_nowait()
            client.push(packet)

        assert len(deleted) == 1
        assert deleted[0].__rp_rid__ == rid
        assert client._context.get_live_react(rid) is None

    def test_serve_with_instant_router(self):
        async def run():
            server = ReactServer(context=None)
            client = ReactClient()
            router = server.create_router("e2e_serve")
            server.append(router)

            @router
            class Obj(RClass):
                x = reactive(int, default=0)

            server.include_type(Obj)
            client.include_type(Obj)

            logging.error(server._context._types, client._context._types)

            created = []

            @client.on_create(Obj)
            def handle(instance):
                created.append(instance)

            obj = Obj()
            server.collect(obj)
            obj.x = 77

            async def consumer():
                async for packet in server.serve():
                    client.push(packet)

            task = asyncio.ensure_future(consumer())
            await asyncio.sleep(0.05)
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
            await server.wait_stop()

            assert len(created) == 1
            assert created[0].x == 77

        asyncio.run(run())
