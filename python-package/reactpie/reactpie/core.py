# =============================================================================
# reactpie.core — single-file reactive state framework
# =============================================================================

import struct
import logging
import threading
from enum import Enum
from heapq import heappush
from collections import deque
from abc import abstractmethod, ABC
from typing import (
    Any, Self, cast, Callable, Optional, ClassVar, final, override,
    TypeVar, Generic
)


T = TypeVar("T")
RT = TypeVar("RT", bound="ReactBase")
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
    _types: dict[type, int]
    _rtypes: dict[int, type]

    is_client: bool = False


    def __init__(self, is_client: bool = False):
        self._lock = threading.Lock()
        self.is_client = is_client
        self._react_id = 0
        self._live_reacts: dict[int, "ReactBase"] = {}
        self._routers: dict[str, "ReactRouter"] = {}
        self._types = { RList: 0, RDict: 1, RSet: 2, }
        self._rtypes = { 0: RList, 1: RDict, 2: RSet, }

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
            self._live_reacts[instance.__rp_rid__] = instance

    def unregister(self, rid: int) -> "ReactBase | None":
        with self._lock:
            return self._live_reacts.pop(rid, None)

    def create_router(self, name: str) -> "ReactRouter":
        router = ReactRouter(name, self)
        with self._lock:
            self._routers[name] = router
        return router

    def include_type(self, *multiple_cls: type["ReactBase"]) -> None:
        visited: set[type["ReactBase"]] = set()
        pending: deque[type["ReactBase"]] = deque()

        visited.update(multiple_cls)
        pending.extend(multiple_cls)
        while len(pending) > 0:
            cls = pending.popleft()
            for include in cls.__reactive_include__:
                if include not in visited:
                    visited.add(include)
                    pending.append(include)
        
        ordered = sorted(visited, key=lambda x: f"{x.__module__}.{x.__qualname__}")
        for cls in ordered:
            key = len(self._types)
            self._rtypes[key] = cls
            self._types[cls] = key

    def get_type_id(self, cls: type["ReactBase"]) -> int:
        return self._types.get(cls, -1)
    
    def get_type(self, tid: int) -> Optional[type["ReactBase"]]:
        return self._rtypes.get(tid, None)


class ReactRouter:
    name: str
    context: ReactContext

    _interval: float = 0.0
    _is_instant: bool = True
    _router_callback: Optional[Callable[["ReactiveDelta"], None]] = None

    def __init__(self, name: str, context: ReactContext):
        self.name = name
        self.context = context

    def __call__(self, cls: type[T]) -> type[T]:
        setattr(cls, '__reactive_router__', self)
        setattr(cls, '__reactive_context__', self.context)
        return cls


    def set_mode(self, interval: float = 0) -> Self:
        self._interval = interval
        self._is_instant = interval < 0
        return self

    def push_delta(self, delta: "ReactiveDelta"):
        if self._router_callback:
            try:
                self._router_callback(delta)
            except Exception as e:
                logging.error(f'Error in router callback for {self.name}: {e}')

    def set_callback(self, callback: Callable[["ReactiveDelta"], None]) -> None:
        self._router_callback = callback
    
    @property
    def is_client(self) -> bool:
        return self.context.is_client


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

WatchCallback = Callable[[RT, "ReactiveDelta"], bool | None]


