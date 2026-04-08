"""
WebSocket 包

提供 WebSocket 连接处理和身份验证功能。

主要模块:
- manager: WebSocket 路由注册和身份验证入口
- agent_handler: 智能体连接处理器
- player_handler: 人类玩家连接处理器
- viewer_handler: 观看者连接处理器
- protocol: 公共协议工具

使用示例:
    from fastapi import FastAPI
    from app.api.websocket.manager import register_websocket_routes
    from app.core.game_manager import GameManager

    app = FastAPI()
    game_manager = GameManager()

    # 注册 WebSocket 路由
    register_websocket_routes(app, game_manager)
"""

from app.api.websocket.manager import register_websocket_routes

__all__ = ["register_websocket_routes"]
