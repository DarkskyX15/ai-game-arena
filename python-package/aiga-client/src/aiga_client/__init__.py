"""
AIGA Client - Python client for AI Game Arena

AIGA Client 是一个用于连接 AI Game Arena 服务器的 Python 客户端库，
支持 WebSocket 通信、状态同步和事件驱动的游戏交互。

架构特点:
- 双总线架构: 服务器总线 (Server Bus) 和客户端总线 (Client Bus)
- 服务器总线: Core <-> Renderer 处理游戏事件和状态更新
- 客户端总线: Renderer -> 用户程序 通知游戏状态变化

基本用法:
    >>> import asyncio
    >>> from aiga_client import AgentClientCore
    >>>
    >>> async def on_action_required(data):
    ...     # 处理游戏事件
    ...     print(f"Action required: {data}")
    ...     # 发送事件到服务器
    ...     await core.send_event("action_submit", {"action": "move"})
    >>>
    >>> async def main():
    ...     # 创建客户端
    ...     core = AgentClientCore(
    ...         server_url="ws://localhost:8000",
    ...         api_key="your-api-key",
    ...         game_id="game-id"
    ...     )
    ...
    ...     # 注册事件监听器 (客户端总线)
    ...     core.add_event_listener("action_required", on_action_required)
    ...
    ...     # 连接服务器 (自动加载并初始化 Renderer)
    ...     await core.connect()
    ...
    ...     # 运行游戏循环
    ...     while core.is_connected:
    ...         await asyncio.sleep(1)
    ...
    ...     # 清理
    ...     await core.disconnect()
    >>>
    >>> asyncio.run(main())
"""

from aiga_client.__version__ import (
    __version__,
    __author__,
    __email__,
    __license__,
    __title__,
    __description__,
    __url__,
)

from aiga_client.core import (
    AgentClientCore,
    Connection,
    StateManager,
    EventBus,
    RendererLoader,
    FileManager,
)

from aiga_client.renderer import RendererBase

from aiga_client.exceptions import (
    AIGAClientError,
    ConnectionError,
    AuthenticationError,
    StateSyncError,
    RendererLoadError,
    FileDownloadError,
)

__all__ = [
    # 版本信息
    "__version__",
    "__author__",
    "__email__",
    "__license__",
    "__title__",
    "__description__",
    "__url__",
    # 核心类
    "AgentClientCore",
    "Connection",
    "StateManager",
    "EventBus",
    "RendererLoader",
    "FileManager",
    # Renderer
    "RendererBase",
    # 异常
    "AIGAClientError",
    "ConnectionError",
    "AuthenticationError",
    "StateSyncError",
    "RendererLoadError",
    "FileDownloadError",
]
