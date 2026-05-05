"""
Viewer WebSocket 处理器

处理观看者的 WebSocket 连接：
- 接收游戏状态更新（全量/增量）
- 不能提交行动
- 不能接收 action_request

v3.0: 使用 SendQueue 替代直接 WebSocket 发送，保证消息顺序。

注意: 身份验证在 manager.py 中完成，此模块只处理业务逻辑
"""

import logging
from typing import Dict, Any, Optional

from fastapi import WebSocket

from app.core.game_manager import GameSession
from app.core.room_manager import RoomManager
from app.core.send_queue import SendQueue
from app.api.websocket.protocol import ErrorCode, handle_common_message, parse_message, send_error

logger = logging.getLogger(__name__)


async def viewer_websocket_handler(
    websocket: WebSocket,
    game_id: str,
    viewer_id: str,
    user_id: str,
    game_session: GameSession
) -> None:
    """
    观看者 WebSocket 处理器

    注意: 此函数在 manager.py 完成 JWT 验证后被调用

    Args:
        websocket: FastAPI WebSocket 对象
        game_id: 游戏ID
        viewer_id: 观看者ID
        user_id: 验证后的用户ID（来自 JWT）
        game_session: 游戏会话对象
    """
    room_manager = game_session.room_manager

    try:
        send_queue = await room_manager.add_connection(viewer_id, websocket)

        await _send_initial_state(send_queue, game_session)

        logger.info(f"Viewer {viewer_id} (user_id: {user_id}) connected to game {game_id}")

        while True:
            try:
                data = await websocket.receive_text()

                parsed = await parse_message(data)
                if not parsed:
                    send_error(send_queue, ErrorCode.INVALID_MESSAGE, "Invalid JSON format")
                    continue

                msg_type, payload = parsed

                handled = await handle_common_message(
                    send_queue, game_session, viewer_id, msg_type, payload
                )
                if handled:
                    continue

                send_error(
                    send_queue,
                    ErrorCode.UNAUTHORIZED,
                    "Viewer can only receive state updates"
                )

            except Exception as e:
                error_msg = str(e)
                if any(keyword in error_msg.lower() for keyword in [
                    "disconnect", "closed", "cancelled", "1000", "1001", "1005", "1006"
                ]):
                    logger.info(f"Viewer {viewer_id} connection closed: {error_msg}")
                    break

                logger.error(f"Error handling message from viewer {viewer_id}: {e}")
                try:
                    send_error(send_queue, ErrorCode.INTERNAL_ERROR, str(e))
                except Exception:
                    logger.info(f"Viewer {viewer_id} connection lost while sending error")
                    break

    except Exception as e:
        logger.error(f"Viewer handler error for {viewer_id}: {e}")

    finally:
        await room_manager.remove_connection(viewer_id, reason="connection_closed")
        logger.info(f"Viewer {viewer_id} disconnected from game {game_id}")


async def _send_initial_state(send_queue: SendQueue, game_session: GameSession) -> None:
    """
    发送初始全量状态

    Args:
        send_queue: 发送队列
        game_session: 游戏会话对象
    """
    try:
        full_message = game_session.state_sync.generate_full_message()
        send_queue.enqueue(full_message)
    except Exception as e:
        logger.error(f"Failed to send initial state: {e}")
        raise