class _ReactiveWatchItem:
    def __init__(
        self,
        callback: WatchCallback,
        priority: int,
        depth: int,
        field: int
    ):
        self.callback = callback
        self.priority = priority
        self.depth = depth
        self.field = field
    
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
    __rp_rid__: int
    __rp_live__: int = 0
    __rp_parent__: Optional["ReactBase"] = None
    __rp_router__: "ReactRouter"
    __rp_context__: "ReactContext"

    __rp_cmap__: dict[int, int]
    __rp_wcbs__: ReactWatchCallbacks
    __rp_twcbs__: dict[DeltaType, ReactWatchCallbacks]

    __reactive_include__: ClassVar[set[type["ReactBase"]]] = set()

    def __new__(cls, *args, **kwargs) -> Self:
        instance = super().__new__(cls)
        instance.__rp_cmap__ = {}
        instance.__rp_wcbs__ = []
        instance.__rp_twcbs__ = {}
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

    @abstractmethod
    def reactive_patch(self, delta: "ReactiveDelta"):
        ...

    @abstractmethod
    def reactive_field_id(self, field: str) -> int:
        ...


    def reactive_connect(self, react: "ReactBase") -> "ReactBase":
        react.__rp_parent__ = self
        react.reactive_live()
        return react

    def reactive_disconnect(self, react: "ReactBase") -> "ReactBase":
        react.__rp_parent__ = None
        react.reactive_die()
        return react
    
    def reactive_live(self):
        if self.__rp_live__ == 0:
            self.__rp_context__.register(self)
            if not self.__rp_router__.is_client:
                self.__rp_router__.push_delta(ReactiveDelta(
                    self.__rp_rid__, self.__rp_context__.get_type_id(self.__class__),
                    DeltaType.CREATE, self.reactive_dump()))
        self.__rp_live__ += 1
    
    def reactive_die(self):
        if self.__rp_live__ == 0:
            return
        self.__rp_live__ -= 1
        if self.__rp_live__ == 0:
            self.__rp_context__.unregister(self.__rp_rid__)
            if not self.__rp_router__.is_client:
                self.__rp_router__.push_delta(ReactiveDelta(
                    self.__rp_rid__, self.__rp_context__.get_type_id(self.__class__),
                    DeltaType.DELETE, None))
            for react in self.reactive_reacts():
                react.reactive_die()


    def reactive_propagate(
        self,
        delta: "ReactiveDelta",
        depth: int = 0,
        previous: Optional["ReactBase"] = None
    ) -> None:
        if depth > _max_depth:
            logging.warning(
                f"ReactDelta propagation exceeds max depth {_max_depth}: \n\t{delta}")
            return
        self.reactive_call(delta, depth, previous)
        if depth == 0 and not self.__rp_context__.is_client:
            self.__rp_router__.push_delta(delta)
        if self.__rp_parent__:
            self.__rp_parent__.reactive_propagate(delta, depth + 1, self)

    def reactive_call(
        self,
        delta: "ReactiveDelta",
        depth: int,
        previous: Optional["ReactBase"] = None
    ) -> None:
        # get field_id from delta.tid if message is raised from self
        # otherwise, get field_id from field which stores previous react.
        field_id = (
            delta.tid if previous is None
            else self.__rp_cmap__.get(previous.__rp_rid__, -1)
        )
        
        # callback is called in order of priority when satisfies the following conditions:
        # 1. callback's depth is less than or equal to delta's depth.
        # 2. callback's field is less than 0 (catch all fields) or equal to delta's field id.
        # if callback returns True, then it will stop calling other callbacks.

        # call non-typed watch callbacks
        for item in self.__rp_wcbs__:
            if (item.field < 0 or item.field == field_id) and depth <= item.depth:
                if item.callback(self, delta) is True:
                    break
        # call matched typed watch callbacks
        if (q := self.__rp_twcbs__.get(delta.dtp)) is not None:
            for item in q:
                if (item.field < 0 or item.field == field_id) and depth <= item.depth:
                    if item.callback(self, delta) is True:
                        break


    def reactive_watch(
        self,
        callback: WatchCallback,
        priority: int,
        catch: Optional[DeltaType],
        depth: int,
        field: Optional[str]
    ):
        field_id = -1 if field is None else self.reactive_field_id(field)
        item = _ReactiveWatchItem(callback, priority, depth, field_id)
        if catch is None:
            if item not in self.__rp_wcbs__:
                heappush(self.__rp_wcbs__, item)
        else:
            if (q := self.__rp_twcbs__.get(catch)) is None:
                q = []
                self.__rp_twcbs__[catch] = q
            if item not in q:
                heappush(q, item)

    def reactive_cancel(self, callback: WatchCallback):
        for i, item in enumerate(self.__rp_wcbs__):
            if item.callback == callback:
                self.__rp_wcbs__.pop(i)
                break
        for q in self.__rp_twcbs__.values():
            for i, item in enumerate(q):
                if item.callback == callback:
                    q.pop(i)
                    break

    def reactive_unpackage(self, pack: Any) -> Any:
        if isinstance(pack, ReactID):
            return self.__rp_context__.get_live_react(pack.rid)
        return pack


# =============================================================================
# React watch — reactive_watch
# =============================================================================


