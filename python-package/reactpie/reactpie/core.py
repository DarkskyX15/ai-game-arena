# =============================================================================
# reactpie.core — single-file reactive state framework
# =============================================================================

import logging
import struct
import threading
from enum import Enum
from heapq import heappush
from abc import abstractmethod, ABC
from typing import Any, Self, cast, Callable, Optional, ClassVar, final, override



logging.basicConfig(level=logging.INFO)


# =============================================================================
# Internal primitives — _ReactID, DeltaType, _ReactiveAnchor
# =============================================================================

_max_depth = 64

def set_max_depth(depth: int):
    global _max_depth
    _max_depth = depth


class ReactID:
    def __init__(self, rid: int):
        self.rid = rid
    def __repr__(self):
        return f'@{self.rid}'


class DeltaType(Enum):
    UPDATE = 0
    CREATE = 1
    DELETE = 2
    CLEAR = 3
    REMOVE = 4
    INSERT = 5
    POP = 6
    SORT = 7
    REVERSE = 8
    APPEND = 9
    EXTEND = 10
    SET = 11


class _ReactiveAnchor:
    def __init__(self, cls, default, factory, is_container, is_reactive, is_self):
        self.cls = cls
        self.default = default
        self.factory = factory
        self.is_container = is_container
        self.is_reactive = is_reactive
        self.is_self = is_self

        if is_container and cls not in (list, dict, set):
            self.is_container = False


# =============================================================================
# Context & routing — ReactContext, ReactRouter, default instances
# =============================================================================

class ReactContext:
    _MAX_ID: int = (1 << 32) - 1

    def __init__(self):
        self._lock = threading.Lock()
        self._react_id = 0
        self._live_reacts: dict[int, "ReactBase"] = {}
        self._routers: dict[str, "ReactRouter"] = {}

    def next_react_id(self) -> int:
        with self._lock:
            if self._react_id >= self._MAX_ID:
                self._react_id = 0
            self._react_id += 1
            return self._react_id

    def get_live_react(self, rid: int) -> "ReactBase | None":
        react = self._live_reacts.get(rid, None)
        if react is None:
            logging.warning(f'Null reference to react instance at {rid}')
        return react

    def has_live_react(self, rid: int) -> bool:
        with self._lock:
            return rid in self._live_reacts

    def register(self, instance: "ReactBase"):
        with self._lock:
            self._live_reacts[instance._rid] = instance

    def unregister(self, instance: "ReactBase"):
        with self._lock:
            self._live_reacts.pop(instance._rid, None)

    def create_router(self, name: str) -> "ReactRouter":
        router = ReactRouter(name, self)
        with self._lock:
            self._routers[name] = router
        return router


default_context = ReactContext()


class ReactRouter:
    def __init__(self, name: str, context: ReactContext):
        self.name = name
        self.context = context

    def __call__[T](self, cls: type[T]) -> type[T]:
        setattr(cls, '__reactive_router__', self)
        setattr(cls, '__reactive_context__', self.context)
        return cls

    def push_delta(self, delta: "ReactiveDelta"):
        print(delta)


default_router = default_context.create_router('default')


# =============================================================================
# Binary serialization — TAG constants, zigzag/LEB128, encode/decode
# =============================================================================

TAG_NULL = 0x00
TAG_FALSE = 0x01
TAG_TRUE = 0x02
TAG_INT = 0x03
TAG_FLOAT64 = 0x04
TAG_STR = 0x05
TAG_BYTES = 0x06
TAG_REACT_ID = 0x07
TAG_TUPLE = 0x08
TAG_LIST = 0x09
TAG_DICT = 0x0A
TAG_SET = 0x0B


def _zigzag_encode(value: int) -> int:
    if value >= 0:
        return value << 1
    return ((-value) << 1) - 1


def _zigzag_decode(value: int) -> int:
    if value & 1:
        return -(value >> 1) - 1
    return value >> 1


def _encode_leb128_u(value: int) -> bytes:
    result = bytearray()
    while value > 0x7F:
        result.append((value & 0x7F) | 0x80)
        value >>= 7
    result.append(value & 0x7F)
    return bytes(result)


