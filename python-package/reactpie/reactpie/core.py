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
logger = logging.getLogger(__name__)

class _Unset:
    pass
_UNSET = _Unset()

# =============================================================================
# Internal primitives — _ReactID, DeltaType, _ReactiveAnchor
# =============================================================================

_max_depth = 64

def set_max_depth(depth: int):
    """Set the maximum propagation depth for reactive delta bubbling.

    Deltas that bubble beyond this depth will be discarded with a warning
    to prevent infinite propagation loops.

    Args:
        depth: The new maximum propagation depth.
    """
    global _max_depth
    _max_depth = depth


class ReactID:
    """A lightweight reference to a reactive instance by its unique id.

    Used in serialized payloads to represent cross-references between
    reactive objects without embedding the full object data.
    """
    def __init__(self, rid: int):
        """Initialize the reference with a reactive id.

        Args:
            rid: The unique reactive identifier.
        """
        self.rid = rid
    def __repr__(self):
        return f'@{self.rid}'


class DeltaType(Enum):
    """Enumeration of all possible reactive change types.

    These values are serialized into the binary delta protocol so clients
    know how to apply incoming patches.  ``ROOT`` is used exclusively by
    ``server.collect()`` to mark top-level instances that should trigger
    ``reactive_live`` (and a ``LifecycleEvent.CREATE`` callback) on the
    client side.
    """
    UPDATE = 0
    CREATE = 1
    ROOT = 2
    CLEAR = 3
    REMOVE = 4
    INSERT = 5
    POP = 6
    SORT = 7
    REVERSE = 8
    APPEND = 9
    EXTEND = 10
    SET = 11


class LifecycleEvent(Enum):
    """Client-side lifecycle events triggered by the context registry.

    ``CREATE`` fires when an instance is registered via ``reactive_live``.
    ``DELETE`` fires when an instance is removed via ``unregister``
    (driven by reference-count drops from ``reactive_disconnect`` chains).
    """
    CREATE = 0
    DELETE = 1


class _ReactiveAnchor:
    """Internal descriptor that marks a field as reactive on an RClass.

    Stores metadata about a reactive field: its declared type, default
    value, factory callable, and whether it represents a container,
    a reactive reference, or a self-reference.
    """
    def __init__(self, cls, default, factory, is_container, is_reactive, is_self):
        """Initialize the reactive field descriptor.

        Args:
            cls: The declared type of the field.
            default: Static default value (or None).
            factory: Zero-argument callable for the default value (or None).
            is_container: True if the field holds a list/dict/set.
            is_reactive: True if the field references another ``ReactBase`` (include containers).
            is_self: True if the field is a self-reference (resolved lazily).
        """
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
    """Central registry that manages reactive instance lifecycles and type identities.

    Tracks all live reactive instances by their unique id, maps between
    Python types and numeric type ids for serialization, and owns the
    routers that dispatch deltas.  Thread-safe via an internal lock.

    A global ``default_context`` is created at module load; most single-context
    applications can use that directly.
    """

    _MAX_ID: int = (1 << 64) - 1
    _types: dict[type, int]
    _rtypes: dict[int, type]
    _lock: threading.Lock
    _lifecycle_handlers: dict[LifecycleEvent, list[Callable[["ReactBase"], Any]]]

    is_client: bool = False


    def __init__(self, is_client: bool = False):
        """Initialize the context.

        Args:
            is_client: If True, this context operates on the client side and
                will NOT push ANY deltas to routers.
        """
        self._lock = threading.Lock()
        self.is_client = is_client
        self._react_id = 0
        self._live_reacts: dict[int, "ReactBase"] = {}
        self._routers: dict[str, "ReactRouter"] = {}
        self._types = { RList: 0, RDict: 1, RSet: 2, }
        self._rtypes = { 0: RList, 1: RDict, 2: RSet, }
        self._lifecycle_handlers = {}

    def raise_lifecycle_event(self, event: LifecycleEvent, instance: "ReactBase"):
        """Raise a lifecycle event for a reactive instance.

        Args:
            event: The event type (e.g. "create", "delete").
            instance: The ``ReactBase`` instance to raise the event for.
        """
        for handler in self._lifecycle_handlers.get(event, []):
            handler(instance)


    def next_react_id(self) -> int:
        """Allocate and return the next unique reactive id.

        The id wraps around after 2^64-1 to avoid overflow.

        Returns:
            A new unique reactive id as an integer.
        """
        with self._lock:
            if self._react_id >= self._MAX_ID:
                self._react_id = 0
            self._react_id += 1
            return self._react_id

    def get_live_react(self, rid: int) -> "ReactBase | None":
        """Look up a live reactive instance by its id.

        Returns None (with a warning log) if the id is not registered.

        Args:
            rid: The reactive id to look up.

        Returns:
            The ``ReactBase`` instance, or None if not found.
        """
        react = self._live_reacts.get(rid, None)
        if react is None:
            logger.warning(f'Null reference to react instance at {rid}')
        return react

    def has_live_react(self, rid: int) -> bool:
        """Check if a reactive instance with the given id is registered.

        Args:
            rid: The reactive id to check.

        Returns:
            True if the id is registered, False otherwise.
        """
        with self._lock:
            return rid in self._live_reacts

    def register(self, instance: "ReactBase"):
        """Register a reactive instance in the live registry.

        Called automatically when an instance transitions to the live state.

        Args:
            instance: The ``ReactBase`` instance to register.
        """
        with self._lock:
            self._live_reacts[instance.__rp_rid__] = instance

    def unregister(self, rid: int) -> "ReactBase | None":
        """Remove a reactive instance from the registry and return it.

        Returns None if the id was not registered.

        Args:
            rid: The reactive id to unregister.

        Returns:
            The removed ``ReactBase`` instance, or None.
        """
        with self._lock:
            return self._live_reacts.pop(rid, None)

    def create_router(self, name: str) -> "ReactRouter":
        """Create and register a new router with the given name.

        Routers owned by a client-side context will not push deltas.

        Args:
            name: A unique name for the router.

        Returns:
            The newly created ``ReactRouter``.
        """
        router = ReactRouter(name, self)
        with self._lock:
            self._routers[name] = router
        return router

    def include_type(self, *multiple_cls: type["ReactBase"]) -> None:
        """Assign numeric type ids to the given RClass types.

        Recursively discovers transitive dependencies via each class's
        ``__reactive_include__`` set so that all referenced types get ids.
        Types are sorted by fully-qualified name for deterministic ordering.

        Args:
            *multiple_cls: One or more ``RClass`` subtypes to register.
        """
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
        """Return the numeric type id for *cls*.

        Args:
            cls: The ``ReactBase`` subclass.

        Returns:
            The numeric type id, or -1 if not registered.
        """
        return self._types.get(cls, -1)
    
    def get_type(self, tid: int) -> Optional[type["ReactBase"]]:
        """Return the Python type for the given numeric type id.

        Args:
            tid: The numeric type id.

        Returns:
            The corresponding ``ReactBase`` subclass, or None.
        """
        return self._rtypes.get(tid, None)
    
    def add_lifecycle_handler(self, event: LifecycleEvent, handler: Callable[["ReactBase"], None]):
        if (handlers := self._lifecycle_handlers.get(event, None)) is None:
            handlers = []
            self._lifecycle_handlers[event] = handlers
        handlers.append(handler)


