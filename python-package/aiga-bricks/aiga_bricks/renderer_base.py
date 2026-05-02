"""
Renderer 基类模块

定义渲染器接口，所有游戏特定的 Renderer 都需要继承此类。

架构说明：
- Renderer 通过服务器总线接收游戏事件和状态更新
- Renderer 通过客户端总线向用户程序发布事件
- Core 在初始化时注入必要的回调函数

此模块位于 aiga_bricks，供 aiga_client 和 dev_server 共享使用。
"""

import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, Callable, Awaitable, Protocol
from aiga_bricks.utils import irelog


class CoreProtocol(Protocol):
    """
    Core 协议 - 供 RendererBase 使用
    
    DevServer 和 AgentClientCore 都实现此协议，
    使 Renderer 可以在两种环境中运行。
    """
    
    @property
    def state(self) -> Optional[Dict[str, Any]]:
        """获取当前游戏状态"""
        ...
    
    @property
    def player_id(self) -> Optional[str]:
        """获取玩家 ID"""
        ...
    
    @property
    def game_type(self) -> Optional[str]:
        """获取游戏类型"""
        ...


class RendererBase(ABC):
    """
    渲染器基类

    职责：
    1. 处理服务器总线的事件（game_event, state_update）
    2. 预处理用户程序发送的事件
    3. 向客户端总线发布事件

    设计原则：
    - 每个游戏类型对应一个 Renderer 实现
    - 通过注入的回调函数与 Core 交互
    - 不直接操作网络连接

    重要：
    - 禁止重写 __init__ 方法
    - 初始化逻辑应在 initialize() 方法中实现
    """

    def __init__(self, core: CoreProtocol):
        self._core = core
        # 由 Core 注入的回调函数
        self._emit_client_event: Optional[Callable[[str, Dict[str, Any]], Awaitable[None]]] = None
        self._send_game_event: Optional[Callable[[str, Dict[str, Any]], Awaitable[None]]] = None
        # 创建逐实例专属 Logger，子类可选使用 self._logger.info(...)
        self._logger = irelog(logging.getLogger(type(self).__module__),
                              "renderer", core.player_id or "")

    def set_server_bus_handlers(
        self,
        emit_client_event: Callable[[str, Dict[str, Any]], Awaitable[None]],
        send_game_event: Callable[[str, Dict[str, Any]], Awaitable[None]]
    ) -> None:
        """
        Core 调用此方法注入服务器总线处理函数

        Args:
            emit_client_event: 向客户端总线发布事件的函数
            send_game_event: 向服务器发送 game_event 的函数
        """
        self._emit_client_event = emit_client_event
        self._send_game_event = send_game_event
        self._logger.debug(f"Server bus handlers injected into {type(self).__name__}")

    async def initialize(self) -> None:
        """
        初始化渲染器

        子类可以重写此方法，准备处理游戏事件
        注意：此时服务器总线处理函数已注入
        """
        pass

    async def cleanup(self) -> None:
        """
        清理资源

        子类可以重写此方法，清理资源
        """
        self._logger.debug(f"Cleaned up {type(self).__name__}")

    # ========== 服务器总线处理函数（由 Core 调用） ==========

    @abstractmethod
    async def on_game_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """
        处理服务器发送的 game_event

        由 Core 在接收到 WS game_event 消息后调用

        Args:
            event_type: 事件类型，如 "action_request", "game_over"
            data: 事件数据
        """
        pass

    @abstractmethod
    async def on_state_update(self, is_full: bool, state: Dict[str, Any], version: int) -> None:
        """
        处理状态更新

        由 Core 在接收到 WS state_full/state_delta 消息后调用

        Args:
            is_full: 是否为全量状态更新
            state: 当前游戏状态
            version: 状态版本号
        """
        pass

    # ========== 客户端事件预处理（由 Core 调用） ==========

    @abstractmethod
    async def handle_client_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """
        预处理用户程序发送的事件

        决定是否调用 send_game_event 发送到服务器

        Args:
            event_type: 事件类型
            data: 事件数据

        示例：
            ```python
            async def handle_client_event(self, event_type, data):
                if event_type == "action_submit":
                    # 验证 action 合法性
                    if self._validate_action(data):
                        await self.send_game_event("action_submit", data)
                    else:
                        # 通知用户程序 action 无效
                        await self.emit_client_event("action_invalid", {"reason": "..."})
            ```
        """
        pass

    # ========== 过滤状态 ==========

    @abstractmethod
    def get_filtered_state(self) -> Dict[str, Any]:
        """
        返回针对当前玩家过滤后的游戏状态视图

        子类必须实现。从全量游戏状态中提取/过滤/重组出仅对当前
        玩家可见的状态数据。

        典型实现：
            1. 通过 self.state 获取全量状态
            2. 通过 self.player_id 过滤出当前玩家的视图
            3. 返回过滤后的字典

        示例（猜数字）：
            def get_filtered_state(self) -> Dict[str, Any]:
                return self._generate_player_view(self.state)

        Returns:
            Dict[str, Any]: 过滤后的玩家视角状态
        """
        pass

    # ========== 辅助方法（供子类使用） ==========

    async def emit_client_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """
        向客户端总线发布事件

        供子类调用，通知用户程序游戏状态变化

        Args:
            event_type: 事件类型
            data: 事件数据

        Raises:
            RuntimeError: 如果回调函数未注入
        """
        if self._emit_client_event is None:
            raise RuntimeError("emit_client_event not injected. Call set_server_bus_handlers first.")
        await self._emit_client_event(event_type, data)
        self._logger.debug(f"Emitted client event: {event_type}")

    async def send_game_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """
        向服务器发送 game_event

        供子类调用，发送游戏事件到服务器

        Args:
            event_type: 事件类型
            data: 事件数据

        Raises:
            RuntimeError: 如果回调函数未注入
        """
        if self._send_game_event is None:
            raise RuntimeError("send_game_event not injected. Call set_server_bus_handlers first.")
        await self._send_game_event(event_type, data)
        self._logger.debug(f"Sent game event: {event_type}")

    @property
    def core(self) -> CoreProtocol:
        """获取 Core 实例"""
        return self._core

    @property
    def state(self) -> Dict[str, Any]:
        """获取当前游戏状态（全量）"""
        return self._core.state or {}

    @property
    def filtered_state(self) -> Dict[str, Any]:
        """获取过滤后的玩家视角状态"""
        return self.get_filtered_state()

    @property
    def player_id(self) -> str:
        """获取当前玩家 ID"""
        return self._core.player_id or ""

    @property
    def game_type(self) -> str:
        """获取游戏类型"""
        return self._core.game_type or ""
