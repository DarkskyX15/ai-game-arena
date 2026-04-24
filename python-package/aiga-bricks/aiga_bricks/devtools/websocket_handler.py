"""
WebSocket 连接管理器

处理 DevTool 客户端的 WebSocket 连接和消息路由
"""

import json
import logging
from collections import defaultdict
from typing import Any, Dict, Optional, Callable, Awaitable, List

from fastapi import WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)

# 事件处理器类型
EventHandler = Callable[[Dict[str, Any]], Awaitable[Any]]


class WebSocketHandler:
    """
    WebSocket 连接处理器

    职责：
    1. 管理单个 WebSocket 连接
    2. 接收 DevTool 消息并通过事件监听机制分发给注册处理器
    3. 发送状态/事件消息给 DevTool

    设计特点：
    - 单连接场景，只接受一个 DevTool 客户端
    - 无身份验证（本地开发环境）
    - 消息格式与后端 AIGA 协议保持一致
    - 使用发布-订阅模式解耦消息处理
    """

    def __init__(self):
        """
        初始化 WebSocketHandler

        无外部依赖，其他组件通过 add_event_listener 注册事件处理器
        """
        self._websocket: Optional[WebSocket] = None
        self._is_connected = False

        # 事件监听器: event_type -> List[handler]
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
                    await self.send_error("INVALID_MESSAGE", "Invalid JSON format")
                except Exception:
                    break  # 发送失败则断开
            except Exception as e:
                logger.exception(f"Error handling message: {e}")
                try:
                    await self.send_error("INTERNAL_ERROR", str(e))
                except Exception:
                    break  # 发送失败则断开

    async def _handle_message(self, message: Dict[str, Any]) -> None:
        """
        路由消息到注册的监听器

        Args:
            message: 解析后的消息字典
        """
        msg_type = message.get("type")
        payload = message.get("payload", {})

        # 触发所有注册的监听器
        listeners = self._event_listeners.get(msg_type or "", [])
        if not listeners:
            logger.warning(f"No handler registered for message type: {msg_type}")
            await self.send_error("UNKNOWN_MESSAGE_TYPE", f"Unknown type: {msg_type}")
            return

        for handler in listeners:
            try:
                await handler(payload)
            except Exception as e:
                logger.exception(f"Error in event handler for '{msg_type}': {e}")

    # ========== 消息发送 ==========

    async def send_message(self, message: Dict[str, Any]) -> None:
        """
        发送消息给 DevTool

        Args:
            message: 消息字典
        """
        if not self._is_connected or not self._websocket:
            logger.warning("Cannot send message: WebSocket not connected")
            return

        try:
            await self._websocket.send_json(message)
        except Exception as e:
            logger.exception(f"Failed to send message: {e}")

    async def send_error(self, code: str, message: str) -> None:
        """
        发送错误消息

        Args:
            code: 错误码
            message: 错误信息
        """
        await self.send_message({
            "type": "error",
            "payload": {
                "code": code,
                "message": message
            }
        })