class ReactRouter:
    """Routes reactive deltas from instances to a callback (server push or client apply).

    Each router belongs to a ``ReactContext`` and operates in one of two
    modes set via ``set_mode()``:

    * **instant** (default) — every delta is forwarded to the callback immediately.
    * **batch** — deltas are accumulated and the callback receives them in
      groups, which the ``ReactServer`` uses to build ``MultiDelta`` packets.

    Can be used as a class decorator to bind an ``RClass`` to this router.
    """

    name: str
    context: ReactContext

    _interval: float = 0.0
    _is_instant: bool = True
    _router_callback: Optional[Callable[["ReactiveDelta"], None]] = None

    def __init__(self, name: str, context: ReactContext):
        """Initialize the router.

        Args:
            name: A human-readable name for this router.
            context: The ``ReactContext`` that owns this router.
        """
        self.name = name
        self.context = context

    def __call__(self, cls: type[T]) -> type[T]:
        """Decorator: bind *cls* (an RClass) to this router and its context.

        Args:
            cls: An ``RClass`` subclass to bind.

        Returns:
            The same class (for use as a decorator).
        """
        setattr(cls, '__reactive_router__', self)
        setattr(cls, '__reactive_context__', self.context)
        return cls


    def set_mode(self, interval: float = 0) -> Self:
        """Configure the delta dispatch mode.

        Args:
            interval: If <= 0, use instant mode. Otherwise batch deltas
                      with the given interval (in seconds).

        Returns:
            self for method chaining.
        """
        self._interval = interval
        self._is_instant = interval < 0
        return self

    def push_delta(self, delta: "ReactiveDelta"):
        """Forward a delta to the registered callback (if any).

        Args:
            delta: The ``ReactiveDelta`` to push.
        """
        if self._router_callback:
            try:
                self._router_callback(delta)
            except Exception as e:
                logger.error(f'Error in router callback for {self.name}: {e}')

    def set_callback(self, callback: Callable[["ReactiveDelta"], None]) -> None:
        """Register the callback that receives deltas pushed through this router.

        Args:
            callback: A callable that accepts a ``ReactiveDelta``.
        """
        self._router_callback = callback
    
    @property
    def is_client(self) -> bool:
        """True if this router's context is a client-side context."""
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
    """Encode a signed integer as an unsigned integer using zigzag encoding.

    Maps negative values to odd numbers so that small-magnitude integers
    (both positive and negative) yield small unsigned values suitable for
    LEB128 compression.

    Args:
        value: The signed integer to encode.

    Returns:
        The zigzag-encoded unsigned integer.
    """
    if value >= 0:
        return value << 1
    return ((-value) << 1) - 1


def _zigzag_decode(value: int) -> int:
    """Decode a zigzag-encoded unsigned integer back to a signed integer.

    Args:
        value: The zigzag-encoded unsigned integer.

    Returns:
        The decoded signed integer.
    """
    if value & 1:
        return -(value >> 1) - 1
    return value >> 1


def _encode_leb128_u(value: int) -> bytes:
    """Encode an unsigned integer as LEB128 variable-length bytes.

    Args:
        value: The unsigned integer to encode.

    Returns:
        The LEB128-encoded bytes.
    """
    result = bytearray()
    while value > 0x7F:
        result.append((value & 0x7F) | 0x80)
        value >>= 7
    result.append(value & 0x7F)
    return bytes(result)