def _decode_leb128_u(data: bytes, offset: int) -> tuple[int, int]:
    result = 0
    shift = 0
    while True:
        byte = data[offset]
        result |= (byte & 0x7F) << shift
        offset += 1
        if not (byte & 0x80):
            break
        shift += 7
    return result, offset


# =============================================================================
# React base class — ReactBase
# =============================================================================

ReactWatchCallback = Callable[["ReactBase", "ReactiveDelta"], bool | None]

class _ReactiveWatchItem:
    def __init__(
        self,
        callback: ReactWatchCallback,
        priority: int,
        depth: int,
    ):
        self.callback: ReactWatchCallback = callback
        self.priority: int = priority
        self.depth: int = depth
    
    def __lt__(self, other: "_ReactiveWatchItem") -> bool:
        return self.priority < other.priority
    def __gt__(self, other: "_ReactiveWatchItem") -> bool:
        return self.priority > other.priority
    def __le__(self, other: "_ReactiveWatchItem") -> bool:
        return self.priority <= other.priority
    def __ge__(self, other: "_ReactiveWatchItem") -> bool:
        return self.priority >= other.priority

    
ReactWatchCallbacks = list[_ReactiveWatchItem]


class ReactBase(ABC):
    _rid: int
    _live: int = 0
    _parent: Optional["ReactBase"] = None
    _router: "ReactRouter" = default_router
    _context: "ReactContext" = default_context

    _watch_callbacks: ReactWatchCallbacks
    _typed_watch_callbacks: dict[DeltaType, ReactWatchCallbacks]

    def __new__(cls, *args, **kwargs) -> Self:
        instance = super().__new__(cls)
        instance._watch_callbacks = []
        instance._typed_watch_callbacks = {}
        return instance

    @abstractmethod
    def reactive_dump(self) -> Any:
        ...
    
    @classmethod
    @abstractmethod
    def reactive_load(cls, router: ReactRouter, data: Any) -> Self:
        ...
    
    @abstractmethod
    def reactive_reacts(self) -> list["ReactBase"]:
        ...


    def reactive_connect(self, react: "ReactBase") -> "ReactBase":
        react._parent = self
        react.reactive_live()
        return react

    def reactive_disconnect(self, react: "ReactBase") -> "ReactBase":
        react._parent = None
        react.reactive_die()
        return react
    
    def reactive_live(self):
        if self._live == 0:
            self._context.register(self)
            self._router.push_delta(ReactiveDelta(
                self._rid, 0, DeltaType.CREATE, self.reactive_dump()))
        self._live += 1
    
    def reactive_die(self):
        if self._live == 0:
            return
        self._live -= 1
        if self._live == 0:
            self._context.unregister(self)
            self._router.push_delta(ReactiveDelta(
                self._rid, 0, DeltaType.DELETE, None))
            for react in self.reactive_reacts():
                react.reactive_die()


    def reactive_propagate(self, delta: "ReactiveDelta", depth: int = 0):
        if depth > _max_depth:
            logging.warning(
                f"ReactDelta propagation exceeds max depth {_max_depth}: \n\t{delta}")
            return
        self.reactive_call(delta, depth)
        if depth == 0:
            self._router.push_delta(delta)
        if self._parent:
            self._parent.reactive_propagate(delta, depth + 1)

    def reactive_call(self, delta: "ReactiveDelta", depth):
        # call non-typed watch callbacks
        for item in self._watch_callbacks:
            d, callback = item.depth, item.callback
            if depth <= d:
                if callback(self, delta) is True:
                    break
        # call matched typed watch callbacks
        if (q := self._typed_watch_callbacks.get(delta.dtp)) is not None:
            for item in q:
                d, callback = item.depth, item.callback
                if depth <= d:
                    if callback(self, delta) is True:
                        break


    def reactive_watch(
        self,
        callback: ReactWatchCallback,
        priority: int,
        catch: Optional[DeltaType],
        depth: int
    ):
        item = _ReactiveWatchItem(callback, priority, depth)
        if catch is None:
            if item not in self._watch_callbacks:
                heappush(self._watch_callbacks, item)
        else:
            if (q := self._typed_watch_callbacks.get(catch)) is None:
                q = []
                self._typed_watch_callbacks[catch] = q
            if item not in q:
                heappush(q, item)

    def reactive_cancel(self, callback: ReactWatchCallback):
        for i, item in enumerate(self._watch_callbacks):
            if item.callback == callback:
                self._watch_callbacks.pop(i)
                break
        for q in self._typed_watch_callbacks.values():
            for i, item in enumerate(q):
                if item.callback == callback:
                    q.pop(i)
                    break


