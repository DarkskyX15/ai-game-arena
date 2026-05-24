import pytest
import struct
from reactpie import ReactiveDelta, DeltaType, ReactID, MultiDelta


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


class TestReactiveDeltaDeserializeFrom:
    def test_deserialize_from_offset(self):
        d = ReactiveDelta(1, 2, DeltaType.UPDATE, 42)
        data = d.serialize()
        d2, new_offset = ReactiveDelta.deserialize_from(data, 0)
        assert d2.rid == 1
        assert d2.data == 42
        assert new_offset == len(data)

    def test_deserialize_from_nonzero_offset(self):
        d = ReactiveDelta(1, 2, DeltaType.UPDATE, 42)
        data = b"\x00" * 10 + d.serialize()
        d2, new_offset = ReactiveDelta.deserialize_from(data, 10)
        assert d2.rid == 1
        assert d2.data == 42
        assert new_offset == len(data)

    def test_deserialize_from_string_with_offset(self):
        d = ReactiveDelta(5, 3, DeltaType.UPDATE, "hello")
        data = d.serialize()
        d2, off = ReactiveDelta.deserialize_from(data, 0)
        assert d2.rid == 5
        assert d2.data == "hello"

    def test_deserialize_from_matches_deserialize(self):
        d = ReactiveDelta(1, 0, DeltaType.UPDATE, {"a": [1, 2]})
        data = d.serialize()
        d1 = ReactiveDelta.deserialize(data)
        d2, _ = ReactiveDelta.deserialize_from(data, 0)
        assert d1.rid == d2.rid
        assert d1.tid == d2.tid
        assert d1.dtp == d2.dtp
        assert d1.data == d2.data


class TestMultiDeltaSerialize:
    def test_empty(self):
        md = MultiDelta([])
        data = md.serialize()
        assert data[0:2] == b"RD"
        assert data[2] == 1
        assert int.from_bytes(data[3:5], 'little') == 0
        assert len(data) == 5

    def test_single_delta(self):
        d = ReactiveDelta(1, 2, DeltaType.UPDATE, 42)
        md = MultiDelta([d])
        data = md.serialize()
        md2 = MultiDelta.deserialize(data)
        assert len(md2.deltas) == 1
        assert md2.deltas[0].rid == 1
        assert md2.deltas[0].data == 42

    def test_multiple_deltas(self):
        d1 = ReactiveDelta(1, 0, DeltaType.UPDATE, 10)
        d2 = ReactiveDelta(2, 1, DeltaType.APPEND, "hello")
        d3 = ReactiveDelta(3, 0, DeltaType.DELETE, None)
        md = MultiDelta([d1, d2, d3])
        data = md.serialize()
        md2 = MultiDelta.deserialize(data)
        assert len(md2.deltas) == 3
        assert md2.deltas[0].rid == 1
        assert md2.deltas[0].data == 10
        assert md2.deltas[1].rid == 2
        assert md2.deltas[1].data == "hello"
        assert md2.deltas[2].rid == 3
        assert md2.deltas[2].data is None

    def test_various_delta_types(self):
        deltas = [
            ReactiveDelta(1, 0, dt, None)
            for dt in DeltaType
        ]
        md = MultiDelta(deltas)
        data = md.serialize()
        md2 = MultiDelta.deserialize(data)
        assert len(md2.deltas) == len(deltas)
        for i, dt in enumerate(DeltaType):
            assert md2.deltas[i].dtp == dt

    def test_invalid_magic_raises(self):
        with pytest.raises(ValueError):
            MultiDelta.deserialize(b"XX\x01" + (0).to_bytes(2, 'little'))

    def test_unsupported_version_raises(self):
        with pytest.raises(ValueError):
            MultiDelta.deserialize(b"RD\xFF" + (0).to_bytes(2, 'little'))


class TestMultiDeltaSplit:
    def test_empty_returns_empty(self):
        md = MultiDelta([])
        chunks = md.split(max_bytes=100)
        assert chunks == []

    def test_single_small_delta_no_split(self):
        d = ReactiveDelta(1, 0, DeltaType.UPDATE, 42)
        md = MultiDelta([d])
        chunks = md.split(max_bytes=65536)
        assert len(chunks) == 1
        md2 = MultiDelta.deserialize(chunks[0])
        assert len(md2.deltas) == 1

    def test_many_small_deltas_no_split(self):
        deltas = [ReactiveDelta(i, 0, DeltaType.UPDATE, i) for i in range(10)]
        md = MultiDelta(deltas)
        chunks = md.split(max_bytes=65536)
        assert len(chunks) == 1
        md2 = MultiDelta.deserialize(chunks[0])
        assert len(md2.deltas) == 10

    def test_split_at_delta_boundary(self):
        d1_data = "a" * 200
        d2_data = "b" * 200
        d1 = ReactiveDelta(1, 0, DeltaType.UPDATE, d1_data)
        d2 = ReactiveDelta(2, 0, DeltaType.UPDATE, d2_data)
        s1 = d1.serialize()
        max_bytes = 5 + len(s1) + 10
        md = MultiDelta([d1, d2])
        chunks = md.split(max_bytes=max_bytes)
        assert len(chunks) == 2
        md1 = MultiDelta.deserialize(chunks[0])
        md2 = MultiDelta.deserialize(chunks[1])
        assert len(md1.deltas) == 1
        assert md1.deltas[0].rid == 1
        assert len(md2.deltas) == 1
        assert md2.deltas[0].rid == 2

    def test_split_preserves_order_and_count(self):
        deltas = [ReactiveDelta(i, 0, DeltaType.UPDATE, i) for i in range(20)]
        md = MultiDelta(deltas)
        s0 = deltas[0].serialize()
        max_bytes = 5 + len(s0) * 3 + 1
        chunks = md.split(max_bytes=max_bytes)
        total = 0
        for chunk in chunks:
            md_chunk = MultiDelta.deserialize(chunk)
            for d in md_chunk.deltas:
                assert d.data == total
                total += 1
        assert total == 20

    def test_all_chunks_valid_multi_delta(self):
        deltas = [ReactiveDelta(i, 0, DeltaType.UPDATE, i) for i in range(50)]
        md = MultiDelta(deltas)
        max_bytes = 100
        chunks = md.split(max_bytes=max_bytes)
        for chunk in chunks:
            md_c = MultiDelta.deserialize(chunk)
            assert len(md_c.deltas) > 0