def _decode_leb128_u(data: bytes, offset: int) -> tuple[int, int]:
    """Decode a LEB128 unsigned integer from *data* starting at *offset*.

    Args:
        data: The raw byte buffer.
        offset: The starting byte position.

    Returns:
        A tuple of ``(decoded_value, new_offset)``.
    """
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
    """Internal entry representing a registered watch callback with its filter criteria.

    Ordered by priority (lower = higher priority) via heap-based comparisons.
    """
    def __init__(
        self,
        callback: WatchCallback,
        priority: int,
        depth: int,
        field: int
    ):
        """Initialize the watch item.

        Args:
            callback: The function to call when a matching delta arrives.
            priority: Lower values execute first (heap-ordered).
            depth: Maximum propagation depth this callback responds to.
            field: Numeric field id filter (-1 means catch all fields).
        """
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
    """Abstract base for all reactive objects in the framework.

    Manages the reactive lifecycle (live/die), delta propagation, watch
    callback dispatch, and serialization hooks. Every reactive type
    (``RClass`` and the container types ``RList``, ``RDict``, ``RSet``)
    derives from this class.

    Key instance attributes (all prefixed ``__rp_`` for internal use):
        * ``__rp_rid__`` — unique reactive id assigned by the context.
        * ``__rp_live__`` — reference count; > 0 means the instance is "alive".
        * ``__rp_parent__`` — parent reactive instance, set when connected.
        * ``__rp_router__`` — the ``ReactRouter`` this instance is bound to.
        * ``__rp_context__`` — the owning ``ReactContext``.
        * ``__rp_cmap__`` — maps child reactive ids to local field ids for
          correct watch filtering.
        * ``__rp_wcbs__`` / ``__rp_twcbs__`` — registered watch callbacks.
    """

    __rp_rid__: int
    __rp_live__: int = 0
    __rp_parent__: Optional["ReactBase"] = None
    __rp_router__: "ReactRouter"
    __rp_context__: "ReactContext"

    __rp_cmap__: dict[int, int] = {} # connection map
    __rp_wcbs__: ReactWatchCallbacks # watch callbacks
    __rp_twcbs__: dict[DeltaType, ReactWatchCallbacks] # typed watch callbacks

    __reactive_include__: ClassVar[set[type["ReactBase"]]] = set()

    def __new__(cls, *args, **kwargs) -> Self:
        instance = super().__new__(cls)
        instance.__rp_cmap__ = {}
        instance.__rp_wcbs__ = []
        instance.__rp_twcbs__ = {}
        return instance

    @abstractmethod
    def reactive_dump(self) -> Any:
        """Serialize this instance to a plain data structure for transport.

        Returns:
            A JSON-like structure (tuple/list/dict of primitives and ReactIDs)
            that can be passed to ``_encode_value`` for binary serialization.
        """
        ...
    
    @classmethod
    @abstractmethod
    def reactive_load(cls, router: ReactRouter, data: Any) -> Self:
        """Reconstruct an instance from deserialized data on the client side.

        Args:
            router: The router (and context) the new instance should be bound to.
            data: The result of a previous ``reactive_dump()`` call.

        Returns:
            A fully initialized instance with all cross-references resolved.
        """
        ...
    
    @abstractmethod
    def reactive_reacts(self) -> list["ReactBase"]:
        """Return all child reactive instances directly owned by this instance.

        Returns:
            A list of child ``ReactBase`` instances.
        """
        ...

    @abstractmethod
    def reactive_patch(self, delta: "ReactiveDelta"):
        """Apply an incoming delta to mutate this instance in place.

        Called on the client side when a delta is received for this instance.

        Args:
            delta: The ``ReactiveDelta`` to apply.
        """
        ...

    @abstractmethod
    def reactive_field_id(self, field: str) -> int:
        """Map a field name to its numeric field id.

        Args:
            field: The field name to look up.

        Returns:
            The numeric field id, or -1 if not found.
        """
        ...


    def reactive_connect(self, react: "ReactBase") -> "ReactBase":
        """Attach *react* as a child and mark it as live.

        Sets the parent reference and increments the child's live count.

        Args:
            react: The ``ReactBase`` instance to attach.

        Returns:
            The attached instance (same as *react*).
        """
        react.__rp_parent__ = self
        react.reactive_live()
        return react

    def reactive_disconnect(self, react: "ReactBase") -> "ReactBase":
        """Detach *react* from this parent and mark it as dead.

        Decrements the child's live count; the child is fully removed
        from the context when the count reaches zero.

        Args:
            react: The ``ReactBase`` instance to detach.

        Returns:
            The detached instance (same as *react*).
        """
        react.__rp_parent__ = None
        react.reactive_die()
        return react
    
    def reactive_live(self, root: bool = False):
        """Transition this instance to the live state.

        On first call (when the live count goes from 0 to 1), the instance
        is registered with its context and a delta is pushed (unless
        this is a client-side context).

        Args:
            root: If True, emit ``DeltaType.ROOT`` so the client calls
                ``reactive_live`` (and fires ``LifecycleEvent.CREATE``
                callbacks).  Used by ``server.collect()`` for top-level
                instances.  Default (False) emits ``DeltaType.CREATE``
                so the client only registers without lifecycle callbacks.
        """
        if self.__rp_live__ == 0:
            self.__rp_context__.raise_lifecycle_event(LifecycleEvent.CREATE, self)
            self.__rp_context__.register(self)
            if not self.__rp_router__.is_client:
                delta_type = DeltaType.ROOT if root else DeltaType.CREATE
                self.__rp_router__.push_delta(ReactiveDelta(
                    self.__rp_rid__, self.__rp_context__.get_type_id(self.__class__),
                    delta_type, self.reactive_dump()))
        self.__rp_live__ += 1
    
    def reactive_die(self):
        """Decrement the live count; destroy when it reaches zero.

        When the count hits zero the instance is unregistered from its
        context (which triggers a ``LifecycleEvent.DELETE`` on the client
        side) and all child reactive instances are recursively killed.
        """
        if self.__rp_live__ == 0:
            return
        self.__rp_live__ -= 1
        if self.__rp_live__ == 0:
            self.__rp_context__.raise_lifecycle_event(LifecycleEvent.DELETE, self)
            self.__rp_context__.unregister(self.__rp_rid__)
            for react in self.reactive_reacts():
                react.reactive_die()


    def reactive_propagate(
        self,
        delta: "ReactiveDelta",
        depth: int = 0,
        previous: Optional["ReactBase"] = None
    ) -> None:
        """Call local watch callbacks and bubble the delta up to the parent.

        On the server side, the delta is also pushed to the router at depth 0
        so it can be serialized and sent to clients.

        Args:
            delta: The delta being propagated.
            depth: Current propagation depth (starts at 0).
            previous: The child instance that originated (or forwarded) the delta.
        """
        if depth > _max_depth:
            logger.warning(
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
        """Invoke matching watch callbacks on this instance for the given delta.

        Callbacks are ordered by priority and filtered by field id and depth.
        If a callback returns ``True``, subsequent callbacks are skipped.

        When *previous* is not None, the field id is resolved from the
        ``__rp_cmap__`` mapping of that child instance, so callbacks know
        which field changed.
        """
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
        """Register a watch callback on this instance.

        Args:
            callback: Called with ``(instance, delta)`` whenever a matching
                      delta arrives. Return ``True`` to stop propagation.
            priority: Lower values run first (heap-ordered).
            catch: If set, only fire for this specific ``DeltaType``.
            depth: Maximum propagation depth this callback cares about.
            field: If set, only fire for changes to this field name.
        """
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
        """Remove a previously registered watch callback from this instance.

        Args:
            callback: The callback function to remove.
        """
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
        """Resolve a ``ReactID`` wrapper back to a live instance, or pass through.

        On the client side, serialized data may contain ``ReactID`` placeholders
        instead of full objects. This method dereferences them via the context.

        Args:
            pack: The value to unpackage (may be a ``ReactID`` or any other value).

        Returns:
            The resolved ``ReactBase`` instance if *pack* is a ``ReactID``,
            otherwise *pack* itself.
        """
        if isinstance(pack, ReactID):
            return self.__rp_context__.get_live_react(pack.rid)
        return pack


# =============================================================================
# React watch — reactive_watch
# =============================================================================


class _WatchDecorator(Generic[RT]):
    """Callable returned by ``watch()`` that doubles as a decorator.

    When used as ``@watch(instance, ...)`` on a function, it registers
    that function as a watch callback on *instance*.
    """
    def __init__(
        self,
        instance: RT,
        priority: int,
        catch: Optional[DeltaType],
        depth: int,
        field: Optional[str]
    ) -> None:
        """Initialize the watch decorator.

        Args:
            instance: The reactive instance being watched.
            priority: Lower values execute first.
            catch: If set, only handle this specific ``DeltaType``.
            depth: Maximum propagation depth to respond to.
            field: If set, only respond to changes on this field name.
        """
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
    """Register a callback that fires when *instance* receives a matching delta.

    Can be used either imperatively (passing *callback*) or as a decorator::

        @watch(player, field="hp")
        def on_hp_change(instance, delta):
            print(f"HP changed to {instance.hp}")

    Args:
        instance: The reactive instance to watch.
        field: If set, only trigger for changes to this field name.
        callback: The function to call (if using imperative style).
        depth: Maximum propagation depth to listen at (default 1 for
               self and immediate ReactBase children).
        priority: Lower values execute first.
        catch: If set, only trigger for this specific ``DeltaType``.

    Returns:
        A ``_WatchDecorator`` that can be used as a decorator for the callback.
    """
    if callback:
        instance.reactive_watch(callback, priority, catch, depth, field)
    return _WatchDecorator(instance, priority, catch, depth, field)


# =============================================================================
# Container type wrapping — method_wrapper, ObservePatching
# =============================================================================

def method_wrapper(method, mid):
    """Wrap a container mutating method so it produces a ``ReactiveDelta`` on each call.

    Args:
        method: The original bound method (e.g. ``list.append``).
        mid: Integer index identifying the method within its container class.

    Returns:
        A wrapped callable that invokes ``reactive_modified`` on the instance,
        calls the original method, and then propagates the resulting delta.
    """

    def wrapped(*args, **kwargs):
        instance, trailing = args[0], args[1:]
        if modified := getattr(instance, 'reactive_modified', None):
            return modified(mid, trailing, kwargs)
        return None

    return wrapped


class RContainer(ReactBase):
    """Abstract base for reactive container types (RList, RDict, RSet).

    Uses ``__init_subclass__`` to wrap the mutating methods named in the
    ``on`` parameter so that every mutation generates a ``ReactiveDelta``.

    Subclasses must implement ``reactive_from`` and ``reactive_modified``.
    """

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
        """Create a new reactive container from an unwrapped plain container.

        Recursively transforms nested containers and reactive references.

        Args:
            router: The router that will own the new container.
            unwrapped: The plain container data (list/dict/set).

        Returns:
            A new reactive container instance.
        """
        ...
    @abstractmethod
    def reactive_modified(self, mid: int, args: tuple, kwargs: dict) -> Any:
        """Produce a ``ReactiveDelta`` for the mutating method identified by *mid*.

        Args:
            mid: Method index (matches the ``on`` tuple order).
            args: The original method arguments (excluding ``self``).
            kwargs: The original keyword arguments.

        Returns:
            The return value of the underlying native container method,
            or ``None`` if the mutation does not produce a result.
        """
        ...
    
    def reactive_post_init(self, router: Optional[ReactRouter] = None) -> None:
        """Initialise internal bookkeeping after construction.

        Assigns the router, context, and (on the server side) a fresh reactive id.

        Args:
            router: The router to bind to, or ``default_router`` if None.
        """
        self.__rp_router__ = router or default_router
        self.__rp_context__ = self.__rp_router__.context
        if not self.__rp_context__.is_client:
            self.__rp_rid__ = self.__rp_context__.next_react_id()
        self.__rp_wcbs__ = []
        self.__rp_twcbs__ = {}

    def reactive_transform(self, item: Any) -> tuple[Any, bool]:
        """Wrap a plain container or connect a reactive child as needed.

        Plain lists/dicts/sets are converted to their reactive counterparts.
        Already-reactive items are connected to this container.

        Args:
            item: The item to potentially transform.

        Returns:
            The transformed item (may be the same object if no wrapping needed).
        """
        if isinstance(item, ReactBase):
            pass
        elif isinstance(item, list):
            item = RList.reactive_from(self.__rp_router__, item)
        elif isinstance(item, dict):
            item = RDict.reactive_from(self.__rp_router__, item)
        elif isinstance(item, set):
            item = RSet.reactive_from(self.__rp_router__, item)
        else:
            return item, False
        return item, True

    @override
    def reactive_field_id(self, field: str) -> int:
        """Containers have no named fields, so always return -1."""
        return -1

# =============================================================================
# Reactive container types — RList, RDict, RSet
# =============================================================================

def _id_or_normal(item: Any) -> Any:
    """Convert a ``ReactBase`` to a ``ReactID``; pass everything else through.

    Args:
        item: Any value, possibly a ``ReactBase`` instance.

    Returns:
        A ``ReactID`` if *item* is a ``ReactBase``, otherwise *item* unchanged.
    """
    if isinstance(item, ReactBase):
        return ReactID(item.__rp_rid__)
    else:
        return item


class RList(list, RContainer, on=(
    'append', 'extend', 'insert', 'remove', 'pop',
    'clear', 'sort', 'reverse', '__setitem__'
)):
    """A reactive list that emits deltas for every mutation.

    Inherits from both ``list`` and ``RContainer``. Every mutating method
    listed in the ``on`` tuple is automatically wrapped to produce the
    corresponding ``DeltaType`` (APPEND, EXTEND, INSERT, REMOVE, POP,
    CLEAR, SORT, REVERSE, SET).
    """

    @override
    def reactive_modified(self, mid: int, args: tuple, kwargs: dict) -> Any:
        result = None
        match mid:
            case 0:
                # append
                data, is_react = self.reactive_transform(args[0])
                if is_react:
                    self.reactive_connect(data)
                result = list.append(self, data)
                self.reactive_propagate(ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.APPEND, _id_or_normal(data)
                ))
            case 1:
                # extend
                transformed = []
                for item in cast(list, args[0]):
                    data, is_react = self.reactive_transform(item)
                    if is_react:
                        self.reactive_connect(data)
                    transformed.append(data)
                dumped = [_id_or_normal(item) for item in transformed]
                result = list.extend(self, transformed)
                self.reactive_propagate(ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.EXTEND, dumped
                ))
            case 2:
                # insert
                index, _ = self.reactive_transform(args[0])
                data, is_react = self.reactive_transform(args[1])
                if is_react:
                    self.reactive_connect(data)
                result = list.insert(self, index, data)
                self.reactive_propagate(ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.INSERT,
                    (_id_or_normal(index), _id_or_normal(data))
                ))
            case 3:
                # remove
                value, is_react = self.reactive_transform(args[0])
                result = list.remove(self, value)
                if is_react:
                    self.reactive_disconnect(value)
                self.reactive_propagate(ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.REMOVE, _id_or_normal(value)
                ))
            case 4:
                # pop
                index = -1
                if len(args) > 0:
                    index, _ = self.reactive_transform(args[0])
                result = list.pop(self, index)
                if isinstance(result, ReactBase):
                    self.reactive_disconnect(result)
                self.reactive_propagate(ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.POP, _id_or_normal(index)
                ))
            case 5:
                # clear
                for item in self:
                    if isinstance(item, ReactBase):
                        self.reactive_disconnect(item)
                result = list.clear(self)
                self.reactive_propagate(ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.CLEAR, None
                ))
            case 6:
                # sort
                if kwargs.pop('key', None) is not None:
                    logger.warning("sort with key is not supported")
                reverse = kwargs.get('reverse', False)
                result = list.sort(self, reverse=reverse)
                self.reactive_propagate(ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.SORT, reverse
                ))
            case 7:
                # reverse
                result = list.reverse(self)
                self.reactive_propagate(ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.REVERSE, None
                ))
            case 8:
                # __setitem__
                index = args[0]
                old = list.__getitem__(self, index)
                if isinstance(old, ReactBase):
                    self.reactive_disconnect(old)
                transformed, is_react = self.reactive_transform(args[1])
                if is_react:
                    self.reactive_connect(transformed)
                result = list.__setitem__(self, index, transformed)
                self.reactive_propagate(ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.SET,
                    (_id_or_normal(index), _id_or_normal(transformed))
                ))
        return result
    
    @override
    @staticmethod
    def reactive_from(router: ReactRouter, unwrapped: Any) -> "RList":
        """Create an ``RList`` from a plain list, transforming all items.

        Args:
            router: The router that will own this instance.
            unwrapped: A plain Python list.

        Returns:
            A new ``RList`` with all items recursively transformed.
        """
        container = RList()
        container.reactive_post_init(router)
        for item in cast(list, unwrapped):
            data, is_react = container.reactive_transform(item)
            list.append(container, data)
            if is_react:
                container.reactive_connect(data)
        return container
    
    @override
    @classmethod
    def reactive_load(cls, router: ReactRouter, data: Any) -> Self:
        """Reconstruct an ``RList`` from deserialized data on the client side.

        Args:
            router: The router (and context) to bind to.
            data: The result of a previous ``reactive_dump()`` call.

        Returns:
            A fully reconstructed ``RList``.
        """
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
        """Serialize this ``RList``, replacing reactive items with ``ReactID`` refs.

        Returns:
            A plain list representation.
        """
        data = []
        for item in self:
            if isinstance(item, ReactBase):
                item = ReactID(item.__rp_rid__)
            list.append(data, item)
        return data
    
    @override
    def reactive_reacts(self) -> list[ReactBase]:
        """Return all ``ReactBase`` items contained in this list.

        Returns:
            A list of child ``ReactBase`` instances.
        """
        return [item for item in self if isinstance(item, ReactBase)]
    
    @override
    def reactive_patch(self, delta: "ReactiveDelta"):
        """Apply an incoming delta to mutate this ``RList`` in place.

        Args:
            delta: The ``ReactiveDelta`` to apply.
        """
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
    """A reactive dictionary that emits deltas for every mutation.

    Inherits from both ``dict`` and ``RContainer``. Mutating methods in
    the ``on`` tuple produce the corresponding ``DeltaType`` (SET, POP,
    REMOVE, CLEAR).
    """

    @override
    def reactive_modified(self, mid: int, args: tuple, kwargs: dict) -> Any:
        result = None
        match mid:
            case 0:
                # __setitem__
                key, is_react = self.reactive_transform(args[0])
                value = dict.get(self, key, _UNSET)
                if value is _UNSET:
                    if is_react:
                        self.reactive_connect(key)
                elif isinstance(value, ReactBase):
                    self.reactive_disconnect(value)
                value, is_react = self.reactive_transform(args[1])
                if is_react:
                    self.reactive_connect(value)
                result = dict.__setitem__(self, key, value)
                self.reactive_propagate(ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.SET,
                    (_id_or_normal(key), _id_or_normal(value))
                ))
            case 1:
                # popitem
                result = dict.popitem(self)
                key, value = result
                if isinstance(key, ReactBase):
                    self.reactive_disconnect(key)
                if isinstance(value, ReactBase):
                    self.reactive_disconnect(value)
                self.reactive_propagate(ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.POP, None
                ))
            case 2:
                # pop
                key, is_react = self.reactive_transform(args[0])
                value = dict.pop(self, key, _UNSET)
                if value is _UNSET:
                    if len(args) >= 2:
                        result = args[1]
                    else:
                        raise KeyError(key)
                else:
                    result = value
                    if is_react:
                        self.reactive_disconnect(key)
                    if isinstance(value, ReactBase):
                        self.reactive_disconnect(value)
                    self.reactive_propagate(ReactiveDelta(
                        self.__rp_rid__, 0, DeltaType.REMOVE, _id_or_normal(key)
                    ))
            case 3:
                # clear
                for key, value in self.items():
                    if isinstance(key, ReactBase):
                        self.reactive_disconnect(key)
                    if isinstance(value, ReactBase):
                        self.reactive_disconnect(value)
                result = dict.clear(self)
                self.reactive_propagate(ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.CLEAR, None
                ))
        return result
    
    @override
    @staticmethod
    def reactive_from(router: ReactRouter, unwrapped: Any) -> "RDict":
        """Create an ``RDict`` from a plain dict, transforming all values.

        Args:
            router: The router that will own this instance.
            unwrapped: A plain Python dict.

        Returns:
            A new ``RDict`` with all values recursively transformed.
        """
        container = RDict()
        container.reactive_post_init(router)
        for key, value in cast(dict, unwrapped).items():
            data, is_react = container.reactive_transform(value)
            dict.__setitem__(container, key, data)
            if is_react:
                container.reactive_connect(data)
        return container
    
    @override
    @classmethod
    def reactive_load(cls, router: ReactRouter, data: Any) -> Self:
        """Reconstruct an ``RDict`` from deserialized data on the client side.

        Args:
            router: The router (and context) to bind to.
            data: The result of a previous ``reactive_dump()`` call.

        Returns:
            A fully reconstructed ``RDict``.
        """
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
        """Serialize this ``RDict``, replacing reactive values with ``ReactID`` refs.

        Returns:
            A plain dict representation.
        """
        data = {}
        for key, value in self.items():
            if isinstance(value, ReactBase):
                value = ReactID(value.__rp_rid__)
            data[key] = value
        return data
    
    @override
    def reactive_reacts(self) -> list[ReactBase]:
        """Return all ``ReactBase`` values contained in this dictionary.

        Returns:
            A list of child ``ReactBase`` instances.
        """
        reacts = []
        for key, value in self.items():
            if isinstance(key, ReactBase):
                reacts.append(key)
            if isinstance(value, ReactBase):
                reacts.append(value)
        return reacts
    
    @override
    def reactive_patch(self, delta: "ReactiveDelta"):
        """Apply an incoming delta to mutate this ``RDict`` in place.

        Args:
            delta: The ``ReactiveDelta`` to apply.
        """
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
    """A reactive set that emits deltas for every mutation.

    Inherits from both ``set`` and ``RContainer``. Mutating methods in
    the ``on`` tuple produce the corresponding ``DeltaType`` (APPEND for
    add, REMOVE for remove, CLEAR).
    """

    @override
    def reactive_modified(self, mid: int, args: tuple, kwargs: dict) -> Any:
        result = None
        match mid:
            case 0:
                # add
                data, is_react = self.reactive_transform(args[0])
                if is_react:
                    self.reactive_connect(data)
                result = set.add(self, data)
                self.reactive_propagate(ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.APPEND, _id_or_normal(data)
                ))
            case 1:
                # remove
                data, is_react = self.reactive_transform(args[0])
                result = set.remove(self, data)
                if is_react:
                    self.reactive_disconnect(data)
                self.reactive_propagate(ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.REMOVE, _id_or_normal(data)
                ))
            case 2:
                # clear
                for item in self:
                    if isinstance(item, ReactBase):
                        self.reactive_disconnect(item)
                result = set.clear(self)
                self.reactive_propagate(ReactiveDelta(
                    self.__rp_rid__, 0, DeltaType.CLEAR, None
                ))
        return result

    @override
    @staticmethod
    def reactive_from(router: ReactRouter, unwrapped: Any) -> "RSet":
        """Create an ``RSet`` from a plain set, transforming all items.

        Args:
            router: The router that will own this instance.
            unwrapped: A plain Python set.

        Returns:
            A new ``RSet`` with all items recursively transformed.
        """
        container = RSet()
        container.reactive_post_init(router)
        for item in cast(set, unwrapped):
            data, is_react = container.reactive_transform(item)
            set.add(container, data)
            if is_react:
                container.reactive_connect(data)
        return container
    
    @override
    @classmethod
    def reactive_load(cls, router: ReactRouter, data: Any) -> Self:
        """Reconstruct an ``RSet`` from deserialized data on the client side.

        Args:
            router: The router (and context) to bind to.
            data: The result of a previous ``reactive_dump()`` call.

        Returns:
            A fully reconstructed ``RSet``.
        """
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
        """Serialize this ``RSet``, replacing reactive items with ``ReactID`` refs.

        Returns:
            A plain set representation.
        """
        data = set()
        for item in self:
            if isinstance(item, ReactBase):
                item = ReactID(item.__rp_rid__)
            data.add(item)
        return data
    
    @override
    def reactive_reacts(self) -> list[ReactBase]:
        """Return all ``ReactBase`` items contained in this set.

        Returns:
            A list of child ``ReactBase`` instances.
        """
        return [item for item in self if isinstance(item, ReactBase)]
    
    @override
    def reactive_patch(self, delta: "ReactiveDelta"):
        """Apply an incoming delta to mutate this ``RSet`` in place.

        Args:
            delta: The ``ReactiveDelta`` to apply.
        """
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
    """A single serializable change notification.

    Attributes:
        rid: The reactive id of the instance that changed.
        tid: The field id for UPDATE deltas, or type id for CREATE deltas.
        dtp: The kind of change (from ``DeltaType``).
        data: The change payload, whose meaning depends on *dtp*.
              Already encoded into JSON-like primitives and ``ReactID`` refs.
    """

    def __init__(self, rid: int, tid: int, dtp: DeltaType, data: Any) -> None:
        """Initialize the delta.

        Args:
            rid: Reactive id of the instance that changed.
            tid: The field id for UPDATE deltas, or type id for CREATE deltas.
            dtp: The kind of change.
            data: The change payload (primitives and ``ReactID`` refs).
        """
        self.rid = rid
        self.tid = tid
        self.dtp = dtp
        self.data = data

    def __repr__(self) -> str:
        return f"<{self.dtp} with {self.data} at {self.rid}:{self.tid}>"

    def serialize(self) -> bytes:
        """Encode this delta as a binary frame (9-byte header + tagged value).

        Returns:
            The serialized binary representation.
        """
        header = (
            self.rid.to_bytes(4, 'little') +
            self.tid.to_bytes(4, 'little') +
            bytes([self.dtp.value])
        )
        return header + _encode_value(self.data)

    @staticmethod
    def deserialize_from(data: bytes, offset: int) -> tuple["ReactiveDelta", int]:
        """Decode one delta from *data* starting at *offset*.

        Args:
            data: The raw byte buffer.
            offset: The starting byte position.

        Returns:
            A tuple of ``(decoded_delta, new_offset)``.
        """
        rid = int.from_bytes(data[offset:offset+4], 'little')
        tid = int.from_bytes(data[offset+4:offset+8], 'little')
        dtp = DeltaType(data[offset+8])
        value, new_offset = _decode_value(data, offset + 9)
        return ReactiveDelta(rid, tid, dtp, value), new_offset

    @staticmethod
    def deserialize(serialized: bytes) -> "ReactiveDelta":
        """Decode a single ``ReactiveDelta`` from a complete binary frame.

        Args:
            serialized: The raw serialized bytes.

        Returns:
            A new ``ReactiveDelta`` instance.
        """
        d, _ = ReactiveDelta.deserialize_from(serialized, 0)
        return d


