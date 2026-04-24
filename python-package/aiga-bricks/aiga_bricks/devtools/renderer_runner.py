"""
Renderer 运行器

负责加载和运行游戏模块的 Renderer
"""

import logging
from dataclasses import dataclass
from typing import Any, Dict, Optional, Type, TYPE_CHECKING

from aiga_bricks import RendererBase

if TYPE_CHECKING:
    from .server_runner import ServerRunner
    from .websocket_handler import WebSocketHandler

logger = logging.getLogger(__name__)


class RendererCore:
    """
    模拟 aiga_client 中的 Core

    为单个 Renderer 提供 CoreProtocol 实现
    """

    def __init__(
        self,
        player_id: str,
        game_type: str,
        server_runner: "ServerRunner"
    ):
        """
        初始化 RendererCore

        Args:
            player_id: 关联的玩家ID
            game_type: 游戏类型
            server_runner: ServerRunner 实例
        """
        self._player_id = player_id
        self._game_type = game_type
        self._server_runner = server_runner

    @property
    def state(self) -> Optional[Dict[str, Any]]:
        """从 ServerRunner 获取当前状态"""
        return self._server_runner.get_state()

    @property
    def player_id(self) -> str:
        """返回关联的玩家ID"""
        return self._player_id

    @property
    def game_type(self) -> str:
        """返回游戏类型"""
        return self._game_type


@dataclass
class RendererInstance:
    """
    Renderer 实例包装器

    保存 Renderer 实例及其关联的 player_id
    """
    player_id: str                    # 关联的玩家ID
    renderer: RendererBase            # Renderer 实例
    core: RendererCore                # 模拟的 Core 对象


