"""
WebSocket 连接管理器

统一入口，负责：
1. 注册 FastAPI WebSocket 路由
2. 身份验证（API Key / JWT）
3. 分发连接到对应的 Handler

身份验证策略：
- Agent: API Key（通过 Sec-WebSocket-Protocol 头部或查询参数）
- Player/Viewer: JWT（通过 Cookie、查询参数或子协议）
"""

import logging
import re
from typing import Optional, Dict
from urllib.parse import parse_qs

from fastapi import FastAPI, WebSocket

from app.core.config import settings
from app.core.constants import AuthConstants
from app.core.game_manager import GameManager, GameSession
from app.utils.api_key_cache import get_api_key_cache
from app.api.websocket.agent_handler import agent_websocket_handler
from app.api.websocket.player_handler import player_websocket_handler
from app.api.websocket.viewer_handler import viewer_websocket_handler
from app.utils.id_generator import generate_player_id
from app.api.websocket.protocol import ErrorCode
from app.models import messages

logger = logging.getLogger(__name__)

# 全局 GameManager 实例（将在 register_websocket_routes 时设置）
_game_manager: Optional[GameManager] = None


def register_websocket_routes(app: FastAPI, game_manager: GameManager) -> None:
    """
    注册 WebSocket 路由到 FastAPI 应用

    Args:
        app: FastAPI 应用实例
        game_manager: 游戏管理器实例
    """
    global _game_manager
    _game_manager = game_manager

    @app.websocket("/ws/agent/{game_id}")
    async def agent_websocket(websocket: WebSocket, game_id: str) -> None:
        """
        智能体 WebSocket 端点

        流程：
        1. 接受连接
        2. 提取并验证 API Key，获取 api_key_id
        3. 提取 nickname（可选，从查询参数）
        4. 验证游戏存在
        5. 通过 api_key_id 查找或创建 player_id
        6. 进入 Handler 处理

        注意：
        - player_id 不暴露在 URL 中，而是通过 API Key 查找
        - nickname 从查询参数获取，用于在游戏中显示
        """
        logger.info(f"WebSocket connection attempt for game {game_id}")
        logger.info(f"Client: {websocket.client}")
        logger.info(f"URL: {websocket.url}")
        await websocket.accept()
        logger.info(f"WebSocket accepted for game {game_id}")

        # 提取 API Key
        api_key = await _extract_api_key(websocket)
        if not api_key:
            await _send_auth_error(websocket, "API Key required")
            return

        # 验证 API Key，获取 api_key_id 和关联的 player_id
        api_key_data = await _validate_api_key(api_key)
        if not api_key_data:
            await _send_auth_error(websocket, "Invalid API Key")
            return

        api_key_id = api_key_data["api_key_id"]
        user_id = api_key_data["user_id"]

        # 验证游戏存在
        game_session = await _get_game_session(websocket, game_id)
        if not game_session:
            return

        # 提取 nickname（可选）
        nickname = await _extract_nickname(websocket)
        logger.info(f"Agent nickname: {nickname or 'not provided'}")

        # 进入 Handler（player_id 创建由 GameSession.add_player 处理）
        await agent_websocket_handler(websocket, game_id, api_key_id, game_session, nickname)

    @app.websocket("/ws/player/{game_id}")
    async def player_websocket(websocket: WebSocket, game_id: str) -> None:
        """
        玩家 WebSocket 端点

        流程：
        1. 接受连接
        2. 提取并验证 JWT，获取 user_id
        3. 验证游戏存在
        4. 通过 user_id 查找或创建 player_id（WebSocket 连接即加入游戏）
        5. 进入 Handler 处理

        注意：
        - player_id 不暴露在 URL 中，而是通过 JWT 的 user_id 从游戏会话中查找
        - WebSocket 连接建立即自动加入游戏，无需单独调用 join API
        - WebSocket 断开即自动离开游戏
        """
        await websocket.accept()

        # 提取 JWT Token
        token = await _extract_jwt_token(websocket)
        if not token:
            await _send_auth_error(websocket, "JWT Token required")
            return

        # 验证 JWT
        user_id = await _validate_jwt_token(token)
        if not user_id:
            await _send_auth_error(websocket, "Invalid or expired JWT Token")
            return

        # 验证游戏存在
        game_session = await _get_game_session(websocket, game_id)
        if not game_session:
            return

        # 提取 nickname（可选）
        nickname = await _extract_nickname(websocket)
        logger.info(f"Player nickname: {nickname or 'not provided'}")

        # 进入 Handler（player_id 创建由 GameSession.add_player 处理）
        await player_websocket_handler(websocket, game_id, user_id, game_session)

    @app.websocket("/ws/viewer/{game_id}")
    async def viewer_websocket(websocket: WebSocket, game_id: str) -> None:
        """
        观看者 WebSocket 端点

        流程：
        1. 接受连接
        2. 提取并验证 JWT，获取 user_id
        3. 验证游戏存在
        4. 生成 viewer_id（随机，与 agent/player 统一格式）
        5. 进入 Handler 处理

        注意：viewer_id 不暴露在 URL 中
        """
        await websocket.accept()

        # 提取 JWT Token
        token = await _extract_jwt_token(websocket)
        if not token:
            await _send_auth_error(websocket, "JWT Token required")
            return

        # 验证 JWT
        user_id = await _validate_jwt_token(token)
        if not user_id:
            await _send_auth_error(websocket, "Invalid or expired JWT Token")
            return

        # 验证游戏存在
        game_session = await _get_game_session(websocket, game_id)
        if not game_session:
            return

        # 生成 viewer_id（与 agent/player 统一使用 generate_player_id）
        viewer_id = generate_player_id("v_")

        # 进入 Handler
        await viewer_websocket_handler(websocket, game_id, viewer_id, user_id, game_session)

    logger.info("WebSocket routes registered")