class _WatchDecorator(Generic[RT]):
    def __init__(
        self,
        instance: RT,
        priority: int,
        catch: Optional[DeltaType],
        depth: int,
        field: Optional[str]
    ) -> None:
        self.instance = instance
        self.priority = priority
        self.catch = catch
        self.depth = depth
        self.field = field
    
    def __call__(self, method: WatchCallback[RT]) -> WatchCallback[RT]:
        self.instance.reactive_watch(
            method, self.priority, self.catch, self.depth, self.field)
        return method


def watch(
    instance: RT, 
    field: Optional[str] = None,
    callback: Optional[WatchCallback[RT]] = None,
    *,
    depth: int = 1,
    priority: int = 0,
    catch: Optional[DeltaType] = None
) -> _WatchDecorator[RT]:
    # default watch depth is 1 because we want to capture delta from
    # itself and from its ReactBase fields by default.
    if callback:
        instance.reactive_watch(callback, priority, catch, depth, field)
    return _WatchDecorator(instance, priority, catch, depth, field)


# =============================================================================
# Container type wrapping — method_wrapper, ObservePatching
# =============================================================================

ModifiedArgs = tuple[Optional["ReactiveDelta"], tuple, dict]


def method_wrapper(method, mid):

    def wrapped(*args, **kwargs):
        instance, trailing = args[0], args[1:]
        result = None
        if modified := getattr(instance, 'reactive_modified', None):
            delta, args, kwargs = modified(mid, trailing, kwargs)
            result = method(instance, *args, **kwargs)
            if delta is not None:
                instance.reactive_propagate(delta)
        return result

    return wrapped


class RContainer(ReactBase):

    def __init_subclass__(cls: type, /, on: tuple[str, ...] = (), **kwargs) -> None:
        super().__init_subclass__(**kwargs)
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
    def reactive_modified(self, mid: int, args: tuple, kwargs: dict) -> ModifiedArgs:
        ...
    
    def reactive_post_init(self, router: Optional[ReactRouter] = None) -> None:
        self.__rp_router__ = router or default_router
        self.__rp_context__ = self.__rp_router__.context
        if not self.__rp_context__.is_client:
            self.__rp_rid__ = self.__rp_context__.next_react_id()
        self.__rp_wcbs__ = []
        self.__rp_twcbs__ = {}

    def reactive_transform(self, item: Any) -> Any:
        if isinstance(item, ReactBase):
            pass
        elif isinstance(item, list):
            item = RList.reactive_from(self.__rp_router__, item)
        elif isinstance(item, dict):
            item = RDict.reactive_from(self.__rp_router__, item)
        elif isinstance(item, set):
            item = RSet.reactive_from(self.__rp_router__, item)
        else:
            return item
        self.reactive_connect(item)
        return item

    @override
    def reactive_field_id(self, field: str) -> int:
        return -1

# =============================================================================
# Reactive container types — RList, RDict, RSet
# =============================================================================

def _id_or_normal(item: Any) -> Any:
    if isinstance(item, ReactBase):
        return ReactID(item.__rp_rid__)
    else:
        return item


