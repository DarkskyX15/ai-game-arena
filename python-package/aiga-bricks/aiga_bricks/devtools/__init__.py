"""
AIGA DevServer - 开发服务器子包

提供游戏模块开发调试功能，包括：
- 游戏状态存储和管理
- Server Logic 运行器
- Renderer 运行器
- WebSocket 连接管理
- FastAPI HTTP 服务
"""

from .server import DevServer

__version__ = "0.1.0"
__all__ = ["DevServer"]
