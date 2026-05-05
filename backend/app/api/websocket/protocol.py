"""
WebSocket 通信公共协议工具

提供所有 Handler 共享的消息处理函数，包括：
- 通用消息处理（ping, state_request）
- 错误响应发送
- 消息解析

所有消息格式定义在 app.models.messages 中。

v3.0: 所有发送函数改为接受 SendQueue 而非原始 WebSocket，
     通过 SendQueue.enqueue() 同步入队，保证消息顺序。
"""

import json
import logging
from typing import Dict, Any, Optional, Tuple, TYPE_CHECKING

from app.core.send_queue import SendQueue
from app.models import messages

if TYPE_CHECKING:
    from app.core.game_manager import GameSession

logger = logging.getLogger(__name__)


class ErrorCode:
    """WebSocket 错误码"""

    GAME_NOT_FOUND = "GAME_NOT_FOUND"
    GAME_FULL = "GAME_FULL"
    INVALID_MESSAGE = "INVALID_MESSAGE"
    UNAUTHORIZED = "UNAUTHORIZED"
    INVALID_REQUEST = "INVALID_REQUEST"
    TIMEOUT = "TIMEOUT"
    CONNECTION_ERROR = "CONNECTION_ERROR"
    INTERNAL_ERROR = "INTERNAL_ERROR"


async def handle_common_message(
    send_queue: SendQueue,
    game_session: "GameSession",
    player_id: str,
    msg_type: str,
    payload: Dict[str, Any]
) -> bool:
    """
    处理通用消息（ping, state_request）

    Args:
        send_queue: 发送队列
        game_session: 游戏会话对象
        player_id: 玩家ID
        msg_type: 消息类型
        payload: 消息载荷

    Returns:
        bool: 是否已处理（True=已处理，False=需要进一步处理）
    """
    if msg_type == "ping":
        await handle_ping(send_queue, payload)
        return True

    if msg_type == "state_request":
        await handle_state_request(send_queue, game_session, player_id)
        return True

    return False


async def handle_ping(send_queue: SendQueue, payload: Dict[str, Any]) -> None:
    """
    处理 ping 消息，返回 pong

    Args:
        send_queue: 发送队列
        payload: ping 消息载荷 {timestamp}
    """
    import time

    ping_timestamp = payload.get("timestamp", 0)
    pong_message = {
        "type": "pong",
        "payload": {
            "ping_timestamp": ping_timestamp,
            "server_timestamp": time.time()
        }
    }
    send_queue.enqueue(pong_message)


async def handle_state_request(
    send_queue: SendQueue,
    game_session: "GameSession",
    player_id: str
) -> None:
    """
    处理状态请求，发送全量状态

    Args:
        send_queue: 发送队列
        game_session: 游戏会话对象
        player_id: 玩家ID
    """
    try:
        full_message = game_session.state_sync.generate_full_message()
        send_queue.enqueue(full_message)
    except Exception as e:
        logger.error(f"Failed to send state to {player_id}: {e}")
        send_error(send_queue, ErrorCode.INTERNAL_ERROR, "Failed to get state")


def send_error(send_queue: SendQueue, code: str, message: str) -> None:
    """
    发送错误响应（同步，无 await）

    Args:
        send_queue: 发送队列
        code: 错误码
        message: 错误消息
    """
    error_message = messages.create_error_message(code=code, message=message)
    send_queue.enqueue(error_message)


async def parse_message(data: str) -> Optional[Tuple[str, Dict[str, Any]]]:
    """
    解析 WebSocket 消息

    Args:
        data: 原始消息字符串（JSON）

    Returns:
        tuple: (msg_type, payload) 或 None（解析失败）
    """
    try:
        parsed = json.loads(data)
        msg_type = parsed.get("type")
        payload = parsed.get("payload", {})

        if not msg_type:
            return None

        return msg_type, payload
    except json.JSONDecodeError:
        return None


async def handle_game_event(
    send_queue: SendQueue,
    game_session: "GameSession",
    player_id: str,
    payload: Dict[str, Any]
) -> None:
    """
    处理 game_event 消息（新架构统一入口）

    将 game_event 转发给 Game 处理。

    Args:
        send_queue: 发送队列
        game_session: 游戏会话
        player_id: 玩家ID
        payload: 消息载荷 {event_type, data}
    """
    event_type = payload.get("event_type")
    data = payload.get("data", {})

    if not event_type:
        send_error(
            send_queue,
            ErrorCode.INVALID_MESSAGE,
            "Missing event_type in game_event"
        )
        return

    try:
        await game_session.handle_game_event(player_id, event_type, data)
        logger.debug(f"Game event '{event_type}' handled for {player_id}")
    except Exception as e:
        logger.error(f"Error handling game event '{event_type}' from {player_id}: {e}")
        send_error(
            send_queue,
            ErrorCode.INTERNAL_ERROR,
            f"Failed to process game event: {str(e)}"
        )


def safe_send(send_queue: SendQueue, message: Dict[str, Any]) -> bool:
    """
    安全发送消息（同步，无 await）

    Args:
        send_queue: 发送队列
        message: 消息字典

    Returns:
        bool: 是否入队成功
    """
    return send_queue.enqueue(message)