# =============================================================================
# React watch — reactive_watch
# =============================================================================

class _WatchDecorator:
    def __init__(
        self,
        instance: "ReactBase",
        priority: int,
        catch: Optional[DeltaType],
        depth: int
    ) -> None:
        self.instance = instance
        self.priority = priority
        self.catch = catch
        self.depth = depth
    def __call__(self, method: ReactWatchCallback) -> ReactWatchCallback:
        self.instance.reactive_watch(method, self.priority, self.catch, self.depth)
        return method


def watch(
    instance: "ReactBase", 
    callback: Optional[ReactWatchCallback] = None,
    *,
    depth: int = 64,
    priority: int = 0,
    catch: Optional[DeltaType] = None
) -> _WatchDecorator:
    if callback:
        instance.reactive_watch(callback, priority, catch, depth)
    return _WatchDecorator(instance, priority, catch, depth)


# =============================================================================
# Container type wrapping — method_wrapper, ObservePatching
# =============================================================================

AnyArgs = tuple[tuple, dict]


def method_wrapper(method, mid):

    def wrapped(*args, **kwargs):
        instance, trailing = args[0], args[1:]
        result = None
        if modified := getattr(instance, 'reactive_modified', None):
            args, kwargs = modified(mid, trailing, kwargs)
            result = method(instance, *args, **kwargs)
        return result

    return wrapped


class RContainer(ReactBase):

    def __init_subclass__(cls: type, **kwargs) -> None:
        on = kwargs.get('on', ())
        source = cls.__mro__[1]
        for mid, target in enumerate(on):
            if hasattr(source, target):
                method = getattr(source, target)
                setattr(cls, target, method_wrapper(method, mid))

    @staticmethod
    @abstractmethod
    def reactive_from(router: ReactRouter, unwrapped: Any) -> "RContainer":
        ...
    @abstractmethod
    def reactive_modified(self, mid: int, args: tuple, kwargs: dict) -> AnyArgs:
        ...
    
    def reactive_post_init(self, router: ReactRouter) -> None:
        self._router = router
        self._context = router.context
        self._rid = router.context.next_react_id()
        self._watch_callbacks = []
        self._typed_watch_callbacks = {}

    def reactive_transform(self, item: Any) -> Any:
        if isinstance(item, list):
            item = RList.reactive_from(self._router, item)
        elif isinstance(item, dict):
            item = RDict.reactive_from(self._router, item)
        elif isinstance(item, set):
            item = RSet.reactive_from(self._router, item)
        elif isinstance(item, ReactBase):
            pass # keep item as is
        else:
            # int, str, bool, None, etc.
            return item
        self.reactive_connect(item)
        return item

# =============================================================================
# Reactive container types — RList, RDict, RSet
# =============================================================================

def _id_or_normal(item: Any) -> Any:
    if isinstance(item, ReactBase):
        return ReactID(item._rid)
    else:
        return item


