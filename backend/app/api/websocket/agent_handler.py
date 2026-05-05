"""
Agent WebSocket 处理器 - 新架构

处理智能体（AI）客户端的 WebSocket 连接：
- 接收游戏状态更新（full/delta）
- 接收 game_event 消息
- 提交 game_event（RPC）

新架构说明:
- 使用 game_event 统一处理所有游戏交互
- 状态同步通过 StateSync 自动处理
- 游戏逻辑完全交给 Game 处理

v3.0: 使用 SendQueue 替代直接 WebSocket 发送，保证消息顺序。

注意: 身份验证在 manager.py 中完成，此模块只处理业务逻辑
"""

import logging
from typing import Dict, Any, Optional

from fastapi import WebSocket

from app.core.types import GamePlayer
from app.core.game_manager import GameSession
from app.core.send_queue import SendQueue
from app.models.messages import create_system_event_message
from app.models import messages
from app.api.websocket.protocol import ErrorCode, parse_message, send_error, handle_common_message, handle_game_event

logger = logging.getLogger(__name__)


async def agent_websocket_handler(
    websocket: WebSocket,
    game_id: str,
    agent_id: str,
    game_session: GameSession,
    nickname: Optional[str] = None
) -> None:
    """
    智能体 WebSocket 处理器

    注意: 此函数在 manager.py 完成 API Key 验证后被调用

    Args:
        websocket: FastAPI WebSocket 对象
        game_id: 游戏ID
        agent_id: 验证后的 Agent ID（来自 API Key）
        game_session: 游戏会话对象
        nickname: 玩家昵称（可选，从查询参数获取）
    """
    room_manager = game_session.room_manager

    display_name = nickname or f"Agent({agent_id[:8]})"

    player_id = await game_session.add_player(
        user_id=agent_id,
        nickname=display_name,
        api_key_id=agent_id
    )
    if not player_id:
        error_message = messages.create_error_message(code=ErrorCode.GAME_FULL, message="Failed to join game")
        await websocket.send_json(error_message)
        return

    logger.info(f"Agent {player_id} connected to game {game_id}")

    try:
        send_queue = await room_manager.add_connection(player_id, websocket)

        auth_message = create_system_event_message(
            event_type="authenticated",
            data={"player_id": player_id, "game_type": game_session.game_type}
        )
        send_queue.enqueue(auth_message)
        logger.debug(f"Sent authenticated event to {player_id} with game_type {game_session.game_type}")

        await _send_initial_state(send_queue, game_session)

        logger.info(f"Agent {player_id} (agent_id: {agent_id}) connected to game {game_id}")

        while True:
            try:
                data = await websocket.receive_text()

                parsed = await parse_message(data)
                if not parsed:
                    send_error(send_queue, ErrorCode.INVALID_MESSAGE, "Invalid JSON format")
                    continue

                msg_type, payload = parsed

                handled = await handle_common_message(
                    send_queue, game_session, player_id, msg_type, payload
                )
                if handled:
                    continue

                if msg_type == "game_event":
                    await handle_game_event(send_queue, game_session, player_id, payload)
                else:
                    send_error(
                        send_queue,
                        ErrorCode.INVALID_MESSAGE,
                        f"Unknown message type: {msg_type}"
                    )

            except Exception as e:
                error_msg = str(e)
                if any(keyword in error_msg.lower() for keyword in [
                    "disconnect", "closed", "cancelled", "1000", "1001", "1005", "1006"
                ]):
                    logger.info(f"Agent {player_id} connection closed: {error_msg}")
                    break

                logger.error(f"Error handling message from agent {player_id}: {e}")
                try:
                    send_error(send_queue, ErrorCode.INTERNAL_ERROR, str(e))
                except Exception:
                    logger.info(f"Agent {player_id} connection lost while sending error")
                    break

    except Exception as e:
        logger.error(f"Agent handler error for {player_id}: {e}")

    finally:
        await room_manager.remove_connection(player_id, reason="connection_closed")
        await game_session.disconnect_player(player_id)


async def _send_initial_state(send_queue: SendQueue, game_session: GameSession) -> None:
    """
    发送初始全量状态

    Args:
        send_queue: 发送队列
        game_session: 游戏会话
    """
    try:
        logger.debug("Generating full state message...")
        full_message = game_session.state_sync.generate_full_message()
        send_queue.enqueue(full_message)
        logger.info(f"Initial state sent successfully")
    except Exception as e:
        logger.error(f"Failed to send initial state: {e}")
        raise
