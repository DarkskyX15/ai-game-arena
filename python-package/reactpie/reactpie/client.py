
from logging import getLogger
from typing import Optional, TypeAlias, Callable, Any, TypeVar, Generic

from reactpie import (
    ReactContext, ReactRouter, DeltaType, ReactBase, MultiDelta,
)


logger = getLogger(__name__)
RT = TypeVar("RT", bound=ReactBase)

OnClientHandler: TypeAlias = Callable[[RT], Any]

class _OnClientDecorator(Generic[RT]):
    """Decorator returned by ``ReactClient.on_create()`` / ``on_delete()``.

    Registers the decorated handler so it fires when a CREATE or DELETE
    delta for the given type arrives on the client.
    """
    def __init__(
        self,
        client: "ReactClient",
        catch: DeltaType,
        on: type[RT]
    ):
        """Initialize the decorator.

        Args:
            client: The ``ReactClient`` instance to register with.
            catch: The ``DeltaType`` to listen for (CREATE or DELETE).
            on: The ``RClass`` subclass to filter by.
        """
        self.client = client
        self.catch = catch
        self.on = on
    def __call__(self, handler: OnClientHandler[RT]):
        self.client.register_on(self.catch, handler, self.on)
        return handler

class ReactClient:
    """Client-side reactive state receiver.

    Deserializes ``MultiDelta`` packets received from a ``ReactServer``
    and applies CREATE, DELETE, and UPDATE deltas to local ``ReactBase``
    instances. Supports ``on_create`` / ``on_delete`` decorators for
    reacting to lifecycle events.

    Usage::

        client = ReactClient()
        client.include_type(Player)

        @client.on_create(Player)
        def handle_new_player(instance):
            print(f"Player created: {instance.name}")

        client.push(raw_bytes)
    """

    _context: ReactContext
    _router: ReactRouter
    _client_callbacks: dict[DeltaType, dict[type[ReactBase], OnClientHandler]]


    def __init__(self, context: Optional[ReactContext] = None):
        """Initialize the client.

        Args:
            context: An optional ``ReactContext`` to use. If None, a new
                client-side context is created.
        """
        self._client_callbacks = {}
        self._context = context or ReactContext()
        self._context.is_client = True
        self._router = self._context.create_router("client")

    def register_on(
        self,
        catch: DeltaType,
        handler: OnClientHandler,
        on_type: type[ReactBase]
    ):
        """Register a lifecycle callback for a specific delta type and class.

        Args:
            catch: The ``DeltaType`` to listen for.
            handler: A callable that receives the ``ReactBase`` instance.
            on_type: The ``ReactBase`` subclass to filter by.
        """
        if (handlers := self._client_callbacks.get(catch)) is None:
            handlers = {}
            self._client_callbacks[catch] = handlers
        handlers[on_type] = handler

    def _call_callbacks(self, catch: DeltaType, tid: int, instance: Optional[ReactBase]):
        if (handlers := self._client_callbacks.get(catch)) is None:
            return
        cls = self._context.get_type(tid)
        if cls is None:
            logger.error(f"Unknown type {tid}")
            return
        if (handler := handlers.get(cls)) is None:
            return
        handler(instance)


    def include_type(self, on_type: type[ReactBase]):
        """Register a ``ReactBase`` subclass with the client's context.

        Args:
            on_type: The ``ReactBase`` subclass to register.
        """
        self._context.include_type(on_type)

    def push(self, raw: bytes):
        """Deserialize a ``MultiDelta`` packet and apply all deltas to local state.

        Handles CREATE (instantiates new objects), DELETE (removes objects),
        and UPDATE/container deltas (patches existing objects via
        ``reactive_patch``).

        Args:
            raw: The raw serialized ``MultiDelta`` bytes.
        """
        multi_delta = MultiDelta.deserialize(raw)
        for delta in multi_delta:
            if delta.dtp == DeltaType.CREATE:
                instance = None
                cls = self._context.get_type(delta.tid)
                if cls is None:
                    logger.error(f"Unknown type {delta.tid}")
                    return
                if issubclass(cls, ReactBase):
                    instance = cls.reactive_load(self._router, delta.data)
                    instance.__rp_rid__ = delta.rid
                    self._context.register(instance)
                    self._call_callbacks(delta.dtp, delta.tid, instance)
            elif delta.dtp == DeltaType.DELETE:
                instance = self._context.unregister(delta.rid)
                self._call_callbacks(delta.dtp, delta.tid, instance)
            else:
                instance = self._context.get_live_react(delta.rid)
                if instance is not None:
                    instance.reactive_patch(delta)
                else:
                    logger.error(f"React {delta.rid} not found")
    
    def on_create(self, on_type: type[RT]) -> _OnClientDecorator[RT]:
        """Return a decorator that registers a CREATE lifecycle handler.

        Usage::

            @client.on_create(Player)
            def handle(instance):
                ...

        Args:
            on_type: The ``RClass`` subclass to listen for.

        Returns:
            A ``_OnClientDecorator`` for use as a decorator.
        """
        return _OnClientDecorator(self, DeltaType.CREATE, on_type)
    
    def on_delete(self, on_type: type[RT]) -> _OnClientDecorator[RT]:
        """Return a decorator that registers a DELETE lifecycle handler.

        Usage::

            @client.on_delete(Player)
            def handle(instance):
                ...

        Args:
            on_type: The ``RClass`` subclass to listen for.

        Returns:
            A ``_OnClientDecorator`` for use as a decorator.
        """
        return _OnClientDecorator(self, DeltaType.DELETE, on_type)
    