class RendererRunner:
    """
    Renderer 运行器

    职责：
    1. 加载和实例化 Renderer 类
    2. 管理多个 Renderer 实例（player_id -> Renderer）
    3. 将 WebSocket 消息路由到对应的 Renderer
    4. 将 Renderer 事件发送到 WebSocket

    与 aiga_client Core 的区别：
    - 不管理 WebSocket 连接（由 WebSocketHandler 管理）
    - 支持多个 Renderer（每个 Player 一个）
    - 简化状态管理（直接从 ServerRunner 获取）
    """

    def __init__(
        self,
        renderer_class: Type[RendererBase],
        game_type: str,
        ws_handler: "WebSocketHandler",
        server_runner: Optional["ServerRunner"] = None
    ):
        """
        初始化 RendererRunner

        Args:
            renderer_class: RendererBase 子类
            game_type: 游戏类型
            ws_handler: WebSocketHandler 实例（用于发送消息）
            server_runner: ServerRunner 实例（用于获取状态），可选，可延迟设置
        """
        self._renderer_class = renderer_class
        self._game_type = game_type
        self._ws_handler = ws_handler
        self._server_runner = server_runner

        # player_id -> RendererInstance
        self._renderers: Dict[str, RendererInstance] = {}

        logger.debug("RendererRunner initialized")

    def set_server_runner(self, server_runner: "ServerRunner") -> None:
        """
        延迟设置 ServerRunner（解决循环引用）

        Args:
            server_runner: ServerRunner 实例
        """
        self._server_runner = server_runner
        logger.debug("ServerRunner set in RendererRunner")

    # ========== Renderer 生命周期 ==========

    async def create_renderer(self, player_id: str) -> bool:
        """
        为指定玩家创建 Renderer

        Args:
            player_id: 玩家ID

        Returns:
            bool: 是否成功创建

        流程：
        1. 检查 player_id 是否已存在 Renderer
        2. 创建 RendererCore（模拟 Core）
        3. 实例化 Renderer
        4. 注入回调函数
        5. 调用 renderer.initialize()
        6. 添加到 _renderers 字典
        """
        # 1. 检查是否已存在
        if player_id in self._renderers:
            logger.warning(f"Renderer for player {player_id} already exists")
            return False

        if not self._server_runner:
            logger.error("Cannot create renderer: ServerRunner not set")
            return False

        try:
            # 2. 创建 RendererCore
            core = RendererCore(
                player_id=player_id,
                game_type=self._game_type,
                server_runner=self._server_runner
            )

            # 3. 实例化 Renderer
            renderer = self._renderer_class(core)

            # 4. 注入回调函数
            renderer.set_server_bus_handlers(
                emit_client_event=lambda event_type, data: self._emit_client_event(player_id, event_type, data),
                send_game_event=lambda event_type, data: self._send_game_event(player_id, event_type, data)
            )

            # 5. 调用 initialize
            await renderer.initialize()

            # 6. 添加到字典
            instance = RendererInstance(
                player_id=player_id,
                renderer=renderer,
                core=core
            )
            self._renderers[player_id] = instance

            logger.info(f"Renderer created for player {player_id}")
            return True

        except Exception as e:
            logger.exception(f"Failed to create renderer for player {player_id}: {e}")
            return False

    async def remove_renderer(self, player_id: str) -> bool:
        """
        移除指定玩家的 Renderer

        Args:
            player_id: 玩家ID

        Returns:
            bool: 是否成功移除

        流程：
        1. 查找 RendererInstance
        2. 调用 renderer.cleanup()
        3. 从 _renderers 移除
        """
        # 1. 查找
        instance = self._renderers.get(player_id)
        if not instance:
            logger.warning(f"Renderer for player {player_id} not found")
            return False

        try:
            # 2. 调用 cleanup
            await instance.renderer.cleanup()

            # 3. 移除
            del self._renderers[player_id]

            logger.info(f"Renderer removed for player {player_id}")
            return True

        except Exception as e:
            logger.exception(f"Error removing renderer for player {player_id}: {e}")
            return False

    def get_renderer(self, player_id: str) -> Optional[RendererBase]:
        """
        获取指定玩家的 Renderer

        Args:
            player_id: 玩家ID

        Returns:
            RendererBase 或 None
        """
        instance = self._renderers.get(player_id)
        return instance.renderer if instance else None

    def get_all_renderers(self) -> Dict[str, RendererBase]:
        """
        获取所有 Renderer

        Returns:
            Dict[player_id, RendererBase]
        """
        return {
            player_id: instance.renderer
            for player_id, instance in self._renderers.items()
        }

    async def remove_all_renderers(self) -> None:
        """移除所有 Renderer"""
        player_ids = list(self._renderers.keys())
        for player_id in player_ids:
            await self.remove_renderer(player_id)

    # ========== 供 ServerRunner 调用的通知方法 ==========

    async def send_state_update(
        self,
        state: Dict[str, Any],
        version: int,
        is_full: bool
    ) -> None:
        """
        通知所有 Renderer 状态更新

        由 ServerRunner 调用，转发给所有 Renderer

        Args:
            state: 游戏状态
            version: 状态版本
            is_full: 是否全量更新
        """
        for instance in self._renderers.values():
            try:
                await instance.renderer.on_state_update(is_full, state, version)
            except Exception as e:
                logger.exception(
                    f"Error sending state update to renderer {instance.player_id}: {e}"
                )

    async def send_game_event(
        self,
        event_type: str,
        data: Dict[str, Any],
        target_player_id: Optional[str]
    ) -> None:
        """
        通知 Renderer 游戏事件

        由 ServerRunner 调用，路由到对应 Renderer

        Args:
            event_type: 事件类型
            data: 事件数据
            target_player_id: 目标玩家ID，None 表示广播给所有 Renderer
        """
        if target_player_id is None:
            # 广播给所有 Renderer
            for instance in self._renderers.values():
                try:
                    await instance.renderer.on_game_event(event_type, data)
                except Exception as e:
                    logger.exception(
                        f"Error sending game event to renderer {instance.player_id}: {e}"
                    )
        else:
            # 单播给指定 Renderer
            instance = self._renderers.get(target_player_id)
            if instance:
                try:
                    await instance.renderer.on_game_event(event_type, data)
                except Exception as e:
                    logger.exception(
                        f"Error sending game event to renderer {target_player_id}: {e}"
                    )
            else:
                logger.warning(
                    f"Cannot send game event to {target_player_id}: renderer not found"
                )

    # ========== 供 WebSocketHandler 事件监听调用的方法 ==========

    async def on_state_update(
        self,
        is_full: bool,
        state: Dict[str, Any],
        version: int
    ) -> None:
        """
        状态更新回调（来自 WebSocketHandler 事件监听）

        Args:
            is_full: 是否全量更新
            state: 游戏状态
            version: 状态版本
        """
        await self.send_state_update(state, version, is_full)

    async def on_game_event(
        self,
        event_type: str,
        data: Dict[str, Any],
        target_player_id: Optional[str]
    ) -> None:
        """
        游戏事件回调（来自 WebSocketHandler 事件监听）

        Args:
            event_type: 事件类型
            data: 事件数据
            target_player_id: 目标玩家ID，None 表示广播
        """
        await self.send_game_event(event_type, data, target_player_id)

    # ========== Renderer 回调（注入到 Renderer） ==========

    async def _emit_client_event(
        self,
        player_id: str,
        event_type: str,
        data: Dict[str, Any]
    ) -> None:
        """
        向客户端总线发布事件

        由 Renderer 调用，发送到 DevTool（通过 WebSocket）

        Args:
            player_id: 发起事件的 Renderer 对应的 player_id
            event_type: 事件类型
            data: 事件数据
        """
        message = {
            "type": "client_event",
            "payload": {
                "player_id": player_id,
                "event_type": event_type,
                "data": data
            }
        }

        try:
            await self._ws_handler.send_message(message)
            logger.debug(f"Client event '{event_type}' from {player_id} emitted")
        except Exception as e:
            logger.exception(f"Error emitting client event from {player_id}: {e}")

    async def _send_game_event(
        self,
        player_id: str,
        event_type: str,
        data: Dict[str, Any]
    ) -> None:
        """
        向服务器发送 game_event

        由 Renderer 调用，转发到 ServerRunner

        Args:
            player_id: 发起事件的 Renderer 对应的 player_id
            event_type: 事件类型
            data: 事件数据
        """
        if not self._server_runner:
            logger.error("Cannot send game event: ServerRunner not set")
            return

        try:
            await self._server_runner.send_game_event(player_id, event_type, data)
            logger.debug(f"Game event '{event_type}' from renderer {player_id} sent to server")
        except Exception as e:
            logger.exception(f"Error sending game event from renderer {player_id}: {e}")