class RList(list, RContainer, on=(
    'append', 'extend', 'insert', 'remove', 'pop',
    'clear', 'sort', 'reverse', '__setitem__'
)):
    @override
    def reactive_modified(self, mid: int, args: tuple, kwargs: dict) -> ModifiedArgs:
        match mid:
            case 0:
                # append
                transformed = self.reactive_transform(args[0])
                return ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.APPEND, _id_or_normal(transformed)
                ), (transformed, ), kwargs
            case 1:
                # extend
                transformed = [self.reactive_transform(item) for item in args[0]]
                dumped = [_id_or_normal(item) for item in transformed]
                return ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.EXTEND, dumped
                ), (transformed, ), kwargs
            case 2:
                # insert
                index = self.reactive_transform(args[0])
                data = self.reactive_transform(args[1])
                return ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.INSERT,
                    (_id_or_normal(index), _id_or_normal(data))
                ), (index, data), kwargs
            case 3:
                # remove
                value = self.reactive_transform(args[0])
                return ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.REMOVE, _id_or_normal(value)
                ), (value, ), kwargs
            case 4:
                # pop
                index = self.reactive_transform(args[0]) if len(args) > 0 else -1
                return ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.POP, _id_or_normal(index)
                ), (index, ), kwargs
            case 5:
                # clear
                return ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.CLEAR, None
                ), args, kwargs
            case 6:
                # sort
                if kwargs.pop('key', None) is not None:
                    logging.warning("sort with key is not supported")
                reverse = kwargs.get('reverse', False)
                return ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.SORT, reverse
                ), args, kwargs
            case 7:
                # reverse
                return ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.REVERSE, None
                ), args, kwargs
            case 8:
                # __setitem__
                index = self.reactive_transform(args[0])
                transformed = self.reactive_transform(args[1])
                return ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.SET, (_id_or_normal(index), _id_or_normal(transformed))
                ), (index, transformed, ), kwargs
        return None, args, kwargs
    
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
                if item is not None:
                    container.reactive_connect(item)
            list.append(container, item)
        return container
    
    @override
    def reactive_dump(self) -> list:
        data = []
        for item in self:
            if isinstance(item, ReactBase):
                item = ReactID(item.__rp_rid__)
            list.append(data, item)
        return data
    
    @override
    def reactive_reacts(self) -> list[ReactBase]:
        return [item for item in self if isinstance(item, ReactBase)]
    
    @override
    def reactive_patch(self, delta: "ReactiveDelta"):
        match delta.dtp:
            case DeltaType.APPEND:
                self.append(self.reactive_unpackage(delta.data))
            case DeltaType.EXTEND:
                items = [self.reactive_unpackage(item) for item in delta.data]
                self.extend(items)
            case DeltaType.INSERT:
                index, item = delta.data
                self.insert(
                    self.reactive_unpackage(index),
                    self.reactive_unpackage(item))
            case DeltaType.REMOVE:
                self.remove(self.reactive_unpackage(delta.data))
            case DeltaType.POP:
                self.pop(delta.data)
            case DeltaType.CLEAR:
                self.clear()
            case DeltaType.SORT:
                self.sort(reverse=delta.data)
            case DeltaType.REVERSE:
                self.reverse()
            case DeltaType.SET:
                index, item = delta.data
                self.__setitem__(
                    self.reactive_unpackage(index),
                    self.reactive_unpackage(item))


    def __repr__(self) -> str:
        return f"RList({super().__repr__()})"


class RDict(dict, RContainer, on=(
    '__setitem__', 'popitem', 'pop', 'clear',
)):
    @override
    def reactive_modified(self, mid: int, args: tuple, kwargs: dict) -> ModifiedArgs:
        match mid:
            case 0:
                # __setitem__
                key = self.reactive_transform(args[0])
                value = self.reactive_transform(args[1])
                return ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.SET, (_id_or_normal(key), _id_or_normal(value))
                ), (key, value), kwargs
            case 1:
                # popitem
                return ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.POP, None
                ), args, kwargs
            case 2:
                # pop
                key = self.reactive_transform(args[0])
                args = (key,) if len(args) == 1 else (key, args[1])
                return ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.REMOVE, _id_or_normal(key)
                ), args, kwargs
            case 3:
                # clear
                return ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.CLEAR, None
                ), args, kwargs
        return None, args, kwargs
    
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
                if value is not None:
                    container.reactive_connect(value)
            dict.__setitem__(container, key, value)
        return container

    @override
    def reactive_dump(self) -> dict:
        data = {}
        for key, value in self.items():
            if isinstance(value, ReactBase):
                value = ReactID(value.__rp_rid__)
            data[key] = value
        return data
    
    @override
    def reactive_reacts(self) -> list[ReactBase]:
        return [value for value in self.values() if isinstance(value, ReactBase)]
    
    @override
    def reactive_patch(self, delta: "ReactiveDelta"):
        match delta.dtp:
            case DeltaType.SET:
                key, value = delta.data
                self.__setitem__(
                    self.reactive_unpackage(key),
                    self.reactive_unpackage(value))
            case DeltaType.POP:
                self.popitem()
            case DeltaType.REMOVE:
                self.pop(self.reactive_unpackage(delta.data))
            case DeltaType.CLEAR:
                self.clear()

    def __repr__(self) -> str:
        return f"RDict({super().__repr__()})"


