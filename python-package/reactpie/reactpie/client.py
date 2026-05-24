
from logging import getLogger
from typing import Optional, TypeAlias, Callable, Any, TypeVar, Generic

from reactpie import (
    ReactContext, ReactRouter, DeltaType, ReactBase, MultiDelta,
)


logger = getLogger(__name__)
RT = TypeVar("RT", bound=ReactBase)

OnClientHandler: TypeAlias = Callable[[RT], Any]

class _OnClientDecorator(Generic[RT]):
    def __init__(
        self,
        client: "ReactClient",
        catch: DeltaType,
        on: type[RT]
    ):
        self.client = client
        self.catch = catch
        self.on = on
    def __call__(self, handler: OnClientHandler[RT]):
        self.client.register_on(self.catch, handler, self.on)
        return handler

class ReactClient:

    _context: ReactContext
    _router: ReactRouter
    _client_callbacks: dict[DeltaType, dict[type[ReactBase], OnClientHandler]]


    def __init__(self, context: Optional[ReactContext] = None):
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
        self._context.include_type(on_type)

    def push(self, raw: bytes):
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
        return _OnClientDecorator(self, DeltaType.CREATE, on_type)
    
    def on_delete(self, on_type: type[RT]) -> _OnClientDecorator[RT]:
        return _OnClientDecorator(self, DeltaType.DELETE, on_type)
    