class RList(list, RContainer, on=(
    'append', 'extend', 'insert', 'remove', 'pop',
    'clear', 'sort', 'reverse', '__setitem__'
)):
    @override
    def reactive_modified(self, mid: int, args: tuple, kwargs: dict) -> AnyArgs:
        match mid:
            case 0:
                # append
                transformed = self.reactive_transform(args[0])
                self.reactive_propagate(ReactiveDelta(
                    self._rid, 0, DeltaType.APPEND, _id_or_normal(transformed)
                ))
                return (transformed, ), kwargs
            case 1:
                # extend
                transformed = [self.reactive_transform(item) for item in args[0]]
                dumped = [_id_or_normal(item) for item in transformed]
                self.reactive_propagate(ReactiveDelta(
                    self._rid, 0, DeltaType.EXTEND, dumped
                ))
                return (transformed, ), kwargs
            case 2:
                # insert
                transformed = self.reactive_transform(args[1])
                self.reactive_propagate(ReactiveDelta(
                    self._rid, 0, DeltaType.INSERT, (args[0], _id_or_normal(transformed))
                ))
                return (args[0], transformed, ), kwargs
            case 3:
                # remove
                self.reactive_propagate(ReactiveDelta(
                    self._rid, 0, DeltaType.REMOVE, _id_or_normal(args[0])
                ))
                return (args[0], ), kwargs
            case 4:
                # pop
                index = args[0] if len(args) > 0 else -1
                self.reactive_propagate(ReactiveDelta(
                    self._rid, 0, DeltaType.POP, index
                ))
                return (index, ), kwargs
            case 5:
                # clear
                self.reactive_propagate(ReactiveDelta(
                    self._rid, 0, DeltaType.CLEAR, None
                ))
                return args, kwargs
            case 6:
                # sort
                if kwargs.pop('key', None) is not None:
                    logging.warning("sort with key is not supported")
                reverse = kwargs.get('reverse', False)
                self.reactive_propagate(ReactiveDelta(
                    self._rid, 0, DeltaType.SORT, reverse
                ))
                return args, kwargs
            case 7:
                # reverse
                self.reactive_propagate(ReactiveDelta(
                    self._rid, 0, DeltaType.REVERSE, None
                ))
                return args, kwargs
            case 8:
                # __setitem__
                transformed = self.reactive_transform(args[1])
                self.reactive_propagate(ReactiveDelta(
                    self._rid, 0, DeltaType.SET, (args[0], _id_or_normal(transformed))
                ))
                return (args[0], transformed, ), kwargs
        return args, kwargs
    
    @override
    @staticmethod
    def reactive_from(router: ReactRouter, unwrapped: Any) -> "RList":
        container = RList()
        container.reactive_post_init(router)
        for item in cast(list, unwrapped):
            list.append(container, container.reactive_transform(item))
        return container
    
    @override
    @classmethod
    def reactive_load(cls, router: ReactRouter, data: Any) -> Self:
        container = cls()
        container.reactive_post_init(router)
        for item in cast(list, data):
            if isinstance(item, ReactID):
                item = router.context.get_live_react(item.rid)
            list.append(container, item)
        return container
    
    @override
    def reactive_dump(self) -> list:
        data = []
        for item in self:
            if isinstance(item, ReactBase):
                item = ReactID(item._rid)
            list.append(data, item)
        return data
    
    @override
    def reactive_reacts(self) -> list[ReactBase]:
        return [item for item in self if isinstance(item, ReactBase)]
    
    def __repr__(self) -> str:
        return f"RList({super().__repr__()})"


class RDict(dict, RContainer, on=(
    '__setitem__', 'popitem', 'pop', 'clear',
)):
    @override
    def reactive_modified(self, mid: int, args: tuple, kwargs: dict) -> AnyArgs:
        match mid:
            case 0:
                # __setitem__
                transformed = self.reactive_transform(args[1])
                self.reactive_propagate(ReactiveDelta(
                    self._rid, 0, DeltaType.SET, (args[0], _id_or_normal(transformed))
                ))
                return (args[0], transformed, ), kwargs
            case 1:
                # popitem
                self.reactive_propagate(ReactiveDelta(
                    self._rid, 0, DeltaType.POP, None
                ))
                return args, kwargs
            case 2:
                # pop
                self.reactive_propagate(ReactiveDelta(
                    self._rid, 0, DeltaType.REMOVE, args
                ))
                return args, kwargs
            case 3:
                # clear
                self.reactive_propagate(ReactiveDelta(
                    self._rid, 0, DeltaType.CLEAR, None
                ))
                return args, kwargs
        return args, kwargs
    
    @override
    @staticmethod
    def reactive_from(router: ReactRouter, unwrapped: Any) -> "RDict":
        container = RDict()
        container.reactive_post_init(router)
        for key, value in cast(dict, unwrapped).items():
            dict.__setitem__(container, key, container.reactive_transform(value))
        return container
    
    @override
    @classmethod
    def reactive_load(cls, router: ReactRouter, data: Any) -> Self:
        container = cls()
        container.reactive_post_init(router)
        for key, value in cast(dict, data).items():
            if isinstance(value, ReactID):
                value = router.context.get_live_react(value.rid)
            dict.__setitem__(container, key, value)
        return container

    @override
    def reactive_dump(self) -> dict:
        data = {}
        for key, value in self.items():
            if isinstance(value, ReactBase):
                value = ReactID(value._rid)
            data[key] = value
        return data
    
    @override
    def reactive_reacts(self) -> list[ReactBase]:
        return [value for value in self.values() if isinstance(value, ReactBase)]
    
    def __repr__(self) -> str:
        return f"RDict({super().__repr__()})"


