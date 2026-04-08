"""
消息总线模块

提供事件发布/订阅功能，用于后端各组件间的解耦通信。
采用观察者模式 + 发布订阅模式实现。
"""

import logging
import asyncio
from enum import Enum
from datetime import datetime
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Any, Optional, Awaitable

logger = logging.getLogger(__name__)

# 事件处理器类型
EventHandler = Callable[["Event"], Awaitable[None]]


class EventType(Enum):
    """预定义的事件类型"""
    # 游戏生命周期事件
    GAME_CREATED = "game_created"
    GAME_STARTED = "game_started"
    GAME_FINISHED = "game_finished"
    GAME_DESTROYED = "game_destroyed"
    
    # 玩家事件
    PLAYER_JOINED = "player_joined"
    PLAYER_LEFT = "player_left"
    PLAYER_READY = "player_ready"
    
    # 游戏流程事件
    TURN_STARTED = "turn_started"
    TURN_ENDED = "turn_ended"
    ACTION_EXECUTED = "action_executed"
    
    # 系统事件
    CONNECTION_LOST = "connection_lost"
    ERROR = "error"


@dataclass
class Event:
    """
    事件数据类
    
    Attributes:
        type: 事件类型字符串
        data: 事件数据字典
        timestamp: 事件发生时间
        source: 事件来源标识
    """
    type: str
    data: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.now)
    source: Optional[str] = None


