"""
房间管理器模块

管理单个游戏房间内的 WebSocket 连接和消息路由。

v3.0 架构说明:
- RoomManager 只负责 WebSocket 连接管理和消息发送
- 使用 SendQueue 为每个连接提供独立的消息发送队列
- 消息入队通过同步方法 enqueue()（put_nowait），顺序严格保证
- 行动请求处理完全由 Game 层负责
- 请求追踪、超时处理、action 验证都在 Game 中实现
"""

from typing import Dict, Any, Optional, List
import asyncio
import logging

from fastapi import WebSocket

from app.core.send_queue import SendQueue
from app.core.message_bus import MessageBus, get_message_bus

logger = logging.getLogger(__name__)


class RoomManager:
    """
    游戏房间管理器 - v3.0

    仅负责 WebSocket 连接管理和消息路由。

    v3.0 架构变更:
    - 使用 SendQueue 替代直接 WebSocket 发送
    - add_connection() 返回 SendQueue 实例供 Handler 使用
    - send_to() 通过 SendQueue.enqueue() 同步入队（不阻塞）
    - 每个连接独立队列，严格保证消息发送顺序
    - stop 时优雅关闭所有 SendQueue

    使用示例:
        room = RoomManager("game-001", message_bus)

        send_queue = await room.add_connection("p1", websocket)

        room.send_to("p1", {"type": "game_event", ...})

        await room.broadcast({"type": "state_full", ...})
    """

    def __init__(
        self,
        game_id: str,
        message_bus: Optional[MessageBus] = None
    ):
        """
        初始化房间管理器

        Args:
            game_id: 游戏ID
            message_bus: 消息总线实例（可选，默认使用全局实例）
        """
        self.game_id = game_id
        self.message_bus = message_bus or get_message_bus()

        self.connections: Dict[str, SendQueue] = {}

        self._is_running: bool = False

    async def start(self) -> None:
        """启动房间管理器"""
        if self._is_running:
            return

        self._is_running = True
        logger.info(f"Room manager started for game {self.game_id}")

    async def stop(self) -> None:
        """停止房间管理器"""
        if not self._is_running:
            return

        self._is_running = False

        for player_id in list(self.connections.keys()):
            await self.remove_connection(player_id, "room_closed")

        logger.info(f"Room manager stopped for game {self.game_id}")

    async def add_connection(
        self,
        player_id: str,
        websocket: WebSocket
    ) -> SendQueue:
        """
        添加玩家连接

        为 WebSocket 创建 SendQueue 并启动消费者协程。

        Args:
            player_id: 玩家ID
            websocket: WebSocket 连接

        Returns:
            SendQueue: 发送队列实例，供 Handler 的消息循环使用
        """
        if player_id in self.connections:
            await self.remove_connection(player_id, "replaced")

        send_queue = SendQueue(websocket)
        await send_queue.start()

        self.connections[player_id] = send_queue

        await self.message_bus.publish_player_joined(
            self.game_id, player_id, "connected"
        )

        logger.info(f"Player {player_id} connected to game {self.game_id}")
        return send_queue

    async def remove_connection(
        self,
        player_id: str,
        reason: str = "unknown"
    ) -> None:
        """
        移除玩家连接

        停止对应的 SendQueue。

        Args:
            player_id: 玩家ID
            reason: 断开原因
        """
        if player_id not in self.connections:
            return

        send_queue = self.connections.pop(player_id)

        await send_queue.stop_immediate()

        await self.message_bus.publish_player_left(
            self.game_id, player_id, reason
        )

        logger.info(f"Player {player_id} disconnected from game {self.game_id}: {reason}")

    def is_connected(self, player_id: str) -> bool:
        """
        检查玩家是否在线

        Args:
            player_id: 玩家ID

        Returns:
            bool: 是否在线
        """
        return player_id in self.connections and self.connections[player_id].is_running

    def send_to(self, player_id: str, message: Dict[str, Any]) -> bool:
        """
        发送消息给指定玩家（同步，无 await）

        通过 SendQueue.enqueue() 同步入队。
        与 broadcast() 保持兼容的同步接口，避免调用方需要 await。

        Args:
            player_id: 玩家ID
            message: 消息字典

        Returns:
            bool: 是否成功入队
        """
        if player_id not in self.connections:
            return False

        send_queue = self.connections[player_id]
        return send_queue.enqueue(message)

    async def broadcast(
        self,
        message: Dict[str, Any],
        exclude: Optional[List[str]] = None
    ) -> None:
        """
        广播消息给所有玩家

        对所有连接同时调用 send_to（同步入队）。

        Args:
            message: 消息字典
            exclude: 排除的玩家ID列表
        """
        exclude = exclude or []
        tasks = []

        for player_id in self.connections:
            if player_id not in exclude:
                tasks.append(self._safe_send(player_id, message))

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _safe_send(self, player_id: str, message: Dict[str, Any]) -> None:
        """
        安全发送消息

        Args:
            player_id: 玩家ID
            message: 消息字典
        """
        try:
            self.send_to(player_id, message)
        except Exception as e:
            logger.error(f"Error broadcasting to {player_id}: {e}")

    def get_connection_count(self) -> int:
        """获取在线连接数量"""
        return len(self.connections)

    def get_connections(self) -> List[str]:
        """获取所有在线连接ID"""
        return list(self.connections.keys())