class RSet(set, RContainer, on=(
    'add', 'remove', 'clear',
)):
    @override
    def reactive_modified(self, mid: int, args: tuple, kwargs: dict) -> AnyArgs:
        match mid:
            case 0:
                # add
                transformed = self.reactive_transform(args[0])
                self.reactive_propagate(ReactiveDelta(
                    self._rid, 0, DeltaType.APPEND, _id_or_normal(transformed)
                ))
                return (transformed, ), kwargs
            case 1:
                # remove
                self.reactive_propagate(ReactiveDelta(
                    self._rid, 0, DeltaType.REMOVE, _id_or_normal(args[0])
                ))
                return args, kwargs
            case 2:
                # clear
                self.reactive_propagate(ReactiveDelta(
                    self._rid, 0, DeltaType.CLEAR, None
                ))
                return args, kwargs
        return args, kwargs

    @override
    @staticmethod
    def reactive_from(router: ReactRouter, unwrapped: Any) -> "RSet":
        container = RSet()
        container.reactive_post_init(router)
        for item in cast(set, unwrapped):
            set.add(container, container.reactive_transform(item))
        return container
    
    @override
    @classmethod
    def reactive_load(cls, router: ReactRouter, data: Any) -> Self:
        container = cls()
        container.reactive_post_init(router)
        for item in cast(set, data):
            if isinstance(item, ReactID):
                item = router.context.get_live_react(item.rid)
            set.add(container, item)
        return container
    
    @override
    def reactive_dump(self) -> set:
        data = set()
        for item in self:
            if isinstance(item, ReactBase):
                item = ReactID(item._rid)
            data.add(item)
        return data
    
    @override
    def reactive_reacts(self) -> list[ReactBase]:
        return [item for item in self if isinstance(item, ReactBase)]
    


# =============================================================================
# ReactiveDelta — serializable change notification
# =============================================================================

class ReactiveDelta:
    def __init__(self, rid: int, tid: int, dtp: DeltaType, data: Any) -> None:
        self.rid = rid
        self.tid = tid
        self.dtp = dtp
        self.data = data

    def __repr__(self) -> str:
        return f"<{self.dtp} with {self.data} at {self.rid}:{self.tid}>"

    def serialize(self) -> bytes:
        header = (
            self.rid.to_bytes(4, 'little') +
            self.tid.to_bytes(4, 'little') +
            bytes([self.dtp.value])
        )
        return header + _encode_value(self.data)

    @staticmethod
    def deserialize(serialized: bytes) -> "ReactiveDelta":
        rid = int.from_bytes(serialized[0:4], 'little')
        tid = int.from_bytes(serialized[4:8], 'little')
        dtp = DeltaType(serialized[8])
        data, _ = _decode_value(serialized, 9)
        return ReactiveDelta(rid, tid, dtp, data)


# =============================================================================
# Value encoder / decoder — binary representation of reactive data
# =============================================================================