# ========== API Key 验证（Agent） ==========

async def _validate_api_key(api_key: str) -> Optional[dict[str, str]]:
    """
    验证 API Key（使用 HMAC-SHA256 + O(1) 缓存）

    Args:
        api_key: API Key 字符串

    Returns:
        dict[str, str]: 包含 api_key_id 和 user_id 的字典如果验证成功
        None: 验证失败
    """
    # 提取 key 的标识部分（用于日志）
    key_prefix = api_key[:8] if len(api_key) >= 8 else api_key
    logger.info(f"Validating API Key: {key_prefix}...")

    # 使用缓存验证（O(1) 查找）
    cache = get_api_key_cache()
    result = await cache.validate(api_key)

    if result:
        return {
            "api_key_id": result.api_key_id,
            "user_id": result.user_id
        }

    logger.warning(f"API Key not found or invalid: {key_prefix}...")
    return None


async def _extract_api_key(websocket: WebSocket) -> Optional[str]:
    """
    从 WebSocket 连接中提取 API Key

    尝试从以下位置提取：
    1. Sec-WebSocket-Protocol 头部（格式: apikey-<key>）
    2. 查询参数 api_key

    Args:
        websocket: WebSocket 对象

    Returns:
        str: API Key 如果找到
        None: 未找到
    """
    logger.info(f"Extracting API key from WebSocket connection...")
    logger.info(f"Headers: {dict(websocket.headers)}")
    logger.info(f"Query string: {websocket.scope.get('query_string', b'')}")
    
    # 方案1: 从 Sec-WebSocket-Protocol 头部提取
    protocols = websocket.headers.get("sec-websocket-protocol", "")
    logger.info(f"Sec-WebSocket-Protocol: {protocols}")
    for protocol in protocols.split(","):
        protocol = protocol.strip()
        if protocol.startswith("apikey-"):
            key = protocol[7:]  # 提取 key
            logger.info(f"Found API key in Sec-WebSocket-Protocol: {key[:8]}...")
            return key

    # 方案2: 从查询参数提取
    query_string = websocket.scope.get("query_string", b"").decode("utf-8")
    logger.info(f"Query string decoded: {query_string}")
    if query_string:
        params = parse_qs(query_string)
        logger.info(f"Parsed params: {params}")
        if "api_key" in params:
            key = params["api_key"][0]
            logger.info(f"Found API key in query params: {key[:8]}...")
            return key

    logger.warning("No API key found in WebSocket connection")
    return None