class RSet(set, RContainer, on=(
    'add', 'remove', 'clear',
)):
    @override
    def reactive_modified(self, mid: int, args: tuple, kwargs: dict) -> ModifiedArgs:
        match mid:
            case 0:
                # add
                transformed = self.reactive_transform(args[0])
                return ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.APPEND, _id_or_normal(transformed)
                ), (transformed, ), kwargs
            case 1:
                # remove
                transformed = self.reactive_transform(args[0])
                return ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.REMOVE, _id_or_normal(transformed)
                ), (transformed, ), kwargs
            case 2:
                # clear
                return ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.CLEAR, None
                ), args, kwargs
        return None, args, kwargs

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
                if item is not None:
                    container.reactive_connect(item)
            set.add(container, item)
        return container
    
    @override
    def reactive_dump(self) -> set:
        data = set()
        for item in self:
            if isinstance(item, ReactBase):
                item = ReactID(item.__rp_rid__)
            data.add(item)
        return data
    
    @override
    def reactive_reacts(self) -> list[ReactBase]:
        return [item for item in self if isinstance(item, ReactBase)]
    
    @override
    def reactive_patch(self, delta: "ReactiveDelta"):
        match delta.dtp:
            case DeltaType.APPEND:
                self.add(self.reactive_unpackage(delta.data))
            case DeltaType.REMOVE:
                self.remove(self.reactive_unpackage(delta.data))
            case DeltaType.CLEAR:
                self.clear()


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
    def deserialize_from(data: bytes, offset: int) -> tuple["ReactiveDelta", int]:
        rid = int.from_bytes(data[offset:offset+4], 'little')
        tid = int.from_bytes(data[offset+4:offset+8], 'little')
        dtp = DeltaType(data[offset+8])
        value, new_offset = _decode_value(data, offset + 9)
        return ReactiveDelta(rid, tid, dtp, value), new_offset

    @staticmethod
    def deserialize(serialized: bytes) -> "ReactiveDelta":
        d, _ = ReactiveDelta.deserialize_from(serialized, 0)
        return d


# =============================================================================
# MultiDelta — multi-delta binary packet
# =============================================================================

MULTI_DELTA_MAGIC = b"RD"
MULTI_DELTA_VERSION = 0x01
MULTI_DELTA_MAX_BYTES = 65536


