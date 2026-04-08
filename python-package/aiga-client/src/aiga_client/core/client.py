"""
Agent Client Core 模块

主客户端类，实现双总线架构：
- 服务器总线：处理 WS 消息，与 Renderer 交互
- 客户端总线：Renderer 向用户程序发布事件
"""

import asyncio
from typing import Dict, Any, Optional, Callable, Awaitable, TYPE_CHECKING
import logging

from aiga_client.core.connection import Connection
from aiga_client.core.state_manager import StateManager
from aiga_client.core.event_bus import EventBus
from aiga_client.core.renderer_loader import RendererLoader
from aiga_client.exceptions import ConnectionError

if TYPE_CHECKING:
    from aiga_client.renderer.base import RendererBase

logger = logging.getLogger(__name__)


class AgentClientCore:
    """
    Agent 客户端核心类

    职责：
    1. 管理 WebSocket 连接生命周期
    2. 维护游戏状态同步（JSON Patch）
    3. 管理双总线架构：
       - 服务器总线：Core <-> Renderer（处理 WS 消息）
       - 客户端总线：Renderer -> 用户程序（事件通知）
    4. 协调用户程序、Renderer 和服务器之间的消息流

    设计原则：
    - 不感知游戏逻辑（由 Renderer 处理）
    - 用户程序通过客户端总线接收事件
    - 用户程序通过 send_event 发送事件（经 Renderer 预处理）
    """

    def __init__(
        self,
        ws_url: str,
        http_url: str,
        api_key: str,
        game_id: str,
        nickname: Optional[str] = None,
    ):
        self.ws_url = ws_url
        self.http_url = http_url
        self.api_key = api_key
        self.game_id = game_id
        self.nickname = nickname

        # 连接信息（从服务器获取）
        self._player_id: Optional[str] = None
        self._game_type: Optional[str] = None

        # 子组件
        self._connection: Optional[Connection] = None
        self._state_manager = StateManager()
        self._renderer_loader = RendererLoader(http_url)

        # 双总线架构
        self._client_event_bus = EventBus()  # 客户端总线：Renderer -> 用户程序
        self._renderer: Optional["RendererBase"] = None

        # 消息处理任务
        self._message_task: Optional[asyncio.Task] = None
        self._running = False

    async def connect(self) -> None:
        """
        建立 WebSocket 连接并初始化 Renderer

        流程：
        1. 建立 WebSocket 连接
        2. 等待 authenticated 消息获取 player_id
        3. 加载并初始化 Renderer（如果 game_type 可用）
        4. 注入服务器总线处理函数
        """
        if self._running:
            logger.warning("Already connected")
            return

        # 创建连接
        self._connection = Connection(
            ws_url=self.ws_url,
            api_key=self.api_key,
            game_id=self.game_id,
            nickname=self.nickname
        )

        # 建立连接
        await self._connection.connect()

        # 启动消息处理循环
        self._running = True
        self._message_task = asyncio.create_task(self._message_loop())

        # 等待 authenticated 消息（最多等待 5 秒）
        try:
            await asyncio.wait_for(self._wait_for_authenticated(), timeout=5.0)
        except asyncio.TimeoutError:
            await self.disconnect()
            raise ConnectionError("Timeout waiting for connected message")

        # 加载并初始化 Renderer
        if self._game_type:
            try:
                self._renderer = await self._renderer_loader.load_renderer(
                    self._game_type, self
                )

                # 注入服务器总线处理函数
                self._renderer.set_server_bus_handlers(
                    emit_client_event=self._emit_client_event,
                    send_game_event=self._send_game_event
                )

                # 初始化 Renderer
                await self._renderer.initialize()

                logger.info(f"Renderer initialized for game type: {self._game_type}")
            except Exception as e:
                logger.exception(f"Failed to load renderer: {e}")
                await self.disconnect()
                raise ConnectionError(f"Failed to load renderer: {e}")
        else:
            logger.warning("game_type not available, skipping renderer initialization. "
                          "Renderer will not be loaded.")

        logger.info(f"Connected as player {self._player_id}, game type: {self._game_type}")

    async def _wait_for_authenticated(self) -> None:
        """等待 authenticated 消息"""
        while self._player_id is None and self._running:
            await asyncio.sleep(0.1)

    async def disconnect(self) -> None:
        """断开连接"""
        self._running = False

        # 取消消息处理任务
        if self._message_task:
            self._message_task.cancel()
            try:
                await self._message_task
            except asyncio.CancelledError:
                pass
            self._message_task = None

        # 清理 Renderer
        if self._renderer:
            try:
                await self._renderer.cleanup()
            except Exception as e:
                logger.warning(f"Error cleaning up renderer: {e}")
            self._renderer = None

        # 断开连接
        if self._connection:
            await self._connection.disconnect()
            self._connection = None

        # 清理 RendererLoader
        await self._renderer_loader.close()

        # 清理状态
        self._state_manager.reset()
        self._client_event_bus.clear()
        self._player_id = None
        self._game_type = None

        logger.info("Disconnected")

    async def _message_loop(self) -> None:
        """消息处理循环"""
        while self._running and self._connection and self._connection.is_connected:
            try:
                message = await self._connection.receive()
                await self._handle_message(message)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.exception(f"Error handling message: {e}")
                if not self._connection.is_connected:
                    break

    async def _handle_message(self, message: Dict[str, Any]) -> None:
        """
        处理接收到的消息

        根据消息类型分发到相应的处理逻辑：
        - system_event: 处理系统事件（如 authenticated）
        - state_full/state_delta: 更新状态并通知 Renderer
        - game_event: 转发给 Renderer
        - validation_request: 响应状态校验
        - pong: 更新心跳时间
        - error: 记录错误
        """
        msg_type = message.get("type")
        payload = message.get("payload", {})

        if msg_type == "system_event":
            # 系统事件
            event_type = payload.get("event_type")
            data = payload.get("data", {})
            logger.debug(f"System event: {event_type}, data={data}")

            # 处理 authenticated 事件获取 player_id 和 game_type
            if event_type == "authenticated":
                self._player_id = data.get("player_id")
                self._game_type = data.get("game_type")
                logger.info(f"Received authenticated: player_id={self._player_id}, game_type={self._game_type}")

        elif msg_type == "state_full":
            # 全量状态
            state = payload.get("state")
            version = payload.get("version", 0)
            if state is not None:
                self._state_manager.apply_full_state(state, version)
                logger.debug(f"Applied full state, version={version}")
                # 通知 Renderer
                if self._renderer:
                    try:
                        await self._renderer.on_state_update(True, state, version)
                    except Exception as e:
                        logger.exception(f"Error in renderer.on_state_update: {e}")

        elif msg_type == "state_delta":
            # 增量状态
            patch = payload.get("patch", [])
            version = payload.get("version", 0)
            try:
                self._state_manager.apply_patch(patch, version)
                logger.debug(f"Applied state delta, version={version}")
                # 通知 Renderer
                if self._renderer:
                    try:
                        await self._renderer.on_state_update(
                            False, self._state_manager.state or {}, version
                        )
                    except Exception as e:
                        logger.exception(f"Error in renderer.on_state_update: {e}")
            except Exception as e:
                logger.exception(f"Failed to apply state delta: {e}")
                # 请求全量状态
                await self._request_full_state()

        elif msg_type == "game_event":
            # 游戏事件 - 转发给 Renderer
            event_type = payload.get("event_type")
            data = payload.get("data", {})
            if event_type and self._renderer:
                try:
                    await self._renderer.on_game_event(event_type, data)
                except Exception as e:
                    logger.exception(f"Error in renderer.on_game_event: {e}")

        elif msg_type == "validation_request":
            # 状态校验请求
            state_hash = payload.get("state_hash")
            actual_hash = self._state_manager.calculate_hash()
            await self._send_validation_response(actual_hash, self._state_manager.version)

        elif msg_type == "pong":
            # 心跳响应
            if self._connection:
                ping_timestamp = payload.get("ping_timestamp")
                self._connection.update_pong_time(ping_timestamp)

        elif msg_type == "error":
            # 错误消息
            error_code = payload.get("code")
            error_message = payload.get("message")
            logger.error(f"Server error: {error_code} - {error_message}")
            # 可选：通过客户端总线通知用户程序
            # self._emit_client_event("server_error", {"code": error_code, "message": error_message})

        else:
            logger.warning(f"Unknown message type: {msg_type}")

    async def _request_full_state(self) -> None:
        """请求全量状态"""
        if self._connection:
            await self._connection.send({
                "type": "state_request",
                "payload": {}
            })
            logger.debug("Requested full state")

    async def _send_validation_response(self, hash_value: str, version: int) -> None:
        """发送状态校验响应"""
        if self._connection:
            await self._connection.send({
                "type": "validation_response",
                "payload": {
                    "hash": hash_value,
                    "version": version
                }
            })
            logger.debug(f"Sent validation response: hash={hash_value[:8]}, version={version}")

    # ========== 客户端总线 API（供用户程序使用） ==========

    def add_event_listener(
        self,
        event_type: str,
        callback: Callable[[Dict[str, Any]], Awaitable[None]]
    ) -> str:
        """
        在客户端总线注册事件监听器

        用户程序通过此方法接收 Renderer 发布的事件

        Args:
            event_type: 事件类型，如 "action_required", "game_over"
            callback: 异步回调函数，接收 event_data

        Returns:
            listener_id: 监听器唯一标识，用于移除
        """
        return self._client_event_bus.add_listener(event_type, callback)

    def remove_event_listener(self, listener_id: str) -> bool:
        """移除客户端总线的事件监听器"""
        return self._client_event_bus.remove_listener(listener_id)

    def on(self, event_type: str):
        """
        装饰器语法糖，用于注册事件监听器

        使用示例：
            @client.on("state_update")
            def on_state(data):
                print(f"状态更新: {data}")

            @client.on("action_request")
            async def on_action(data):
                await process_action(data)

        Args:
            event_type: 事件类型

        Returns:
            装饰器函数
        """
        def decorator(callback: Callable[[Dict[str, Any]], Awaitable[None]]):
            self.add_event_listener(event_type, callback)
            return callback
        return decorator

    async def _emit_client_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """
        向客户端总线发布事件

        此方法注入到 Renderer，供其调用

        Args:
            event_type: 事件类型
            data: 事件数据
        """
        await self._client_event_bus.emit(event_type, data)

    # ========== 服务器总线 API（内部使用） ==========

    async def _send_game_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """
        向服务器发送 game_event

        此方法注入到 Renderer，供其调用

        Args:
            event_type: 事件类型
            data: 事件数据
        """
        if not self._connection or not self._connection.is_connected:
            raise ConnectionError("Not connected")

        await self._connection.send({
            "type": "game_event",
            "payload": {
                "event_type": event_type,
                "data": data
            }
        })
        logger.debug(f"Sent game_event: {event_type}")

    # ========== 用户程序 API ==========

    async def send_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """
        用户程序发送事件到服务器

        流程：
        1. 用户程序调用此方法
        2. Core 转发给 Renderer.handle_client_event
        3. Renderer 预处理并决定是否发送到服务器
        4. Renderer 调用注入的 _send_game_event 发送

        Args:
            event_type: 事件类型
            data: 事件数据

        Raises:
            RuntimeError: Renderer 未初始化
            ConnectionError: 未连接
        """
        if not self._renderer:
            raise RuntimeError("Renderer not initialized")

        try:
            await self._renderer.handle_client_event(event_type, data)
        except Exception as e:
            logger.exception(f"Error in renderer.handle_client_event: {e}")
            raise

    # ========== 属性访问 ==========

    @property
    def state(self) -> Optional[Dict[str, Any]]:
        """获取当前游戏状态"""
        return self._state_manager.state

    @property
    def state_version(self) -> int:
        """获取状态版本号"""
        return self._state_manager.version

    @property
    def game_type(self) -> Optional[str]:
        """获取游戏类型（从服务器获取）"""
        return self._game_type

    @property
    def player_id(self) -> Optional[str]:
        """获取玩家 ID"""
        return self._player_id

    @property
    def is_connected(self) -> bool:
        """是否已连接"""
        return self._running and self._connection is not None and self._connection.is_connected

    @property
    def renderer(self) -> Optional["RendererBase"]:
        """获取 Renderer 实例（供高级用户直接访问）"""
        return self._renderer

    @property
    def latency(self) -> float:
        """获取当前网络延迟（毫秒）

        通过心跳 pong 响应计算，返回最近一次测量的延迟值。
        如果未连接或尚未收到 pong，返回 0.0。

        Returns:
            延迟值（毫秒）
        """
        if self._connection is None:
            return 0.0
        return self._connection.latency