# =============================================================================
# MultiDelta — multi-delta binary packet
# =============================================================================

MULTI_DELTA_MAGIC = b"RD"
MULTI_DELTA_VERSION = 0x01
MULTI_DELTA_MAX_BYTES = 65536


class MultiDelta:
    """A batch of ``ReactiveDelta`` objects with binary serialization support.

    The wire format is::

        ┌──────────┬──────────┬───────────┬─────────────────────┐
        │ Magic (2)│ Ver  (1) │ Count (2) │  Delta × Count      │
        │ "RD"     │  0x01    │ u16 LE    │                     │
        └──────────┴──────────┴───────────┴─────────────────────┘

    ``split()`` is used by the server to ensure each packet stays within
    a configurable byte limit (default 64 KiB).
    """

    def __init__(self, deltas: list[ReactiveDelta]):
        """Initialize the multi-delta batch.

        Args:
            deltas: The list of ``ReactiveDelta`` objects in this batch.
        """
        self.deltas = deltas

    def __iter__(self):
        """Iterate over contained deltas."""
        return iter(self.deltas)

    def serialize(self) -> bytes:
        """Encode all deltas into a single binary packet.

        Returns:
            The serialized binary representation.
        """
        header = (
            MULTI_DELTA_MAGIC +
            bytes([MULTI_DELTA_VERSION]) +
            len(self.deltas).to_bytes(2, 'little')
        )
        return header + b"".join(d.serialize() for d in self.deltas)

    def split(self, max_bytes: int = MULTI_DELTA_MAX_BYTES) -> list[bytes]:
        """Split this multi-delta into multiple packets, each ≤ *max_bytes*.

        Each chunk is a valid ``MultiDelta`` on its own (with magic, version,
        and count header).

        Args:
            max_bytes: Maximum byte size per chunk (default 64 KiB).

        Returns:
            A list of binary packet chunks, each a valid ``MultiDelta``.
        """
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
        """Assemble a binary packet from a list of serialized deltas.

        Args:
            items: Pre-serialized delta byte strings.

        Returns:
            A complete ``MultiDelta`` packet as raw bytes.
        """
        header = (
            MULTI_DELTA_MAGIC +
            bytes([MULTI_DELTA_VERSION]) +
            len(items).to_bytes(2, 'little')
        )
        return header + b"".join(items)

    @staticmethod
    def deserialize(data: bytes) -> "MultiDelta":
        """Decode a ``MultiDelta`` from a complete binary packet.

        Args:
            data: The raw serialized bytes.

        Returns:
            A new ``MultiDelta`` instance.

        Raises:
            ValueError: If the magic bytes or version are unrecognized.
        """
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
    """Encode a single value into the ReactPie binary format.

    Uses tagged binary encoding: a one-byte tag followed by type-specific data.
    Supports None, bool, int (zigzag + LEB128), float (IEEE 754 little-endian),
    str/bytes (length-prefixed), ReactID, tuple, list, dict, and set.

    Args:
        value: The value to encode.

    Returns:
        The encoded binary representation.

    Raises:
        TypeError: If *value* has an unsupported type.
    """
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
    """Decode one tagged value from *data* starting at *offset*.

    Args:
        data: The raw byte buffer.
        offset: The starting byte position.

    Returns:
        A tuple of ``(decoded_value, new_offset)``.

    Raises:
        ValueError: If the tag byte is unknown.
    """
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
    """User-facing reactive data model base class.

    Subclass ``RClass`` and declare fields with ``reactive()`` or
    ``reactive_self()`` to automatically get reactive change tracking
    and server→client delta synchronization.

    Example::

        @router
        class Player(RClass):
            hp = reactive(int, default=100)
            name = reactive(str, default="")
            inventory = reactive(list, default=[])
            target = reactive_self()

            def __rinit__(self, name: str = ""):
                self.name = name

            def __post_load__(self):
                print("Player reconstructed on client")

    **Lifecycle callbacks** (override in subclass):
        * ``__rinit__(*args, **kwargs)`` — called after field initialisation.
          Use this instead of ``__init__``.  Delta generation is suppressed
          during this call so that reactive field writes do not produce
          spurious UPDATE deltas before the CREATE delta is sent.
        * ``__post_load__()`` — called after ``reactive_load()`` reconstructs
          the instance on the client side.

    **Class arguments**:
        * ``also`` — tuple of additional ``ReactBase`` types whose type ids
          should be included alongside this class (used for ``include_type``
          discovery).
    """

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
        """Intercept attribute writes on reactive fields to generate deltas.

        When a reactive field is assigned:
        * Container types (list/dict/set) are auto-wrapped into RList/RDict/RSet.
        * Reactive references trigger connect/disconnect lifecycle calls.
        * An UPDATE delta is generated and propagated.

        Delta generation is suppressed while ``__rp_skip__`` is present on
        the instance.  This flag is set during ``__init__`` so that field
        initialization and ``__rinit__`` do not emit deltas.
        """
        delta = None
        not_skip = not hasattr(self, '__rp_skip__')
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
                if not_skip:
                    delta = ReactiveDelta(
                        self.__rp_rid__, self.__reactive_types__[name],
                        DeltaType.UPDATE, data)
                if old is not None:
                    self.__rp_cmap__.pop(old.__rp_rid__, None)
                    self.reactive_disconnect(old)
            elif not_skip:
                delta = ReactiveDelta(
                    self.__rp_rid__, self.__reactive_types__[name],
                    DeltaType.UPDATE, value)

        object.__setattr__(self, name, value)
        if delta is not None:
            self.reactive_propagate(delta)

    @final
    def __init__(self, *args, **kwargs):
        """Initialise all reactive fields with defaults/factories, then call ``__rinit__``.

        Marked ``@final`` to prevent accidental overriding in subclasses;
        use ``__rinit__`` for custom initialization logic.

        A temporary ``__rp_skip__`` attribute is set before ``__rinit__``
        and removed afterwards.  While it exists, ``__setattr__`` suppresses
        delta generation so that field defaults and ``__rinit__``
        modifications do not produce spurious network traffic.

        Args:
            *args: Positional arguments forwarded to ``__rinit__``.
            **kwargs: Keyword arguments forwarded to ``__rinit__``.

        Keyword Args:
            __override: ``(router, context)`` tuple for manual control.
            __empty: If True, skip field initialization (used by ``reactive_load``).
        """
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

        setattr(self, '__rp_skip__', None)
        try:
            self.__rinit__(*args, **kwargs)
        finally:
            delattr(self, '__rp_skip__')

    def __post_load__(self):
        """Called after the instance is reconstructed on the client side.

        Override in subclasses to run custom logic after ``reactive_load``.
        """
        pass

    def __rinit__(self, *args, **kwargs):
        """Called at the end of ``__init__`` after all fields are set up.

        Override in subclasses instead of ``__init__``.  Receives the
        same positional and keyword arguments passed to the constructor.

        Delta generation is suppressed while ``__rinit__`` runs — a
        temporary ``__rp_skip__`` flag is placed on the instance so that
        any reactive field writes made here (e.g. ``self.hp = 100``) do
        not emit UPDATE deltas or trigger ``reactive_live`` on children
        before the parent's CREATE delta has been sent.
        """
        pass


    @override
    def reactive_dump(self) -> tuple[Any, ...]:
        """Serialize this ``RClass`` instance to a tuple of field values.

        Reactive references are replaced with ``ReactID`` placeholders.

        Returns:
            A tuple of field values in field-declaration order.
        """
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
        """Reconstruct an ``RClass`` instance from deserialized data on the client side.

        Resolves ``ReactID`` references via the router's context and calls
        ``__post_load__`` after all fields are assigned.

        Args:
            router: The router (and context) to bind to.
            data: The result of a previous ``reactive_dump()`` call.

        Returns:
            A fully reconstructed instance.
        """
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
        """Return all reactive child references held by this instance.

        Returns:
            A list of child ``ReactBase`` instances.
        """
        reacts = []
        for name, anchor in self.__reactive__.items():
            if anchor.is_reactive:
                react = getattr(self, name)
                if react is not None:
                    reacts.append(react)
        return reacts

    @override
    def reactive_field_id(self, field: str) -> int:
        """Return the numeric field id for *field*.

        Args:
            field: The field name to look up.

        Returns:
            The numeric field id, or -1 if not reactive.
        """
        return self.__reactive_types__.get(field, -1)

    @override
    def reactive_patch(self, delta: ReactiveDelta) -> None:
        """Apply an incoming delta to mutate this ``RClass`` instance in place.

        Args:
            delta: The ``ReactiveDelta`` to apply.
        """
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
    """Declare a reactive field on an ``RClass``.

    Usage::

        class Player(RClass):
            hp = reactive(int, default=100)
            name = reactive(str, default="")
            items = reactive(list, default=[])

    Args:
        cls: The declared Python type for the field.
        default: A static default value.
        factory: A zero-argument callable that produces the default value
                 (useful for mutable defaults).
        is_container: Override auto-detection of list/dict/set as containers.

    Returns:
        An ``_ReactiveAnchor`` descriptor that the metaclass processes.
    """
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
    """Declare a self-referencing reactive field on an ``RClass``.

    The field type is resolved lazily to the class itself, enabling
    recursive or graph-like data models.

    Usage::

        class TreeNode(RClass):
            parent = reactive_self()
            children = reactive(list, default=[])

    Args:
        default: A static default value.
        factory: A zero-argument callable that produces the default value.

    Returns:
        An ``_ReactiveAnchor`` descriptor marked as a self-reference.
    """
    return _ReactiveAnchor(
        None, default, factory, False, True, True
    )  # type: ignore

# Fin. ᓚᘏᗢ