def _encode_value(value: Any) -> bytes:
    if value is None:
        return bytes([TAG_NULL])
    if isinstance(value, bool):
        return bytes([TAG_TRUE if value else TAG_FALSE])
    if isinstance(value, int):
        zigzag = _zigzag_encode(value)
        return bytes([TAG_INT]) + _encode_leb128_u(zigzag)
    if isinstance(value, float):
        return bytes([TAG_FLOAT64]) + struct.pack('<d', value)
    if isinstance(value, str):
        encoded = value.encode('utf-8')
        return bytes([TAG_STR]) + len(encoded).to_bytes(4, 'little') + encoded
    if isinstance(value, bytes):
        return bytes([TAG_BYTES]) + len(value).to_bytes(4, 'little') + value
    if isinstance(value, ReactID):
        return bytes([TAG_REACT_ID]) + value.rid.to_bytes(4, 'little')
    if isinstance(value, tuple):
        result = bytes([TAG_TUPLE]) + len(value).to_bytes(2, 'little')
        for item in value:
            result += _encode_value(item)
        return result
    if isinstance(value, list):
        result = bytes([TAG_LIST]) + len(value).to_bytes(4, 'little')
        for item in value:
            result += _encode_value(item)
        return result
    if isinstance(value, dict):
        result = bytes([TAG_DICT]) + len(value).to_bytes(4, 'little')
        for key, val in value.items():
            result += _encode_value(key) + _encode_value(val)
        return result
    if isinstance(value, set):
        result = bytes([TAG_SET]) + len(value).to_bytes(4, 'little')
        for item in value:
            result += _encode_value(item)
        return result
    raise TypeError(f"Cannot serialize type: {type(value)}")


def _decode_value(data: bytes, offset: int) -> tuple[Any, int]:
    tag = data[offset]
    offset += 1

    if tag == TAG_NULL:
        return None, offset
    if tag == TAG_FALSE:
        return False, offset
    if tag == TAG_TRUE:
        return True, offset
    if tag == TAG_INT:
        zigzag, offset = _decode_leb128_u(data, offset)
        return _zigzag_decode(zigzag), offset
    if tag == TAG_FLOAT64:
        value = struct.unpack('<d', data[offset:offset + 8])[0]
        return value, offset + 8
    if tag == TAG_STR:
        length = int.from_bytes(data[offset:offset + 4], 'little')
        offset += 4
        value = data[offset:offset + length].decode('utf-8')
        return value, offset + length
    if tag == TAG_BYTES:
        length = int.from_bytes(data[offset:offset + 4], 'little')
        offset += 4
        value = data[offset:offset + length]
        return value, offset + length
    if tag == TAG_REACT_ID:
        rid = int.from_bytes(data[offset:offset + 4], 'little')
        return ReactID(rid), offset + 4
    if tag == TAG_TUPLE:
        length = int.from_bytes(data[offset:offset + 2], 'little')
        offset += 2
        items = []
        for _ in range(length):
            item, offset = _decode_value(data, offset)
            items.append(item)
        return tuple(items), offset
    if tag == TAG_LIST:
        length = int.from_bytes(data[offset:offset + 4], 'little')
        offset += 4
        lst = []
        for _ in range(length):
            item, offset = _decode_value(data, offset)
            lst.append(item)
        return lst, offset
    if tag == TAG_DICT:
        length = int.from_bytes(data[offset:offset + 4], 'little')
        offset += 4
        dct = {}
        for _ in range(length):
            key, offset = _decode_value(data, offset)
            val, offset = _decode_value(data, offset)
            dct[key] = val
        return dct, offset
    if tag == TAG_SET:
        length = int.from_bytes(data[offset:offset + 4], 'little')
        offset += 4
        st = set()
        for _ in range(length):
            item, offset = _decode_value(data, offset)
            st.add(item)
        return st, offset
    raise ValueError(f"Unknown tag: {tag}")


# =============================================================================
# RClass — the reactive base class
# =============================================================================