async def _extract_nickname(websocket: WebSocket) -> Optional[str]:
    """
    从 WebSocket 连接中提取 nickname

    从查询参数提取：
    - nickname: 玩家昵称（可选）

    安全过滤：
    - 移除可能导致注入的特殊字符
    - 只允许字母、数字、中文、常用符号
    - 限制长度 32 字符

    Args:
        websocket: WebSocket 对象

    Returns:
        str: 过滤后的 nickname
        None: 未找到或过滤后为空
    """
    query_string = websocket.scope.get("query_string", b"").decode("utf-8")
    if query_string:
        params = parse_qs(query_string)
        if "nickname" in params:
            nickname = params["nickname"][0].strip()
            if nickname:
                # 过滤危险字符：防止 XSS、SQL 注入、路径遍历等
                # 允许的字符：字母、数字、中文、空格、常用符号 - _ . ~
                # 移除：< > " ' \ / | & ; $ ` { } [ ] ( ) % * ? # @ ! ^ = + \n \t \r
                nickname = re.sub(r'[<>:"\'\\/|&;$`{}\[\]()%*?#@!^=+\n\t\r]', '', nickname)
                
                # 限制长度 32 字符
                nickname = nickname[:32]
                
                # 过滤后检查是否为空
                if nickname:
                    logger.info(f"Found nickname in query params: {nickname}")
                    return nickname

    return None


# ========== JWT 验证（Player/Viewer） ==========

async def _validate_jwt_token(token: str) -> Optional[str]:
    """
    验证 JWT Token

    使用与 REST API 相同的验证逻辑：
    1. 解码 JWT
    2. 验证签名
    3. 检查过期时间
    4. 返回 user_id

    Args:
        token: JWT Token 字符串

    Returns:
        str: 对应的 user_id 如果验证成功
        None: 验证失败
    """
    from jose import JWTError, jwt

    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[AuthConstants.JWT_ALGORITHM]
        )
        user_id: str = payload.get("sub")
        if user_id is None:
            logger.warning("JWT validation failed: missing sub claim")
            return None

        logger.debug(f"JWT validation successful: user_id={user_id[:8]}...")
        return user_id
    except JWTError as e:
        logger.warning(f"JWT validation failed: {e}")
        return None


async def _extract_jwt_token(websocket: WebSocket) -> Optional[str]:
    """
    从 WebSocket 连接中提取 JWT Token

    尝试从以下位置提取（按优先级）：
    1. Cookie: access_token
    2. 查询参数: token
    3. Sec-WebSocket-Protocol 头部: jwt-<token>

    Args:
        websocket: WebSocket 对象

    Returns:
        str: JWT Token 如果找到
        None: 未找到
    """
    # 方案1: 从 Cookie 提取
    cookie_header = websocket.headers.get("cookie", "")
    if cookie_header:
        for cookie in cookie_header.split(";"):
            cookie = cookie.strip()
            if cookie.startswith("access_token="):
                return cookie[13:]  # 提取 token

    # 方案2: 从查询参数提取
    query_string = websocket.scope.get("query_string", b"").decode("utf-8")
    if query_string:
        params = parse_qs(query_string)
        if "token" in params:
            return params["token"][0]

    # 方案3: 从 WebSocket 子协议提取
    protocols = websocket.headers.get("sec-websocket-protocol", "")
    for protocol in protocols.split(","):
        protocol = protocol.strip()
        if protocol.startswith("jwt-"):
            return protocol[4:]  # 提取 token

    return None


# ========== 通用函数 ==========

async def _get_game_session(
    websocket: WebSocket,
    game_id: str
) -> Optional[GameSession]:
    """
    获取游戏会话

    Args:
        websocket: WebSocket 对象
        game_id: 游戏ID

    Returns:
        GameSession: 成功返回游戏会话
        None: 失败（已发送错误并关闭连接）
    """
    if _game_manager is None:
        await _send_auth_error(websocket, "Game manager not initialized")
        return None

    game_session = _game_manager.get_game(game_id)
    if not game_session:
        await _send_auth_error(websocket, f"Game not found: {game_id}")
        return None

    return game_session


# 注意: _get_or_create_player_id 和 _get_or_create_agent_player_id 已删除
# 玩家创建和重连逻辑现在由 GameSession.add_player() 统一处理
# Handler 中直接调用 game_session.add_player() 即可


async def _send_auth_error(websocket: WebSocket, message: str) -> None:
    """
    发送认证错误并关闭连接

    注意: 此时尚未创建 SendQueue，直接使用 WebSocket 发送。
    由于连接刚建立没有任何并发发送，不存在顺序竞争问题。

    Args:
        websocket: WebSocket 对象
        message: 错误消息
    """
    error_message = messages.create_error_message(code=ErrorCode.UNAUTHORIZED, message=message)
    await websocket.send_json(error_message)
    try:
        await websocket.close(code=1008, reason=message)
    except Exception:
        pass