class MessageBus:
    """
    消息总线类
    
    负责事件的发布和订阅，支持异步事件处理。
    使用示例:
        bus = MessageBus()
        
        # 订阅事件
        async def on_player_joined(event: Event):
            print(f"Player joined: {event.data}")
        
        bus.subscribe(EventType.PLAYER_JOINED.value, on_player_joined)
        
        # 发布事件
        await bus.publish(Event(
            type=EventType.PLAYER_JOINED.value,
            data={"player_id": "p1", "game_id": "g1"}
        ))
    """
    
    def __init__(self):
        # 特定类型的事件处理器: {event_type: [handler1, handler2, ...]}
        self._handlers: Dict[str, List[EventHandler]] = {}
        # 通配符处理器（接收所有事件）
        self._wildcard_handlers: List[EventHandler] = []
    
    def subscribe(self, event_type: str, handler: EventHandler) -> None:
        """
        订阅特定类型的事件
        
        Args:
            event_type: 事件类型字符串
            handler: 异步事件处理函数
        """
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        
        if handler not in self._handlers[event_type]:
            self._handlers[event_type].append(handler)
            logger.debug(f"Handler subscribed to event type: {event_type}")
    
    def subscribe_all(self, handler: EventHandler) -> None:
        """
        订阅所有事件（通配符订阅）
        
        Args:
            handler: 异步事件处理函数，将接收所有类型的事件
        """
        if handler not in self._wildcard_handlers:
            self._wildcard_handlers.append(handler)
            logger.debug("Wildcard handler subscribed")
    
    def unsubscribe(self, event_type: str, handler: EventHandler) -> bool:
        """
        取消订阅特定类型的事件
        
        Args:
            event_type: 事件类型字符串
            handler: 要移除的处理函数
            
        Returns:
            bool: 是否成功移除
        """
        if event_type in self._handlers and handler in self._handlers[event_type]:
            self._handlers[event_type].remove(handler)
            logger.debug(f"Handler unsubscribed from event type: {event_type}")
            return True
        return False
    
    def unsubscribe_all(self, handler: EventHandler) -> bool:
        """
        取消通配符订阅
        
        Args:
            handler: 要移除的处理函数
            
        Returns:
            bool: 是否成功移除
        """
        if handler in self._wildcard_handlers:
            self._wildcard_handlers.remove(handler)
            logger.debug("Wildcard handler unsubscribed")
            return True
        return False
    
    async def publish(self, event: Event) -> None:
        """
        发布事件（并行执行所有处理器）
        
        所有匹配的处理器将并发执行，互不影响。
        如果有处理器抛出异常，会被捕获并记录，不会影响其他处理器。
        
        Args:
            event: 要发布的事件
        """
        handlers = []
        
        # 收集特定类型的处理器
        if event.type in self._handlers:
            handlers.extend(self._handlers[event.type])
        
        # 收集通配符处理器
        handlers.extend(self._wildcard_handlers)
        
        if not handlers:
            return
        
        # 并行执行所有处理器
        tasks = [self._safe_execute(handler, event) for handler in handlers]
        await asyncio.gather(*tasks, return_exceptions=True)
    
    async def publish_sync(self, event: Event) -> None:
        """
        同步发布事件（串行执行处理器）
        
        处理器按顺序执行，前一个完成后才执行下一个。
        适用于需要严格顺序保证的场景。
        
        Args:
            event: 要发布的事件
        """
        handlers = []
        
        if event.type in self._handlers:
            handlers.extend(self._handlers[event.type])
        
        handlers.extend(self._wildcard_handlers)
        
        for handler in handlers:
            await self._safe_execute(handler, event)
    
    async def _safe_execute(self, handler: EventHandler, event: Event) -> None:
        """
        安全执行事件处理器
        
        捕获并记录异常，避免一个处理器的错误影响其他处理器。
        
        Args:
            handler: 事件处理函数
            event: 事件对象
        """
        try:
            await handler(event)
        except Exception as e:
            logger.error(
                f"Error executing handler for event {event.type}: {e}",
                exc_info=True
            )
    
    # ========== 便捷方法 ==========
    
    async def publish_game_created(
        self,
        game_id: str,
        game_type: str,
        config: Dict[str, Any]
    ) -> None:
        """发布游戏创建事件"""
        await self.publish(Event(
            type=EventType.GAME_CREATED.value,
            data={
                "game_id": game_id,
                "game_type": game_type,
                "config": config
            }
        ))
    
    async def publish_player_joined(
        self,
        game_id: str,
        player_id: str,
        role: str
    ) -> None:
        """发布玩家加入事件"""
        await self.publish(Event(
            type=EventType.PLAYER_JOINED.value,
            data={
                "game_id": game_id,
                "player_id": player_id,
                "role": role
            }
        ))
    
    async def publish_player_left(
        self,
        game_id: str,
        player_id: str,
        reason: str = "unknown"
    ) -> None:
        """发布玩家离开事件"""
        await self.publish(Event(
            type=EventType.PLAYER_LEFT.value,
            data={
                "game_id": game_id,
                "player_id": player_id,
                "reason": reason
            }
        ))
    
    async def publish_connection_lost(
        self,
        game_id: str,
        player_id: str,
        reason: str = "unknown"
    ) -> None:
        """发布连接断开事件"""
        await self.publish(Event(
            type=EventType.CONNECTION_LOST.value,
            data={
                "game_id": game_id,
                "player_id": player_id,
                "reason": reason
            }
        ))
    
    async def publish_error(
        self,
        game_id: str,
        error_code: str,
        message: str,
        details: Optional[Dict] = None
    ) -> None:
        """发布错误事件"""
        await self.publish(Event(
            type=EventType.ERROR.value,
            data={
                "game_id": game_id,
                "error_code": error_code,
                "message": message,
                "details": details or {}
            }
        ))


# ========== 全局单例 ==========

_message_bus: Optional[MessageBus] = None


def get_message_bus() -> MessageBus:
    """
    获取全局消息总线实例
    
    使用单例模式确保整个应用使用同一个消息总线。
    
    Returns:
        MessageBus: 全局消息总线实例
    """
    global _message_bus
    if _message_bus is None:
        _message_bus = MessageBus()
    return _message_bus


def set_message_bus(bus: MessageBus) -> None:
    """
    设置全局消息总线实例
    
    用于测试或需要自定义消息总线实例的场景。
    
    Args:
        bus: 消息总线实例
    """
    global _message_bus
    _message_bus = bus


def reset_message_bus() -> None:
    """重置全局消息总线（主要用于测试）"""
    global _message_bus
    _message_bus = None