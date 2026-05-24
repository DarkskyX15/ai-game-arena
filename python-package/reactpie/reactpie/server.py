
import logging
import asyncio
from typing import Self, AsyncGenerator, Optional

from reactpie import (
    ReactRouter, ReactiveDelta, MultiDelta, RClass, ReactContext, default_context
)


logger = logging.getLogger(__name__)


class ReactServer:
    _tasks: list[asyncio.Task[None]]
    _routers: list[ReactRouter]
    _queue: asyncio.Queue[bytes]
    _buffers: list[list[ReactiveDelta]]

    MAX_PACKET_BYTES: int = 65536

    def __init__(self, context: Optional[ReactContext] = default_context):
        self._context = context or ReactContext()
        self._context.is_client = False
        self._queue = asyncio.Queue()
        self._tasks = []
        self._routers = []
        self._buffers = []

    def _instant_task(self, delta: ReactiveDelta) -> None:
        packet = MultiDelta([delta]).serialize()
        self._queue.put_nowait(packet)

    async def _batch_task(
        self,
        name: str,
        interval: float,
        buffer: list[ReactiveDelta],
    ) -> None:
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
        self._routers.extend(routers)
        for router in routers:
            if router._is_instant:
                router.set_callback(self._instant_task)
            else:
                buffer = []
                router.set_callback(lambda delta: buffer.append(delta))
                self._buffers.append(buffer)
        return self

    def collect(self, *reacts: RClass) -> None:
        for react in reacts:
            react.reactive_live()

    def create_router(self, name: str) -> ReactRouter:
        return self._context.create_router(name)

    def include_type(self, *multi_cls: type[RClass]) -> Self:
        self._context.include_type(*multi_cls)
        return self

    async def wait_stop(self) -> None:
        for task in self._tasks:
            task.cancel()
            await task

    async def serve(
        self,
        task_loop: Optional[asyncio.AbstractEventLoop] = None,
    ) -> AsyncGenerator[bytes, None]:
        if task_loop is None:
            task_loop = asyncio.get_event_loop()
        self._create_tasks(task_loop)
        while True:
            yield await self._queue.get()
            self._queue.task_done()
