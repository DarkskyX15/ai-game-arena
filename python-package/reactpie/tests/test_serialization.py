import pytest
import struct
from reactpie import ReactiveDelta, DeltaType, ReactID


def zigzag_encode(v):
    if v >= 0:
        return v << 1
    return ((-v) << 1) - 1


def zigzag_decode(v):
    if v & 1:
        return -(v >> 1) - 1
    return v >> 1


def leb128_u_encode(v):
    result = bytearray()
    while v > 0x7F:
        result.append((v & 0x7F) | 0x80)
        v >>= 7
    result.append(v & 0x7F)
    return bytes(result)


class TestZigZag:
    def test_positive(self):
        assert zigzag_encode(0) == 0
        assert zigzag_encode(1) == 2
        assert zigzag_encode(2) == 4
        assert zigzag_encode(100) == 200

    def test_negative(self):
        assert zigzag_encode(-1) == 1
        assert zigzag_encode(-2) == 3
        assert zigzag_encode(-100) == 199

    def test_roundtrip(self):
        for v in [0, 1, -1, 42, -42, 1000, -1000, 2**30, -(2**30)]:
            assert zigzag_decode(zigzag_encode(v)) == v


class TestLEB128:
    def test_small_values(self):
        for v in [0, 1, 42, 127]:
            encoded = leb128_u_encode(v)
            assert len(encoded) == 1

    def test_larger_values(self):
        assert len(leb128_u_encode(128)) == 2
        assert len(leb128_u_encode(16383)) == 2
        assert len(leb128_u_encode(16384)) == 3

    def test_roundtrip(self):
        for v in [0, 1, 42, 127, 128, 256, 16383, 16384, 100000, 2**28]:
            encoded = leb128_u_encode(v)
            decoded = 0
            shift = 0
            for byte in encoded:
                decoded |= (byte & 0x7F) << shift
                shift += 7
                if not (byte & 0x80):
                    break
            assert decoded == v


class TestReactiveDeltaSerialize:
    def test_update_primitive(self):
        d = ReactiveDelta(1, 2, DeltaType.UPDATE, 42)
        data = d.serialize()
        d2 = ReactiveDelta.deserialize(data)
        assert d2.rid == 1
        assert d2.tid == 2
        assert d2.dtp == DeltaType.UPDATE
        assert d2.data == 42

    def test_create_null(self):
        d = ReactiveDelta(1, 0, DeltaType.CREATE, None)
        data = d.serialize()
        d2 = ReactiveDelta.deserialize(data)
        assert d2.dtp == DeltaType.CREATE
        assert d2.data is None

    def test_update_string(self):
        d = ReactiveDelta(5, 3, DeltaType.UPDATE, "hello")
        data = d.serialize()
        d2 = ReactiveDelta.deserialize(data)
        assert d2.rid == 5
        assert d2.tid == 3
        assert d2.data == "hello"

    def test_update_float(self):
        d = ReactiveDelta(1, 0, DeltaType.UPDATE, 3.14)
        data = d.serialize()
        d2 = ReactiveDelta.deserialize(data)
        assert abs(d2.data - 3.14) < 1e-9

    def test_update_bool_true(self):
        d = ReactiveDelta(1, 0, DeltaType.UPDATE, True)
        data = d.serialize()
        d2 = ReactiveDelta.deserialize(data)
        assert d2.data is True

    def test_update_bool_false(self):
        d = ReactiveDelta(1, 0, DeltaType.UPDATE, False)
        data = d.serialize()
        d2 = ReactiveDelta.deserialize(data)
        assert d2.data is False

    def test_update_react_id(self):
        rid = ReactID(42)
        d = ReactiveDelta(1, 0, DeltaType.UPDATE, rid)
        data = d.serialize()
        d2 = ReactiveDelta.deserialize(data)
        assert isinstance(d2.data, ReactID)
        assert d2.data.rid == 42

    def test_update_list(self):
        d = ReactiveDelta(1, 0, DeltaType.EXTEND, [1, 2, 3])
        data = d.serialize()
        d2 = ReactiveDelta.deserialize(data)
        assert d2.data == [1, 2, 3]

    def test_update_dict(self):
        d = ReactiveDelta(1, 0, DeltaType.UPDATE, {"a": 1, "b": 2})
        data = d.serialize()
        d2 = ReactiveDelta.deserialize(data)
        assert d2.data == {"a": 1, "b": 2}

    def test_update_tuple(self):
        d = ReactiveDelta(1, 0, DeltaType.INSERT, (0, 42))
        data = d.serialize()
        d2 = ReactiveDelta.deserialize(data)
        assert d2.data == (0, 42)

    def test_update_set(self):
        d = ReactiveDelta(1, 0, DeltaType.UPDATE, {1, 2, 3})
        data = d.serialize()
        d2 = ReactiveDelta.deserialize(data)
        assert d2.data == {1, 2, 3}

    def test_update_bytes(self):
        d = ReactiveDelta(1, 0, DeltaType.UPDATE, b"hello")
        data = d.serialize()
        d2 = ReactiveDelta.deserialize(data)
        assert d2.data == b"hello"

    def test_update_negative_int(self):
        d = ReactiveDelta(1, 0, DeltaType.UPDATE, -42)
        data = d.serialize()
        d2 = ReactiveDelta.deserialize(data)
        assert d2.data == -42

    def test_update_nested_list(self):
        d = ReactiveDelta(1, 0, DeltaType.UPDATE, [1, [2, 3], {"a": 1}])
        data = d.serialize()
        d2 = ReactiveDelta.deserialize(data)
        assert d2.data == [1, [2, 3], {"a": 1}]

    def test_update_nested_dict(self):
        d = ReactiveDelta(1, 0, DeltaType.UPDATE, {"a": [1, 2], "b": {"c": 3}})
        data = d.serialize()
        d2 = ReactiveDelta.deserialize(data)
        assert d2.data == {"a": [1, 2], "b": {"c": 3}}

    def test_all_delta_types(self):
        for dt in DeltaType:
            d = ReactiveDelta(1, 0, dt, None)
            data = d.serialize()
            d2 = ReactiveDelta.deserialize(data)
            assert d2.dtp == dt
            assert d2.rid == 1
            assert d2.tid == 0

    def test_large_rid(self):
        d = ReactiveDelta(0xFFFFFFFF, 0xFFFF, DeltaType.UPDATE, 1)
        data = d.serialize()
        d2 = ReactiveDelta.deserialize(data)
        assert d2.rid == 0xFFFFFFFF
        assert d2.tid == 0xFFFF

    def test_repr(self):
        d = ReactiveDelta(1, 2, DeltaType.UPDATE, 42)
        r = repr(d)
        assert "UPDATE" in r
        assert "42" in r
