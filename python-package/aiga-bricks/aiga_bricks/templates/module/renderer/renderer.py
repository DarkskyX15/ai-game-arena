"""
{{game_name}} - Renderer

AIGA Renderer Module
"""

from typing import Dict, Any
from aiga_bricks import RendererBase


class {{class_name}}Renderer(RendererBase):
    """{{game_name}} 渲染器"""

    async def initialize(self) -> None:
        """
        初始化渲染器

        在此准备处理游戏事件，此时服务器总线处理函数已注入
        """
        pass

    async def cleanup(self) -> None:
        """
        清理资源

        子类可以重写此方法，清理资源
        """
        pass

    async def on_game_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """
        处理服务器发送的 game_event

        由 Core 在接收到 WS game_event 消息后调用

        Args:
            event_type: 事件类型，如 "action_request", "game_over"
            data: 事件数据
        """
        # TODO: 实现游戏事件处理逻辑
        pass

    async def on_state_update(self, is_full: bool, state: Dict[str, Any], version: int) -> None:
        """
        处理状态更新

        由 Core 在接收到 WS state_full/state_delta 消息后调用

        Args:
            is_full: 是否为全量状态更新
            state: 当前游戏状态
            version: 状态版本号
        """
        # TODO: 实现状态更新处理逻辑
        pass

    async def handle_client_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """
        预处理用户程序发送的事件

        决定是否调用 send_game_event 发送到服务器

        Args:
            event_type: 事件类型
            data: 事件数据
        """
        # TODO: 实现客户端事件预处理逻辑
        # 示例：
        # if event_type == "action_submit":
        #     await self.send_game_event("action_submit", data)
        pass

    def get_filtered_state(self) -> Dict[str, Any]:
        """
        返回针对当前玩家过滤后的游戏状态视图

        TODO: 根据游戏需求实现状态过滤逻辑
        """
        return self.state
