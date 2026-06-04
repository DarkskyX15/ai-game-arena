import pytest
from reactpie import (
    RClass, reactive,
    ReactID, ReactiveDelta, DeltaType, MultiDelta,
    RList,
)
from reactpie.client import ReactClient


class ClientTestObj(RClass):
    a = reactive(int, default=0)
    b = reactive(str, default="")


class ClientTestParent(RClass):
    name = reactive(str, default="parent")
    child = reactive(ClientTestObj)


class TestClientInit:
    def test_is_client_context(self):
        client = ReactClient()
        assert client._context.is_client is True

    def test_has_router(self):
        client = ReactClient()
        assert client._router.is_client is True


class TestClientIncludeType:
    def test_include_type_registers(self):
        client = ReactClient()
        client.include_type(ClientTestObj)
        tid = client._context.get_type_id(ClientTestObj)
        assert tid != -1


class TestClientPushCreate:
    def test_push_create_calls_on_create(self):
        client = ReactClient()
        client.include_type(ClientTestObj)
        created = []

        @client.on_create(ClientTestObj)
        def handle(instance):
            created.append(instance)

        tid = client._context.get_type_id(ClientTestObj)
        dump = ClientTestObj().reactive_dump()
        d = ReactiveDelta(99, tid, DeltaType.ROOT, dump)
        packet = MultiDelta([d]).serialize()
        client.push(packet)
        assert len(created) == 1
        assert created[0].a == 0
        assert created[0].b == ""

    def test_push_create_registers_instance(self):
        client = ReactClient()
        client.include_type(ClientTestObj)
        tid = client._context.get_type_id(ClientTestObj)
        dump = ClientTestObj().reactive_dump()
        d = ReactiveDelta(42, tid, DeltaType.CREATE, dump)
        client.push(MultiDelta([d]).serialize())
        instance = client._context.get_live_react(42)
        assert instance is not None
        assert instance.__rp_rid__ == 42

    def test_push_create_with_react_id_child(self):
        client = ReactClient()
        client.include_type(ClientTestObj)
        client.include_type(ClientTestParent)

        child_tid = client._context.get_type_id(ClientTestObj)
        child_dump = ClientTestObj().reactive_dump()
        child_delta = ReactiveDelta(10, child_tid, DeltaType.CREATE, child_dump)
        client.push(MultiDelta([child_delta]).serialize())

        parent_tid = client._context.get_type_id(ClientTestParent)
        parent_dump = ("parent", ReactID(10))
        parent_delta = ReactiveDelta(20, parent_tid, DeltaType.CREATE, parent_dump)
        client.push(MultiDelta([parent_delta]).serialize())

        parent = client._context.get_live_react(20)
        assert parent is not None
        assert parent.name == "parent"
        assert parent.child is not None
        assert parent.child.__rp_rid__ == 10


class TestClientPushDelete:
    def test_push_delete_calls_on_delete(self):
        client = ReactClient()
        client.include_type(ClientTestObj)
        deleted = []

        @client.on_delete(ClientTestObj)
        def handle(instance):
            deleted.append(instance)

        tid = client._context.get_type_id(ClientTestObj)
        dump = ClientTestObj().reactive_dump()
        create_d = ReactiveDelta(7, tid, DeltaType.CREATE, dump)
        client.push(MultiDelta([create_d]).serialize())

        holder_tid = client._context.get_type_id(RList)
        holder_dump = [ReactID(7)]
        holder_d = ReactiveDelta(1, holder_tid, DeltaType.ROOT, holder_dump)
        client.push(MultiDelta([holder_d]).serialize())

        remove_d = ReactiveDelta(1, 0, DeltaType.REMOVE, ReactID(7))
        client.push(MultiDelta([remove_d]).serialize())
        assert len(deleted) == 1
        assert deleted[0].__rp_rid__ == 7

    def test_push_delete_unregisters(self):
        client = ReactClient()
        client.include_type(ClientTestObj)
        tid = client._context.get_type_id(ClientTestObj)
        dump = ClientTestObj().reactive_dump()
        create_d = ReactiveDelta(5, tid, DeltaType.CREATE, dump)
        client.push(MultiDelta([create_d]).serialize())

        holder_tid = client._context.get_type_id(RList)
        holder_dump = [ReactID(5)]
        holder_d = ReactiveDelta(2, holder_tid, DeltaType.ROOT, holder_dump)
        client.push(MultiDelta([holder_d]).serialize())

        remove_d = ReactiveDelta(2, 0, DeltaType.REMOVE, ReactID(5))
        client.push(MultiDelta([remove_d]).serialize())
        assert client._context.get_live_react(5) is None


class TestClientPushUpdate:
    def test_push_update_applies_patch(self):
        client = ReactClient()
        client.include_type(ClientTestObj)
        tid = client._context.get_type_id(ClientTestObj)
        dump = ClientTestObj().reactive_dump()
        create_d = ReactiveDelta(3, tid, DeltaType.CREATE, dump)
        client.push(MultiDelta([create_d]).serialize())

        update_d = ReactiveDelta(3, ClientTestObj.__reactive_types__["a"],
                                 DeltaType.UPDATE, 42)
        client.push(MultiDelta([update_d]).serialize())
        instance = client._context.get_live_react(3)
        assert instance.a == 42


class TestClientPushMultiDelta:
    def test_push_processes_all_deltas(self):
        client = ReactClient()
        client.include_type(ClientTestObj)
        tid = client._context.get_type_id(ClientTestObj)

        dump1 = ClientTestObj().reactive_dump()
        dump2 = ClientTestObj().reactive_dump()
        deltas = [
            ReactiveDelta(1, tid, DeltaType.CREATE, dump1),
            ReactiveDelta(2, tid, DeltaType.CREATE, dump2),
        ]
        client.push(MultiDelta(deltas).serialize())
        assert client._context.get_live_react(1) is not None
        assert client._context.get_live_react(2) is not None
