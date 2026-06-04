
import logging
import asyncio
from typing import Self, AsyncGenerator, Optional

from reactpie import (
    ReactRouter, ReactiveDelta, MultiDelta, RClass, ReactContext, default_context
)


logger = logging.getLogger(__name__)


class ReactServer:
    """Server-side reactive state manager that serializes deltas into byte packets.

    Binds one or more ``ReactRouter`` instances and pushes their deltas
    through an ``asyncio.Queue`` so that ``serve()`` can yield serialized
    ``MultiDelta`` packets (e.g., for WebSocket transport).

    Two dispatch modes are determined by each router's ``set_mode()``:

    * **instant** — each delta is wrapped into a ``MultiDelta(count=1)`` and
      queued immediately.
    * **batch** — deltas are accumulated in a buffer and flushed periodically
      as ``MultiDelta`` chunks split to fit within ``MAX_PACKET_BYTES``.

    Usage::

        server = ReactServer()
        router = server.create_router("r1").set_mode(0.1)
        server.append(router)
        async for packet in server.serve():
            websocket.send(packet)
    """

    _tasks: list[asyncio.Task[None]]
    _routers: list[ReactRouter]
    _queue: asyncio.Queue[bytes]
    _buffers: list[list[ReactiveDelta]]

    MAX_PACKET_BYTES: int = 65536

    def __init__(self, context: Optional[ReactContext] = default_context):
        """Initialize the server.

        Args:
            context: An optional ``ReactContext`` to use. If None, a new
                context is created. Defaults to the global ``default_context``.
        """
        self._context = context or ReactContext()
        self._context.is_client = False
        self._queue = asyncio.Queue()
        self._tasks = []
        self._routers = []
        self._buffers = []

    def _instant_task(self, delta: ReactiveDelta) -> None:
        """Serialize a single delta into a ``MultiDelta`` packet and enqueue it.

        Args:
            delta: The ``ReactiveDelta`` to send immediately.
        """
        packet = MultiDelta([delta]).serialize()
        self._queue.put_nowait(packet)

    async def _batch_task(
        self,
        name: str,
        interval: float,
        buffer: list[ReactiveDelta],
    ) -> None:
        """Periodically flush a delta buffer as ``MultiDelta`` packets.

        Args:
            name: Task name for logging.
            interval: Seconds between flush cycles.
            buffer: A mutable list of accumulated ``ReactiveDelta`` objects.
        """
        try:
            while True:
                if buffer:
                    multi = MultiDelta(buffer)
                    for chunk in multi.split(self.MAX_PACKET_BYTES):
                        await self._queue.put(chunk)
                    buffer.clear()
                await asyncio.sleep(interval)
        except asyncio.CancelledError:
            logger.info(f"{name} cancelled.")

    def _create_tasks(
        self,
        task_loop: asyncio.AbstractEventLoop,
    ) -> None:
        """Create asyncio tasks for each batch-mode router.

        Args:
            task_loop: The event loop on which to create the tasks.
        """
        for i, router in enumerate(self._routers):
            if router._is_instant:
                continue
            name = f"reactpie-server-batch-{i}"
            buffer = self._buffers[i]
            self._tasks.append(
                task_loop.create_task(
                    self._batch_task(name, router._interval, buffer),
                    name=name,
                )
            )

    def append(self, *routers: ReactRouter) -> Self:
        """Bind one or more routers to this server.

        Instant routers are connected directly to the queue; batch routers
        get a buffer that is flushed periodically.

        Args:
            *routers: One or more ``ReactRouter`` instances.

        Returns:
            self for method chaining.
        """
        self._routers.extend(routers)
        for router in routers:
            if router._is_instant:
                router.set_callback(self._instant_task)
            else:
                buffer: list[ReactiveDelta] = []
                router.set_callback(lambda delta: buffer.append(delta))
                self._buffers.append(buffer)
        return self

    def collect(self, *reacts: RClass) -> None:
        """Mark top-level instances as live so they emit ``ROOT`` deltas.

        This is the entry point for adding instances to the reactive tree.
        Uses ``reactive_live(root=True)`` so clients fire
        ``LifecycleEvent.CREATE`` callbacks (e.g. ``on_create`` handlers).

        Args:
            *reacts: One or more ``RClass`` instances to collect.
        """
        for react in reacts:
            react.reactive_live(root=True)

    def create_router(self, name: str) -> ReactRouter:
        """Create a new router in the server's context.

        Args:
            name: A unique name for the router.

        Returns:
            A new ``ReactRouter`` bound to the server's context.
        """
        return self._context.create_router(name)

    def include_type(self, *multi_cls: type[RClass]) -> Self:
        """Register one or more ``RClass`` types with the server's context.

        Args:
            *multi_cls: One or more ``RClass`` subclasses to register.

        Returns:
            self for method chaining.
        """
        self._context.include_type(*multi_cls)
        return self

    async def wait_stop(self) -> None:
        """Cancel all batch tasks and wait for them to finish.

        Call this before shutting down to ensure graceful cleanup.
        """
        for task in self._tasks:
            task.cancel()
            await task

    async def serve(
        self,
        task_loop: Optional[asyncio.AbstractEventLoop] = None,
    ) -> AsyncGenerator[bytes, None]:
        """Start serving serialized ``MultiDelta`` packets as an async generator.

        Creates batch flush tasks on *task_loop* and yields packets
        indefinitely from the internal queue. Suitable for use with
        WebSocket or SSE endpoints.

        Args:
            task_loop: The event loop to create batch tasks on. Defaults to
                the currently running loop.

        Yields:
            Serialized ``MultiDelta`` bytes.
        """
        if task_loop is None:
            task_loop = asyncio.get_event_loop()
        self._create_tasks(task_loop)
        while True:
            yield await self._queue.get()
            self._queue.task_done()
