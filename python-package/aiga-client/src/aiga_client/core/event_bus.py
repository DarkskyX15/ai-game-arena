"""
事件总线模块

实现 JS 风格的 event_listener 机制
"""

import asyncio
import uuid
from typing import Dict, List, Callable, Any, Awaitable
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class EventListener:
    """事件监听器"""
    listener_id: str
    event_type: str
    callback: Callable[[Dict[str, Any]], Awaitable[None]]


class EventBus:
    """
    事件总线
    
    实现类似 JavaScript 的 addEventListener/removeEventListener 机制
    """
    
    def __init__(self):
        self._listeners: Dict[str, List[EventListener]] = {}
        self._all_listeners: Dict[str, EventListener] = {}
    
    def add_listener(
        self,
        event_type: str,
        callback: Callable[[Dict[str, Any]], Awaitable[None]]
    ) -> str:
        """
        添加事件监听器
        
        Args:
            event_type: 事件类型
            callback: 异步回调函数
            
        Returns:
            listener_id: 唯一标识符，用于移除
        """
        listener_id = str(uuid.uuid4())
        listener = EventListener(
            listener_id=listener_id,
            event_type=event_type,
            callback=callback
        )
        
        if event_type not in self._listeners:
            self._listeners[event_type] = []
        
        self._listeners[event_type].append(listener)
        self._all_listeners[listener_id] = listener
        
        logger.debug(f"Added listener {listener_id} for event {event_type}")
        return listener_id
    
    def remove_listener(self, listener_id: str) -> bool:
        """
        移除事件监听器
        
        Args:
            listener_id: 监听器 ID
            
        Returns:
            是否成功移除
        """
        if listener_id not in self._all_listeners:
            return False
        
        listener = self._all_listeners.pop(listener_id)
        event_listeners = self._listeners.get(listener.event_type, [])
        
        try:
            event_listeners.remove(listener)
            logger.debug(f"Removed listener {listener_id}")
            return True
        except ValueError:
            return False
    
    async def emit(self, event_type: str, data: Dict[str, Any]) -> None:
        """
        触发事件，异步调用所有匹配的监听器
        
        Args:
            event_type: 事件类型
            data: 事件数据
        """
        listeners = self._listeners.get(event_type, [])
        
        if not listeners:
            logger.debug(f"No listeners for event {event_type}")
            return
        
        logger.debug(f"Emitting event {event_type} to {len(listeners)} listeners")
        
        # 并发执行所有监听器，单个异常不影响其他
        tasks = []
        for listener in listeners:
            task = self._run_listener(listener, data)
            tasks.append(task)
        
        await asyncio.gather(*tasks, return_exceptions=True)
    
    async def _run_listener(
        self,
        listener: EventListener,
        data: Dict[str, Any]
    ) -> None:
        """运行单个监听器，捕获异常"""
        try:
            await listener.callback(data)
        except Exception as e:
            logger.exception(
                f"Error in listener {listener.listener_id} for event {listener.event_type}: {e}"
            )
    
    def clear(self) -> None:
        """清除所有监听器"""
        self._listeners.clear()
        self._all_listeners.clear()
        logger.debug("All listeners cleared")
    
    def listener_count(self, event_type: str = None) -> int:
        """
        获取监听器数量
        
        Args:
            event_type: 指定事件类型，None 则返回总数
        """
        if event_type:
            return len(self._listeners.get(event_type, []))
        return len(self._all_listeners)
