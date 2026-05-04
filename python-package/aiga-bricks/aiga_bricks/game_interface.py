"""
游戏接口模块

定义游戏模块必须实现的抽象接口，供后端和游戏模块共享使用。
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, Callable, Coroutine


# ========== 回调函数类型定义 ==========

StateChangedCallback = Callable[[bool], Coroutine[Any, None, None]]
"""状态变化回调：通过 game.get_state() 自动获取最新状态"""

GameEventCallback = Callable[[str, str, Dict[str, Any]], Coroutine[Any, None, None]]
"""游戏事件回调"""

SystemEventCallback = Callable[[str, Dict[str, Any]], Coroutine[Any, None, Dict[str, Any]]]
"""系统事件回调"""

SendGameEventMethod = Callable[[str, str, Dict[str, Any]], Coroutine[Any, None, None]]
"""发送游戏事件方法"""


class GameInterface(ABC):
    """
    游戏接口基类
    
    所有游戏模块必须实现此接口。
    
    采用对等体+RPC思想:
    - get_state: 获取当前状态
    - on_game_event: 处理游戏事件 (RPC)
    - on_system_event: 处理系统控制事件 (来自管理API)
    - send_game_event: 发送游戏事件到指定玩家
    
    回调机制说明:
    - on_state_changed: 状态变化时调用，触发状态同步
    - send_game_event: 发送 game_event 到指定玩家（由 GameSession 注入）
    
    这些回调由 GameSession 在初始化时注册。
    """
    
    def __init__(self, game_id: str) -> None:
        """
        初始化游戏接口
        
        Args:
            game_id: 游戏唯一ID
        """
        self.game_id = game_id
        # 状态变化回调（由 GameSession 注册）
        self.on_state_changed: Optional[StateChangedCallback] = None
        
        # 发送 game_event 的方法（由 GameSession 注入）
        self.send_game_event: Optional[SendGameEventMethod] = None
        
        # 通知 GameSession 移除玩家的回调（由 GameSession 注入）
        self.on_remove_player: Optional[Callable[[str], Coroutine[Any, None, None]]] = None
    
    @abstractmethod
    def setup(self, config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        设置游戏配置
        
        由 GameManager.create_game 调用，用于将配置应用于游戏。
        子类在此方法中初始化游戏特定的配置。
        
        Args:
            config: 游戏配置字典
            
        Returns:
            Optional[Dict[str, Any]]: 
                - 返回 None 表示配置成功
                - 返回 Dict 表示配置失败，返回的错误信息字典会被填充到外部的 details 字段中
        """
        pass
    
    @abstractmethod
    def get_state(self) -> Dict[str, Any]:
        """
        获取当前游戏状态
        
        Returns:
            Dict[str, Any]: 完整的游戏状态字典
        """
        pass
    
    @abstractmethod
    async def on_game_event(self, player_id: str, event_type: str, data: Dict[str, Any]) -> None:
        """
        处理游戏事件 (RPC)
        
        处理来自玩家的游戏事件，如行动提交、物品使用等。
        
        Args:
            player_id: 发送事件的玩家ID
            event_type: 事件类型 (如 "action_submit", "item_use")
            data: 事件数据
        """
        pass
    
    @abstractmethod
    async def on_system_event(self, event_type: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理系统控制事件 (来自管理API)
        
        处理来自管理 REST API 的控制命令，如强制暂停、踢出玩家等。
        
        Args:
            event_type: 系统事件类型 (如 "force_pause", "kick_player", "update_config")
            data: 事件数据
            
        Returns:
            Dict[str, Any]: 处理结果字典，格式：
            {
                "success": bool,
                "message": str,              # 结果或错误信息
            }
        """
        pass
    
    @abstractmethod
    async def initialize(self) -> bool:
        """
        初始化游戏
        
        在 GameSession.start() 时调用，用于初始化游戏逻辑。
        实际的"开始游戏"操作通过向游戏发送 start_game 类型的 system_event 触发。
        
        Returns:
            bool: 是否成功初始化
        """
        pass
    
    @abstractmethod
    def is_game_over(self) -> bool:
        """
        检查游戏是否结束
        
        Returns:
            bool: 游戏是否已结束
        """
        pass
    
    @abstractmethod
    def is_full(self) -> bool:
        """
        检查游戏是否已经满员
        
        Returns:
            bool: 如果玩家数达到最大值返回 True
        """
        pass
    
    # ========== 回调辅助方法 ==========
    
    async def notify_state_changed(self, is_full: bool = False) -> None:
        """
        通知状态变化，触发状态同步
        
        游戏逻辑在状态变化后调用此方法。
        回调函数会自动调用 get_state() 获取最新状态。
        
        Args:
            is_full: 是否发送全量状态（True=全量，False=增量）
        """
        if self.on_state_changed:
            await self.on_state_changed(is_full)
    
    async def emit_game_event(self, player_id: str, event_type: str, data: Dict[str, Any]) -> None:
        """
        发送游戏事件到指定玩家 (RPC)
        
        Args:
            player_id: 目标玩家ID ("*" 表示广播)
            event_type: 事件类型
            data: 事件数据
        """
        if self.send_game_event:
            await self.send_game_event(player_id, event_type, data)
    
    async def notify_remove_player(self, player_id: str) -> None:
        """
        通知 GameSession 移除玩家
        
        游戏逻辑在需要移除玩家时调用此方法，
        通过回调通知 GameSession 从 players 列表中移除。
        
        Args:
            player_id: 要移除的玩家ID
        """
        if self.on_remove_player:
            await self.on_remove_player(player_id)