class MultiDelta:
    def __init__(self, deltas: list[ReactiveDelta]):
        self.deltas = deltas

    def __iter__(self):
        return iter(self.deltas)

    def serialize(self) -> bytes:
        header = (
            MULTI_DELTA_MAGIC +
            bytes([MULTI_DELTA_VERSION]) +
            len(self.deltas).to_bytes(2, 'little')
        )
        return header + b"".join(d.serialize() for d in self.deltas)

    def split(self, max_bytes: int = MULTI_DELTA_MAX_BYTES) -> list[bytes]:
        if not self.deltas:
            return []
        serialized = [d.serialize() for d in self.deltas]
        chunks: list[bytes] = []
        chunk_items: list[bytes] = []
        chunk_size = 5
        for s in serialized:
            if chunk_items and chunk_size + len(s) > max_bytes:
                chunks.append(self._build_packet(chunk_items))
                chunk_items = []
                chunk_size = 5
            chunk_items.append(s)
            chunk_size += len(s)
        if chunk_items:
            chunks.append(self._build_packet(chunk_items))
        return chunks

    @staticmethod
    def _build_packet(items: list[bytes]) -> bytes:
        header = (
            MULTI_DELTA_MAGIC +
            bytes([MULTI_DELTA_VERSION]) +
            len(items).to_bytes(2, 'little')
        )
        return header + b"".join(items)

    @staticmethod
    def deserialize(data: bytes) -> "MultiDelta":
        if data[0:2] != MULTI_DELTA_MAGIC:
            raise ValueError(f"Invalid magic: {data[0:2]!r}")
        version = data[2]
        if version != MULTI_DELTA_VERSION:
            raise ValueError(f"Unsupported version: {version}")
        count = int.from_bytes(data[3:5], 'little')
        deltas: list[ReactiveDelta] = []
        offset = 5
        for _ in range(count):
            d, offset = ReactiveDelta.deserialize_from(data, offset)
            deltas.append(d)
        return MultiDelta(deltas)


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

    __reactive_router__: ClassVar[ReactRouter]
    __reactive_context__: ClassVar[ReactContext]

    def __init_subclass__(
        cls, /, 
        also: tuple[type["ReactBase"], ...] = (),
        **kwargs
    ):
        super().__init_subclass__(**kwargs)

        react_types = {}
        react_instances = {}
        include = set()
        capturing = False
        for base_cls in reversed(cls.__mro__):
            if capturing and base_cls is not cls:
                react_instances.update(getattr(base_cls, '__reactive__', {}))
                react_types.update(getattr(base_cls, '__reactive_types__', {}))
                if issubclass(base_cls, RClass):
                    # inherit include from base class
                    include.add(base_cls)
            if base_cls is RClass:
                capturing = True

        for name, value in cls.__dict__.items():
            if isinstance(value, _ReactiveAnchor):
                react_instances[name] = value
                react_types[name] = len(react_types)

                if value.is_reactive and not value.is_container:
                    if value.is_self:
                        # self reference
                        include.add(cls)
                    else:
                        # RClass
                        include.add(value.cls)
        include.update(also)
        
        react_rtypes = []
        for name, tid in react_types.items():
            react_rtypes.append((tid, name))
        react_rtypes.sort(key=lambda x: x[0])

        cls.__reactive__ = react_instances
        cls.__reactive_types__ = react_types
        cls.__reactive_rtypes__ = tuple([name for _, name in react_rtypes])
        cls.__reactive_include__ = include

    def __setattr__(self, name: str, value: Any) -> None:
        delta = None
        anchor = self.__reactive__.get(name, None)
        old = getattr(self, name, None)
        if anchor:

            if anchor.is_container:
                if not isinstance(value, ReactBase):
                    if anchor.cls is list:
                        value = RList.reactive_from(self.__rp_router__, value)
                    elif anchor.cls is dict:
                        value = RDict.reactive_from(self.__rp_router__, value)
                    elif anchor.cls is set:
                        value = RSet.reactive_from(self.__rp_router__, value)

            if anchor.is_reactive:
                data = None
                if value is not None:
                    self.__rp_cmap__[value.__rp_rid__] = self.__reactive_types__[name]
                    data = ReactID(value.__rp_rid__)
                    self.reactive_connect(value)
                delta = ReactiveDelta(
                    self.__rp_rid__, self.__reactive_types__[name],
                    DeltaType.UPDATE, data)
                if old is not None:
                    self.__rp_cmap__.pop(old.__rp_rid__, None)
                    self.reactive_disconnect(old)
            else:
                delta = ReactiveDelta(
                    self.__rp_rid__, self.__reactive_types__[name],
                    DeltaType.UPDATE, value)

        object.__setattr__(self, name, value)
        if delta is not None:
            self.reactive_propagate(delta)

    # mark __init__ as final to prevent overriding in subclasses
    @final
    def __init__(self, *args, **kwargs):
        use_router = default_router
        use_context = default_context
        if hasattr(self, '__reactive_router__'):
            use_router = self.__reactive_router__
        if hasattr(self, '__reactive_context__'):
            use_context = self.__reactive_context__
        
        router, context = kwargs.pop("__override", (None, None))
        self.__rp_router__ = router or use_router
        self.__rp_context__ = context or use_context

        if not self.__rp_context__.is_client:
            self.__rp_rid__ = self.__rp_context__.next_react_id()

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
                    attr = RList.reactive_from(self.__rp_router__, attr)
                elif value.cls is dict:
                    attr = RDict.reactive_from(self.__rp_router__, attr)
                elif value.cls is set:
                    attr = RSet.reactive_from(self.__rp_router__, attr)

            if value.is_reactive:
                self.__rp_cmap__[attr.__rp_rid__] = self.__reactive_types__[name]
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
                value = ReactID(value.__rp_rid__)
            dump.append(value)
        return tuple(dump)
    
    @override
    @classmethod
    def reactive_load(cls, router: ReactRouter, data: Any) -> Self:
        context = router.context
        instance = cls(__empty=True, __override=(router, context))
        for key, value in zip(cls.__reactive_rtypes__, data):
            if isinstance(value, ReactID):
                value = context.get_live_react(value.rid)
                if value is not None:
                    instance.__rp_cmap__[value.__rp_rid__] = instance.__reactive_types__[key]
                    instance.reactive_connect(value)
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

    @override
    def reactive_field_id(self, field: str) -> int:
        return self.__reactive_types__.get(field, -1)

    @override
    def reactive_patch(self, delta: ReactiveDelta) -> None:
        match delta.dtp:
            case DeltaType.UPDATE:
                name = self.__reactive_rtypes__[delta.tid]
                data = self.reactive_unpackage(delta.data)
                setattr(self, name, data)

# =============================================================================
# Default instance
# =============================================================================

default_context = ReactContext()

default_router = default_context.create_router('default')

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
