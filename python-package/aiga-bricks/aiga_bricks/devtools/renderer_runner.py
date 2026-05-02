"""
Renderer 运行器

负责加载和运行游戏模块的 Renderer
"""

import logging
import asyncio
from dataclasses import dataclass
from typing import Any, Dict, Optional, Type, TYPE_CHECKING

from aiga_bricks import RendererBase
from aiga_bricks.utils import capture_ilog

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

        # 添加日志捕获 Handler，将 renderer_runner 内部日志通过 WS 转发到前端
        self._log_handler = _RendererLogHandler(self._on_log)
        logger.addHandler(self._log_handler)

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

            # 5. 注册逐实例日志回调（在 initialize 之前，以捕获初始化期间的日志）
            capture_ilog("renderer", player_id, self._on_log)

            # 6. 调用 initialize
            await renderer.initialize()

            # 7. 添加到字典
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

    def cleanup(self):
        """
        清理 RendererRunner 资源（与游戏生命周期无关）。

        移除日志捕获 Handler，避免在 reload 时 Handler 累积。
        """
        logger.removeHandler(self._log_handler)

    # ========== 供 ServerRunner 调用的通知方法 ==========

    async def send_state_update(
        self,
        state: Dict[str, Any],
        version: int = 0,
        is_full: bool = True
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

                await self.send_renderer_comm(
                    player_id=instance.player_id,
                    direction="S2C",
                    event_type="state_update",
                    data={"is_full": is_full, "version": version, "state": state}
                )
                await self.send_renderer_response(instance.player_id)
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
            for instance in self._renderers.values():
                try:
                    await instance.renderer.on_game_event(event_type, data)

                    await self.send_renderer_comm(
                        player_id=instance.player_id,
                        direction="S2C",
                        event_type=event_type,
                        data=data
                    )
                    await self.send_renderer_response(instance.player_id)
                except Exception as e:
                    logger.exception(
                        f"Error sending game event to renderer {instance.player_id}: {e}"
                    )
        else:
            instance = self._renderers.get(target_player_id)
            if instance:
                try:
                    await instance.renderer.on_game_event(event_type, data)

                    await self.send_renderer_comm(
                        player_id=target_player_id,
                        direction="S2C",
                        event_type=event_type,
                        data=data
                    )
                    await self.send_renderer_response(target_player_id)
                except Exception as e:
                    logger.exception(
                        f"Error sending game event to renderer {target_player_id}: {e}"
                    )
            else:
                logger.warning(
                    f"Cannot send game event to {target_player_id}: renderer not found"
                )

    # ========== Renderer 通讯事件转发 ==========

    async def send_renderer_comm(
        self,
        player_id: str,
        direction: str,
        event_type: str,
        data: Dict[str, Any]
    ) -> None:
        """
        转发 Renderer 通讯事件到 DevTool

        Args:
            player_id: 关联的玩家ID
            direction: 通讯方向（C2S / S2C）
            event_type: 事件类型
            data: 事件数据
        """
        message = {
            "type": "renderer_comm",
            "payload": {
                "player_id": player_id,
                "direction": direction,
                "event_type": event_type,
                "data": data
            }
        }
        await self._ws_handler.send_message(message)

    async def send_renderer_response(self, player_id: str) -> None:
        """
        发送指定 Renderer 的过滤后状态到前端

        Args:
            player_id: 玩家ID
        """
        instance = self._renderers.get(player_id)
        if not instance:
            logger.warning(f"Cannot send renderer_response: renderer {player_id} not found")
            return

        try:
            filtered_state = instance.renderer.filtered_state
            await self._ws_handler.send_message({
                "type": "renderer_response",
                "payload": {
                    "player_id": player_id,
                    "filtered_state": filtered_state
                }
            })
            logger.debug(f"renderer_response sent for {player_id}")
        except Exception as e:
            logger.exception(f"Error sending renderer_response for {player_id}: {e}")

    async def handle_request_renderer(self, payload: Dict[str, Any]) -> None:
        """
        处理来自前端的 request_renderer 请求

        由 WebSocketHandler 事件分发机制调用。

        Args:
            payload: 包含 player_id 的字典
        """
        player_id = payload.get("player_id")
        if not player_id:
            logger.warning("request_renderer without player_id")
            return
        await self.send_renderer_response(player_id)

    # ========== Renderer 回调（注入到 Renderer） ==========

    async def _emit_client_event(
        self,
        player_id: str,
        event_type: str,
        data: Dict[str, Any]
    ) -> None:
        """
        向 DevTool 发布 Renderer 客户端事件

        由 Renderer 调用，通过 WebSocket 发送到前端

        Args:
            player_id: 发起事件的 Renderer 对应的 player_id
            event_type: 事件类型
            data: 事件数据
        """
        message = {
            "type": "renderer_client",
            "payload": {
                "player_id": player_id,
                "event_type": event_type,
                "data": data
            }
        }

        try:
            await self._ws_handler.send_message(message)
            logger.debug(f"Renderer client event '{event_type}' from {player_id} emitted")
        except Exception as e:
            logger.exception(f"Error emitting renderer client event from {player_id}: {e}")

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

            await self.send_renderer_comm(
                player_id=player_id,
                direction="C2S",
                event_type=event_type,
                data=data
            )
        except Exception as e:
            logger.exception(f"Error sending game event from renderer {player_id}: {e}")

    def _on_log(self, source_type: str, lid: Optional[str], level: str, message: str, timestamp: float) -> None:
        """
        日志捕获回调

        由 LidCallbackHandler 调用，通过 renderer_log 转发到 WebSocket。

        Args:
            source_type: 来源类型（"renderer" / "runner"）
            lid: 实例 ID（renderer_id），None 表示非逐实例日志
            level: 日志级别
            message: 日志消息
            timestamp: 时间戳
        """
        if not self._ws_handler:
            return

        asyncio.ensure_future(self._ws_handler.send_message({
            "type": "renderer_log",
            "payload": {
                "source_type": source_type,
                "level": level,
                "message": message,
                "timestamp": timestamp,
                "renderer_id": lid
            }
        }))


class _RendererLogHandler(logging.Handler):
    """将 renderer_runner 内部日志通过 WS 转发到前端"""

    def __init__(self, on_log_callback):
        super().__init__()
        self._on_log = on_log_callback
        self.setFormatter(logging.Formatter("%(message)s"))

    def emit(self, record):
        try:
            self._on_log("runner", None, record.levelname.lower(),
                         self.format(record), record.created)
        except Exception:
            self.handleError(record)