class RClass(ReactBase):

    __reactive__: ClassVar[dict[str, _ReactiveAnchor]]
    __reactive_types__: ClassVar[dict[str, int]]
    __reactive_rtypes__: ClassVar[tuple[str, ...]]

    __reactive_router__: ClassVar[ReactRouter] = default_router
    __reactive_context__: ClassVar[ReactContext] = default_context

    def __init_subclass__(cls, **kwargs):
        react_types = {}
        react_rtypes = []
        react_instances = {}
        capturing = False
        for base_cls in reversed(cls.__mro__):
            if capturing and base_cls is not cls:
                react_instances.update(getattr(base_cls, '__reactive__', {}))
                react_types.update(getattr(base_cls, '__reactive_types__', {}))
            if base_cls is RClass:
                capturing = True

        for name, value in cls.__dict__.items():
            if isinstance(value, _ReactiveAnchor):
                react_instances[name] = value
                react_rtypes.append(name)
                react_types[name] = len(react_types)

        cls.__reactive__ = react_instances
        cls.__reactive_types__ = react_types
        cls.__reactive_rtypes__ = tuple(react_rtypes)

    def __setattr__(self, name: str, value: Any) -> None:
        anchor = self.__reactive__.get(name, None)
        old = getattr(self, name, None)
        if anchor:

            if anchor.is_container:
                if not isinstance(value, ReactBase):
                    if anchor.cls is list:
                        value = RList.reactive_from(self._router, value)
                    elif anchor.cls is dict:
                        value = RDict.reactive_from(self._router, value)
                    elif anchor.cls is set:
                        value = RSet.reactive_from(self._router, value)

            if anchor.is_reactive:
                data = None
                if value is not None:
                    data = ReactID(value._rid)
                    self.reactive_connect(value)
                self.reactive_propagate(ReactiveDelta(
                    self._rid, self.__reactive_types__[name],
                    DeltaType.UPDATE, data))
                if old is not None:
                    self.reactive_disconnect(old)
            else:
                self.reactive_propagate(ReactiveDelta(
                    self._rid, self.__reactive_types__[name],
                    DeltaType.UPDATE, value))

        object.__setattr__(self, name, value)

    # mark __init__ as final to prevent overriding in subclasses
    @final
    def __init__(self, *args, **kwargs):
        self._router = self.__reactive_router__
        self._context = self.__reactive_context__
        self._rid = self._context.next_react_id()

        is_empty = kwargs.pop("__empty", False)
        if is_empty:
            return
        
        for name, value in self.__reactive__.items():
            if value.is_self:
                value.cls = self.__class__

            if value.default is not None:
                attr = value.default
            elif value.factory is not None:
                attr = value.factory()
            else:
                # skip if no default or factory
                attr = None
                object.__setattr__(self, name, attr)
                continue

            if value.is_container:
                if value.cls is list:
                    attr = RList.reactive_from(self._router, attr)
                elif value.cls is dict:
                    attr = RDict.reactive_from(self._router, attr)
                elif value.cls is set:
                    attr = RSet.reactive_from(self._router, attr)

            if value.is_reactive:
                self.reactive_connect(attr)

            object.__setattr__(self, name, attr)

        self.__rinit__(*args, **kwargs)

    def __post_load__(self):
        pass

    def __rinit__(self, *args, **kwargs):
        pass


    @override
    def reactive_dump(self) -> tuple[Any, ...]:
        dump = []
        for key in self.__reactive_rtypes__:
            value = getattr(self, key)
            if isinstance(value, ReactBase):
                value = ReactID(value._rid)
            dump.append(value)
        return tuple(dump)
    
    @override
    @classmethod
    def reactive_load(cls, router: ReactRouter, data: Any) -> Self:
        instance = cls(__empty=True)
        for key, value in zip(cls.__reactive_rtypes__, data):
            if isinstance(value, ReactID):
                value = router.context.get_live_react(value.rid)
            object.__setattr__(instance, key, value)
        instance.__post_load__()
        return instance
    
    @override
    def reactive_reacts(self) -> list["ReactBase"]:
        reacts = []
        for name, anchor in self.__reactive__.items():
            if anchor.is_reactive:
                react = getattr(self, name)
                if react is not None:
                    reacts.append(react)
        return reacts


# =============================================================================
# Reactive markers — reactive(), reactive_self()
# =============================================================================

def reactive[T](
    cls: type[T],
    *,
    default: Optional[T] = None,
    factory: Optional[Callable[[], T]] = None,
    is_container: bool | None = None,
) -> T:
    if is_container is None:
        is_container = cls in (list, dict, set)
    return _ReactiveAnchor(
        cls, default, factory, is_container,
        is_container or issubclass(cls, RClass), False
    )  # type: ignore


def reactive_self(
    *,
    default: Optional[RClass] = None,
    factory: Optional[Callable[[], RClass]] = None
) -> Any:
    return _ReactiveAnchor(
        None, default, factory, False, True, True
    )  # type: ignore
