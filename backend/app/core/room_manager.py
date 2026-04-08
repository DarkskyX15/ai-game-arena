"""
房间管理器模块

管理单个游戏房间内的 WebSocket 连接和消息路由。

v2.0 架构说明:
- RoomManager 只负责 WebSocket 连接管理和消息发送
- 行动请求处理完全由 Game 层负责
- 请求追踪、超时处理、action 验证都在 Game 中实现
"""

from typing import Dict, Any, Optional, List
from datetime import datetime
import asyncio
import logging

from fastapi import WebSocket

from app.core.message_bus import MessageBus, get_message_bus

logger = logging.getLogger(__name__)


class RoomManager:
    """
    游戏房间管理器 - v2.0 简化版
    
    仅负责 WebSocket 连接管理和消息路由。
    
    v2.0 架构变更:
    - 移除行动请求处理（移至 Game 层）
    - 移除请求追踪和超时检测
    - 仅保留连接管理和消息发送
    
    使用示例:
        room = RoomManager("game-001", message_bus)
        
        # 添加连接
        await room.add_connection("p1", websocket)
        
        # 发送消息
        await room.send_to("p1", {"type": "game_event", ...})
        
        # 广播消息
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
        
        # 连接管理: player_id -> WebSocket
        self.connections: Dict[str, WebSocket] = {}
        
        # 状态
        self._is_running: bool = False
    
    # ========== 生命周期 ==========
    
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
        
        # 关闭所有连接
        for player_id in list(self.connections.keys()):
            await self.remove_connection(player_id, "room_closed")
        
        logger.info(f"Room manager stopped for game {self.game_id}")
    
    # ========== 连接管理 ==========
    
    async def add_connection(
        self,
        player_id: str,
        websocket: WebSocket
    ) -> None:
        """
        添加玩家连接
        
        Args:
            player_id: 玩家ID
            websocket: WebSocket 连接
        """
        # 如果已有连接，先断开
        if player_id in self.connections:
            await self.remove_connection(player_id, "replaced")
        
        self.connections[player_id] = websocket
        
        # 发布玩家连接事件
        # 注意：玩家信息（role等）由 GameSession.players 统一管理
        await self.message_bus.publish_player_joined(
            self.game_id, player_id, "connected"
        )
        
        logger.info(f"Player {player_id} connected to game {self.game_id}")
    
    async def remove_connection(
        self,
        player_id: str,
        reason: str = "unknown"
    ) -> None:
        """
        移除玩家连接
        
        Args:
            player_id: 玩家ID
            reason: 断开原因
        """
        if player_id not in self.connections:
            return
        
        websocket = self.connections.pop(player_id)
        
        # 关闭 WebSocket
        try:
            await websocket.close()
        except Exception:
            pass
        
        # 发布玩家离开事件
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
        return player_id in self.connections
    
    # ========== 消息发送 ==========
    
    async def send_to(self, player_id: str, message: Dict[str, Any]) -> bool:
        """
        发送消息给指定玩家
        
        Args:
            player_id: 玩家ID
            message: 消息字典
            
        Returns:
            bool: 是否发送成功
        """
        if player_id not in self.connections:
            return False
        
        try:
            websocket = self.connections[player_id]
            await websocket.send_json(message)
            return True
        except Exception as e:
            logger.error(f"Failed to send message to {player_id}: {e}")
            return False
    
    async def broadcast(
        self,
        message: Dict[str, Any],
        exclude: Optional[List[str]] = None
    ) -> None:
        """
        广播消息给所有玩家
        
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
            await self.send_to(player_id, message)
        except Exception as e:
            logger.error(f"Error broadcasting to {player_id}: {e}")
    
    # ========== 便捷方法 ==========
    
    def get_player_count(self) -> int:
        """获取在线玩家数量"""
        return len(self.connections)
    
    def get_players(self) -> List[str]:
        """获取所有在线玩家ID"""
        return list(self.connections.keys())
