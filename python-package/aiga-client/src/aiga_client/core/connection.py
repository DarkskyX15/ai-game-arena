"""
WebSocket 连接模块

管理 WebSocket 连接生命周期、心跳和消息收发
"""

import json
import time
import asyncio
import logging
import websockets
from typing import Optional, Dict, Any, Callable, Awaitable
from websockets.exceptions import ConnectionClosed, InvalidStatusCode

from aiga_client.exceptions import ConnectionError, AuthenticationError

logger = logging.getLogger(__name__)


class Connection:
    """
    WebSocket 连接管理器

    职责：
    - 建立和维护 WebSocket 连接
    - 处理心跳（ping/pong）
    - 消息收发
    - 自动重连
    """

    def __init__(
        self,
        ws_url: str,
        api_key: str,
        game_id: str,
        nickname: Optional[str] = None,
        heartbeat_interval: float = 30.0,
        heartbeat_timeout: float = 10.0,
        auto_reconnect: bool = True,
        max_reconnect_attempts: int = 5
    ):
        self.ws_url = ws_url
        self.api_key = api_key
        self.game_id = game_id
        self.nickname = nickname
        self.heartbeat_interval = heartbeat_interval
        self.heartbeat_timeout = heartbeat_timeout
        self.auto_reconnect = auto_reconnect
        self.max_reconnect_attempts = max_reconnect_attempts

        self._websocket: Optional[websockets.WebSocketClientProtocol] = None
        self._connected = False
        self._closed = False
        self._reconnect_count = 0

        # 心跳任务
        self._heartbeat_task: Optional[asyncio.Task] = None
        self._last_pong_time: Optional[float] = None
        self._last_ping_timestamp: Optional[float] = None
        self._latency: float = 0.0



    async def connect(self) -> None:
        """
        建立 WebSocket 连接

        Raises:
            ConnectionError: 连接失败
            AuthenticationError: 认证失败
        """
        if self._connected:
            logger.warning("Already connected")
            return

        try:
            # 构建 URL
            ws_url = self._build_url()

            # 构建 subprotocols
            # 格式: apikey-<api_key>，与后端 _extract_api_key 函数匹配
            subprotocols = [f"apikey-{self.api_key}"]

            logger.info(f"Connecting to {ws_url}")

            # 建立连接
            self._websocket = await websockets.connect(
                ws_url,
                subprotocols=subprotocols,
                ping_interval=None  # 我们手动处理心跳
            )

            self._connected = True
            self._closed = False
            self._reconnect_count = 0

            # 启动心跳
            self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())

            logger.info("WebSocket connected")

        except InvalidStatusCode as e:
            if e.status_code == 401:
                raise AuthenticationError("Invalid API key")
            elif e.status_code == 404:
                raise ConnectionError(f"Game not found: {self.game_id}")
            else:
                raise ConnectionError(f"Connection failed: HTTP {e.status_code}")
        except Exception as e:
            raise ConnectionError(f"Connection failed: {e}")

    def _build_url(self) -> str:
        """构建 WebSocket URL"""
        # 使用传入的 ws_url 作为基础
        url = self.ws_url.rstrip('/')

        # 构建路径
        path = f"/ws/agent/{self.game_id}"

        # 添加查询参数
        params = []
        if self.nickname:
            params.append(f"nickname={self.nickname}")

        url = f"{url}{path}"
        if params:
            url += "?" + "&".join(params)

        return url

    async def disconnect(self) -> None:
        """断开连接"""
        self._closed = True

        # 取消心跳任务
        if self._heartbeat_task:
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass
            self._heartbeat_task = None

        # 关闭 WebSocket
        if self._websocket:
            try:
                await self._websocket.close()
            except Exception as e:
                logger.warning(f"Error closing websocket: {e}")
            self._websocket = None

        self._connected = False
        logger.info("WebSocket disconnected")

    async def send(self, message: Dict[str, Any]) -> None:
        """
        发送消息

        Args:
            message: 消息字典
        """
        if not self._connected or not self._websocket:
            raise ConnectionError("Not connected")

        try:
            message_json = json.dumps(message)
            await self._websocket.send(message_json)
            logger.debug(f"Sent message: {message.get('type')}")
        except ConnectionClosed:
            self._connected = False
            raise ConnectionError("Connection closed")

    async def receive(self) -> Dict[str, Any]:
        """
        接收消息

        Returns:
            消息字典
        """
        if not self._connected or not self._websocket:
            raise ConnectionError("Not connected")

        try:
            message_json = await self._websocket.recv()
            message = json.loads(message_json)
            logger.debug(f"Received message: {message.get('type')}")
            return message
        except ConnectionClosed:
            self._connected = False
            raise ConnectionError("Connection closed")

    async def _heartbeat_loop(self) -> None:
        """心跳循环"""
        self._last_pong_time = asyncio.get_event_loop().time()

        while self._connected and not self._closed:
            try:
                # 发送 ping
                self._last_ping_timestamp = time.time()
                await self.send({"type": "ping", "payload": {"timestamp": self._last_ping_timestamp}})
                logger.debug("Sent ping")

                # 等待下一次心跳
                await asyncio.sleep(self.heartbeat_interval)

                # 检查是否收到 pong
                current_time = asyncio.get_event_loop().time()
                if self._last_pong_time and \
                   current_time - self._last_pong_time > self.heartbeat_interval + self.heartbeat_timeout:
                    logger.warning("Heartbeat timeout")
                    self._connected = False
                    break

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.warning(f"Heartbeat error: {e}")
                break

    def update_pong_time(self, ping_timestamp: Optional[float] = None) -> None:
        """更新 pong 接收时间并计算延迟

        Args:
            ping_timestamp: ping 发送时的时间戳，用于计算延迟
        """
        current_time = asyncio.get_event_loop().time()
        self._last_pong_time = current_time

        # 计算延迟
        if ping_timestamp is not None:
            self._latency = (current_time - ping_timestamp) * 1000  # 转换为毫秒
        elif self._last_ping_timestamp is not None:
            self._latency = (current_time - self._last_ping_timestamp) * 1000

    @property
    def latency(self) -> float:
        """获取当前延迟（毫秒）"""
        return self._latency

    @property
    def is_connected(self) -> bool:
        """是否已连接"""
        return self._connected

    @property
    def is_closed(self) -> bool:
        """是否已关闭"""
        return self._closed
