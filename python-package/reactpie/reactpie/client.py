
from logging import getLogger
from typing import Optional, TypeAlias, Callable, Any, TypeVar, Generic

from reactpie import (
    ReactContext, ReactRouter, DeltaType, ReactBase, MultiDelta, LifecycleEvent,
    ReactiveDelta,
)


logger = getLogger(__name__)
RT = TypeVar("RT", bound=ReactBase)

DeltaHandler: TypeAlias = Callable[[Optional[ReactBase], ReactiveDelta], Any]
LifecycleHandler: TypeAlias = Callable[[RT], None]

class _LifecycleDecorator(Generic[RT]):
    """Decorator returned by ``ReactClient.on_create()`` / ``on_delete()``.

    Registers the decorated handler so it fires when a CREATE or DELETE
    delta for the given type arrives on the client.
    """
    def __init__(
        self,
        client: "ReactClient",
        catch: LifecycleEvent,
        on: type[RT]
    ):
        """Initialize the decorator.

        Args:
            client: The ``ReactClient`` instance to register with.
            catch: The ``LifecycleEvent`` to listen for (CREATE or DELETE).
            on: The ``RClass`` subclass to filter by.
        """
        self.client = client
        self.catch = catch
        self.on = on
    def __call__(self, handler: LifecycleHandler[RT]):
        self.client.register_on_lifecycle(self.catch, self.on, handler)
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
    _delta_callbacks: dict[DeltaType, list[DeltaHandler]]
    _lifecycle_handlers: dict[LifecycleEvent, dict[type[ReactBase], LifecycleHandler]]


    def __init__(self, context: Optional[ReactContext] = None):
        """Initialize the client.

        Args:
            context: An optional ``ReactContext`` to use. If None, a new
                client-side context is created.
        """
        self._delta_callbacks = {}
        self._lifecycle_handlers = {}
        self._context = context or ReactContext()
        self._context.is_client = True
        self._router = self._context.create_router("client")
        self._dispatch_lifecycle(LifecycleEvent.CREATE)
        self._dispatch_lifecycle(LifecycleEvent.DELETE)


    def register_on_lifecycle(
        self,
        catch: LifecycleEvent,
        on_type: type[ReactBase],
        handler: LifecycleHandler
    ) -> bool:
        """Register a lifecycle callback for a specific event and class.

        Args:
            catch: The ``LifecycleEvent`` to listen for.
            on_type: The ``ReactBase`` subclass to filter by.
            handler: A callable that receives the ``ReactBase`` instance.
        """
        handlers = self._lifecycle_handlers.get(catch, None)
        if handlers is None:
            return False
        handlers[on_type] = handler
        return True

    def register_on_delta(
        self,
        catch: DeltaType,
        handler: DeltaHandler
    ):
        """Register a delta callback for a specific delta type and class.

        Args:
            catch: The ``DeltaType`` to listen for.
            handler: A callable that receives the ``ReactBase`` instance.
            on_type: The ``ReactBase`` subclass to filter by.
        """
        if (handlers := self._delta_callbacks.get(catch)) is None:
            handlers = []
            self._delta_callbacks[catch] = handlers
        handlers.append(handler)


    def _call_delta_handlers(self, delta: ReactiveDelta, instance: Optional[ReactBase]):
        if (handlers := self._delta_callbacks.get(delta.dtp, None)) is None:
            return
        for handler in handlers:
            handler(instance, delta)
    
    def _dispatch_lifecycle(self, event: LifecycleEvent):
        
        handlers = {}
        self._lifecycle_handlers[event] = handlers

        def dispatcher(instance: ReactBase):
            handler = handlers.get(instance.__class__, None)
            if handler is None:
                return
            handler(instance)
        
        self._context.add_lifecycle_handler(event, dispatcher)


    def include_type(self, *multi_cls: type[ReactBase]):
        """Register one or more ``ReactBase`` subclasses with the client's context.

        Args:
            *multi_cls: One or more ``ReactBase`` subclasses to register.
        """
        self._context.include_type(*multi_cls)

    def push(self, raw: bytes):
        """Deserialize a ``MultiDelta`` packet and apply all deltas to local state.

        * ``ROOT`` deltas instantiate, call ``reactive_live`` (which fires
          ``LifecycleEvent.CREATE`` → ``on_create`` callbacks), and register.
        * ``CREATE`` deltas instantiate and register only (no callbacks).
        * UPDATE / container deltas patch existing objects via ``reactive_patch``.

        Args:
            raw: The raw serialized ``MultiDelta`` bytes.
        """
        multi_delta = MultiDelta.deserialize(raw)
        for delta in multi_delta:
            logger.debug(f"Received delta: {delta}")
            
            if delta.dtp in (DeltaType.CREATE, DeltaType.ROOT):
                instance = None
                cls = self._context.get_type(delta.tid)
                if cls is None:
                    logger.error(f"Unknown type {delta.tid}")
                    return
                if issubclass(cls, ReactBase):
                    instance = cls.reactive_load(self._router, delta.data)
                    instance.__rp_rid__ = delta.rid
                    if delta.dtp == DeltaType.ROOT:
                        instance.reactive_live()
                    else:
                        self._context.register(instance)

            else:
                instance = self._context.get_live_react(delta.rid)
                if instance is not None:
                    instance.reactive_patch(delta)
                else:
                    logger.error(f"React {delta.rid} not found")
            self._call_delta_handlers(delta, instance)
            
    
    def on_create(self, on_type: type[RT]) -> _LifecycleDecorator[RT]:
        """Return a decorator that registers a CREATE lifecycle handler.

        Usage::

            @client.on_create(Player)
            def handle(instance):
                ...

        Args:
            on_type: The ``RClass`` subclass to listen for.

        Returns:
            A ``_LifecycleDecorator`` for use as a decorator.
        """
        return _LifecycleDecorator(self, LifecycleEvent.CREATE, on_type)
    
    def on_delete(self, on_type: type[RT]) -> _LifecycleDecorator[RT]:
        """Return a decorator that registers a DELETE lifecycle handler.

        Usage::

            @client.on_delete(Player)
            def handle(instance):
                ...

        Args:
            on_type: The ``RClass`` subclass to listen for.

        Returns:
            A ``_LifecycleDecorator`` for use as a decorator.
        """
        return _LifecycleDecorator(self, LifecycleEvent.DELETE, on_type)
    