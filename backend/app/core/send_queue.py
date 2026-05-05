"""
WebSocket 发送队列

为单个 WebSocket 连接提供协程安全的串行发送通道。
所有发送方通过同步方法 enqueue() 入队（内部使用 put_nowait），
由独立协程 _send_loop() 消费发送。
"""

import asyncio
import logging
from typing import Dict, Any, Optional

from fastapi import WebSocket

logger = logging.getLogger(__name__)

MAX_QUEUE_SIZE = 256


class SendQueue:
    """
    WebSocket 发送队列

    职责：
    1. 维护一个 asyncio.Queue，所有发送方将消息入队
    2. 独立的 _send_loop() 协程串行消费队列中的消息
    3. 保证消息按入队顺序依次发送到 WebSocket

    入队采用同步方法 put_nowait()：
    - 无 await 点，调用时不会 yield 到事件循环
    - 多协程并发调用时，入队顺序严格等于 Python 执行顺序
    - 队列满时抛出 asyncio.QueueFull，由 enqueue() 捕获并丢弃消息

    生命周期：
    - start(): 启动消费者协程
    - stop(): 优雅停止，等待队列清空后关闭
    - stop_immediate(): 立即停止，不等待队列清空

    使用示例:
        queue = SendQueue(websocket)
        await queue.start()

        queue.enqueue({"type": "state_full", ...})

        await queue.stop()
    """

    def __init__(self, websocket: WebSocket, max_size: int = MAX_QUEUE_SIZE):
        """
        初始化发送队列

        Args:
            websocket: FastAPI WebSocket 连接（仅用于发送）
            max_size: 队列最大容量
        """
        self._websocket = websocket
        self._queue: asyncio.Queue[Dict[str, Any]] = asyncio.Queue(maxsize=max_size)
        self._send_task: Optional[asyncio.Task] = None
        self._is_running = False
        self._dropped_count: int = 0

    async def start(self) -> None:
        """启动消费者协程"""
        if self._is_running:
            return
        self._is_running = True
        self._send_task = asyncio.create_task(self._send_loop())
        logger.debug("SendQueue started")

    async def stop(self) -> None:
        """
        优雅停止：等待队列中已有消息全部发送完毕后关闭

        步骤：
        1. 设置 _is_running=False，阻止新消息入队
        2. 等待队列清空（已入队的消息全部发送）
        3. 放入哨兵 None 通知消费者退出
        4. 等待消费者协程结束
        """
        if not self._is_running:
            return
        self._is_running = False

        try:
            await asyncio.wait_for(self._queue.join(), timeout=5.0)
        except asyncio.TimeoutError:
            logger.warning("SendQueue stop timed out waiting for queue to drain")

        try:
            self._queue.put_nowait(None)
        except asyncio.QueueFull:
            logger.warning("SendQueue stop: queue full, cannot insert sentinel")

        if self._send_task:
            try:
                await self._send_task
            except asyncio.CancelledError:
                pass
            self._send_task = None

        if self._dropped_count > 0:
            logger.warning("SendQueue stopped: %d messages were dropped during lifetime", self._dropped_count)
        logger.debug("SendQueue stopped")

    async def stop_immediate(self) -> None:
        """
        立即停止：取消消费者协程，丢弃队列中未发送的消息

        适用于连接异常断开场景。
        """
        if not self._is_running:
            return
        self._is_running = False

        if self._send_task and not self._send_task.done():
            self._send_task.cancel()
            try:
                await self._send_task
            except asyncio.CancelledError:
                pass
            self._send_task = None

        if self._dropped_count > 0:
            logger.warning("SendQueue stopped immediately: %d messages were dropped during lifetime", self._dropped_count)
        logger.debug("SendQueue stopped immediately")

    def enqueue(self, message: Dict[str, Any]) -> bool:
        """
        将消息放入发送队列（同步方法，无 await）

        使用 put_nowait() 确保原子性入队：
        - 队列未满时立即插入，无 yield 点
        - 队列满时抛出 QueueFull，捕获后丢弃消息

        Args:
            message: 要发送的消息字典

        Returns:
            bool: True 表示入队成功，False 表示消息被丢弃
        """
        if not self._is_running:
            logger.warning("SendQueue not running, message dropped: %s", message.get("type"))
            return False

        try:
            self._queue.put_nowait(message)
            return True
        except asyncio.QueueFull:
            self._dropped_count += 1
            logger.warning(
                "SendQueue full (%d/%d), message dropped: %s (total dropped: %d)",
                self._queue.qsize(), self._queue.maxsize,
                message.get("type"), self._dropped_count
            )
            return False

    @property
    def is_running(self) -> bool:
        return self._is_running

    @property
    def queue_size(self) -> int:
        return self._queue.qsize()

    @property
    def dropped_count(self) -> int:
        return self._dropped_count

    async def _send_loop(self) -> None:
        """
        消息发送循环

        持续从队列中取消息并通过 WebSocket 发送。
        遇到哨兵值 None 时退出循环。
        发送失败时记录错误并继续（不退出，因为可能是临时网络波动）。
        """
        logger.debug("SendQueue _send_loop started")

        while self._is_running:
            try:
                message = await self._queue.get()

                if message is None:
                    self._queue.task_done()
                    break

                try:
                    await self._websocket.send_json(message)
                except Exception as e:
                    logger.error("SendQueue send failed: %s", e)

                self._queue.task_done()

            except asyncio.CancelledError:
                logger.debug("SendQueue _send_loop cancelled")
                break
            except Exception as e:
                logger.error("SendQueue _send_loop error: %s", e)

        logger.debug("SendQueue _send_loop ended")
