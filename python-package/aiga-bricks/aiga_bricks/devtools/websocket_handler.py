"""
WebSocket 连接管理器

处理 DevTool 客户端的 WebSocket 连接和消息路由

v3.0: 引入内联发送队列（asyncio.Queue + put_nowait），保证消息顺序。
"""

import asyncio
import json
import logging
from collections import defaultdict
from typing import Any, Dict, Optional, Callable, Awaitable, List

from fastapi import WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)

EventHandler = Callable[[Dict[str, Any]], Awaitable[Any]]

MAX_QUEUE_SIZE = 256


class WebSocketHandler:
    """
    WebSocket 连接处理器

    职责：
    1. 管理单个 WebSocket 连接
    2. 接收 DevTool 消息并通过事件监听机制分发给注册处理器
    3. 发送状态/事件消息给 DevTool

    v3.0 新增：
    - 内联 asyncio.Queue 发送队列
    - send_message() / send_error() 改为同步方法（put_nowait 无 yield）
    - 独立 _send_loop() 消费者协程串行发送

    设计特点：
    - 单连接场景，只接受一个 DevTool 客户端
    - 无身份验证（本地开发环境）
    - 消息格式与后端 AIGA 协议保持一致
    - 使用发布-订阅模式解耦消息处理
    """

    def __init__(self):
        self._websocket: Optional[WebSocket] = None
        self._is_connected = False

        self._send_queue: asyncio.Queue[Optional[Dict[str, Any]]] = asyncio.Queue(
            maxsize=MAX_QUEUE_SIZE
        )
        self._send_task: Optional[asyncio.Task] = None
        self._dropped_count: int = 0

        self._event_listeners: Dict[str, List[EventHandler]] = defaultdict(list)

        logger.debug("WebSocketHandler initialized")

    @property
    def is_connected(self) -> bool:
        """检查是否已连接"""
        return self._is_connected and self._websocket is not None

    def add_event_listener(self, event_type: str, handler: EventHandler) -> None:
        """
        注册事件监听器

        Args:
            event_type: 事件类型（如 "game_start", "game_event"）
            handler: 事件处理器，接收 payload 字典
        """
        if handler not in self._event_listeners[event_type]:
            self._event_listeners[event_type].append(handler)
            logger.debug(f"Event listener registered for '{event_type}'")

    def remove_event_listener(self, event_type: str, handler: EventHandler) -> None:
        """
        移除事件监听器

        Args:
            event_type: 事件类型
            handler: 要移除的处理器
        """
        if event_type in self._event_listeners:
            try:
                self._event_listeners[event_type].remove(handler)
                logger.debug(f"Event listener removed for '{event_type}'")
            except ValueError:
                pass

    async def handle_connection(self, websocket: WebSocket) -> None:
        """
        处理 WebSocket 连接生命周期

        Args:
            websocket: FastAPI WebSocket 对象
        """
        if self._is_connected:
            logger.warning("Another DevTool client tried to connect, rejecting")
            await websocket.close(code=1008, reason="Only one client allowed")
            return

        self._websocket = websocket
        self._is_connected = True

        self._send_task = asyncio.create_task(self._send_loop())

        await websocket.accept()
        logger.info("DevTool WebSocket connected")

        try:
            await self._receive_loop()
        except WebSocketDisconnect:
            logger.info("DevTool WebSocket disconnected")
        except Exception as e:
            logger.exception(f"WebSocket error: {e}")
        finally:
            self._is_connected = False

            if self._send_task and not self._send_task.done():
                self._send_task.cancel()
                try:
                    await self._send_task
                except asyncio.CancelledError:
                    pass
                self._send_task = None

            if self._dropped_count > 0:
                logger.warning("WebSocketHandler: %d messages dropped during lifetime", self._dropped_count)
            self._websocket = None

    async def _receive_loop(self) -> None:
        """接收消息循环"""
        while self._is_connected and self._websocket:
            try:
                data = await self._websocket.receive_text()
                message = json.loads(data)
                await self._handle_message(message)
            except WebSocketDisconnect:
                logger.info("WebSocket disconnected in receive loop")
                break
            except json.JSONDecodeError as e:
                logger.error(f"Invalid JSON received: {e}")
                try:
                    self.send_error("INVALID_MESSAGE", "Invalid JSON format")
                except Exception:
                    break
            except Exception as e:
                logger.exception(f"Error handling message: {e}")
                try:
                    self.send_error("INTERNAL_ERROR", str(e))
                except Exception:
                    break

    async def _handle_message(self, message: Dict[str, Any]) -> None:
        """
        路由消息到注册的监听器

        Args:
            message: 解析后的消息字典
        """
        msg_type = message.get("type")
        payload = message.get("payload", {})

        listeners = self._event_listeners.get(msg_type or "", [])
        if not listeners:
            logger.warning(f"No handler registered for message type: {msg_type}")
            self.send_error("UNKNOWN_MESSAGE_TYPE", f"Unknown type: {msg_type}")
            return

        for handler in listeners:
            try:
                await handler(payload)
            except Exception as e:
                logger.exception(f"Error in event handler for '{msg_type}': {e}")

    def send_message(self, message: Dict[str, Any]) -> None:
        """
        发送消息给 DevTool（同步入队，put_nowait 无 yield）

        Args:
            message: 消息字典
        """
        if not self._is_connected or not self._websocket:
            logger.warning("Cannot send message: WebSocket not connected")
            return
        try:
            self._send_queue.put_nowait(message)
        except asyncio.QueueFull:
            self._dropped_count += 1
            logger.warning(
                "Send queue full (%d/%d), message dropped: %s (total dropped: %d)",
                self._send_queue.qsize(), self._send_queue.maxsize,
                message.get("type"), self._dropped_count
            )

    def send_error(self, code: str, message: str) -> None:
        """
        发送错误消息（同步入队）

        Args:
            code: 错误码
            message: 错误信息
        """
        self.send_message({
            "type": "error",
            "payload": {
                "code": code,
                "message": message
            }
        })

    async def _send_loop(self) -> None:
        """消息发送循环（消费者）"""
        logger.debug("WebSocketHandler _send_loop started")
        while self._is_connected:
            try:
                message = await self._send_queue.get()
                if message is None:
                    self._send_queue.task_done()
                    break
                if self._websocket:
                    await self._websocket.send_json(message)
                self._send_queue.task_done()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.exception(f"_send_loop error: {e}")
        logger.debug("WebSocketHandler _send_loop ended")
