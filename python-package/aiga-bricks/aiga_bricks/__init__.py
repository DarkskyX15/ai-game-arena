"""
AIGA Bricks - 游戏模块开发工具包

为 AIGA (AI Game Arena) 游戏模块开发提供共享类和工具。
"""

from .game_interface import (
    GameInterface,
    StateChangedCallback,
    GameEventCallback,
    SystemEventCallback,
    SendGameEventMethod,
)
from .renderer_base import (
    RendererBase,
    CoreProtocol,
)
from . import install

__version__ = "0.1.0"

__all__ = [
    # 核心接口
    "GameInterface",
    "RendererBase",
    "CoreProtocol",
    # 回调类型
    "StateChangedCallback",
    "GameEventCallback",
    "SystemEventCallback",
    "SendGameEventMethod",
    # 子包
    "install",
]
