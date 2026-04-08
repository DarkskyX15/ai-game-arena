"""
游戏管理模块 API

提供游戏列表、创建、启动、销毁功能。
注意：加入/离开游戏已通过 WebSocket 自动处理

新架构说明:
- 添加系统事件管理端点，支持强制暂停、踢出玩家等管理操作
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status

from app.models.user import User
from app.core.game_manager import GameManager, GameSession
from app.api.routes.dependencies import (
    get_current_user,
    get_optional_user,
    require_trusted,
    get_game_manager,
)
from app.api.routes.schemas import (
    GameCreate,
    GameResponse,
    PlayerInfo,
    SystemEventRequest,
    SystemEventResponse,
)
from app.core.constants import APIConstants, GameConstants
from app.utils.id_generator import generate_game_id, generate_player_id

router = APIRouter(prefix="/games")



async def convert_game_response(game: GameSession) -> GameResponse:
    """
    将 GameSession 转换为 GameResponse 响应
    
    Args:
        game: GameSession 对象
        
    Returns:
        GameResponse: 游戏信息响应
    """
    players: List[PlayerInfo] = []
    
    # 直接使用 GamePlayer.nickname 作为用户名，无需查询数据库
    for player in game.players:
        players.append(PlayerInfo(
            user_id=player.user_id,
            username=player.nickname,
            is_connected=player.is_connected
        ))
    
    # 直接使用 GameSession 中保存的 host_username，无需查询数据库
    return GameResponse(
        game_id=game.game_id,
        session_name=game.session_name,
        game_type=game.game_type,
        host_user_id=game.host_user_id,
        host_user=game.host_username,
        status=game.status,
        players=players,
        config=game.config,
        created_at=game.created_at,
        started_at=game.started_at
    )


@router.get("", response_model=List[GameResponse])
async def list_games(
    status: Optional[str] = None,
    game_type: Optional[str] = None,
    skip: int = 0,
    limit: int = APIConstants.DEFAULT_PAGE_SIZE,
    game_manager: GameManager = Depends(get_game_manager)
) -> List[GameResponse]:
    """
    列出游戏
    
    支持分页和按状态、游戏类型过滤，不需要登录即可访问。
    
    Args:
        status: 按状态过滤（waiting/playing/finished），可选
        game_type: 按游戏类型过滤，可选
        skip: 跳过数量，默认 0
        limit: 返回数量，默认 20，最大 100
        
    Returns:
        List[GameResponse]: 游戏列表
    """
    # 限制最大返回数量
    if limit > APIConstants.MAX_PAGE_SIZE:
        limit = APIConstants.MAX_PAGE_SIZE
    
    games = game_manager.list_games(
        status=status,
        game_type=game_type,
        skip=skip,
        limit=limit
    )
    
    return [await convert_game_response(game) for game in games]


@router.post("", response_model=GameResponse, status_code=status.HTTP_201_CREATED)
async def create_game(
    game_data: GameCreate,
    current_user: User = Depends(require_trusted),
    game_manager: GameManager = Depends(get_game_manager)
) -> GameResponse:
    """
    创建游戏
    
    需要 trusted 权限，当前用户自动成为房主并自动加入游戏。
    
    Args:
        game_data: 创建游戏请求
        current_user: 当前用户（必须有 trusted 权限）
        
    Returns:
        GameResponse: 创建的游戏信息
        
    Raises:
        HTTPException: 400 如果游戏类型无效
    """
    # 检查游戏类型是否有效
    if not game_manager.is_game_type_valid(game_data.game_type):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "INVALID_GAME_TYPE",
                "message": "无效的游戏类型",
                "details": None
            }
        )
    
    # 生成 game_id
    game_id = generate_game_id()
    
    # 创建游戏（max_players 已合并到 config 中）
    game_session = await game_manager.create_game(
        game_id=game_id,
        game_type=game_data.game_type,
        config=game_data.config,
        host_user_id=current_user.user_id,
        session_name=game_data.session_name
    )

    # 获取游戏信息
    updated_game = game_manager.get_game(game_id)
    if updated_game is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "INTERNAL_ERROR",
                "message": "创建游戏失败",
                "details": None
            }
        )
    
    return await convert_game_response(updated_game)


@router.get("/{game_id}", response_model=GameResponse)
async def get_game(
    game_id: str,
    game_manager: GameManager = Depends(get_game_manager)
) -> GameResponse:
    """
    获取游戏详情
    
    不需要登录即可访问。
    
    Args:
        game_id: 游戏 ID
        
    Returns:
        GameResponse: 游戏信息
        
    Raises:
        HTTPException: 404 如果游戏不存在
    """
    game = game_manager.get_game(game_id)
    if game is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "GAME_NOT_FOUND",
                "message": "游戏不存在",
                "details": None
            }
        )
    
    return await convert_game_response(game)


# 注意：join_game 和 leave_game 已被移除
# WebSocket 连接建立即自动加入游戏，断开即自动离开
# 参见: backend/app/api/websocket/manager.py


@router.post("/{game_id}/start", response_model=GameResponse)
async def start_game(
    game_id: str,
    current_user: User = Depends(get_current_user),
    game_manager: GameManager = Depends(get_game_manager)
) -> GameResponse:
    """
    启动游戏
    
    只有房主可以启动游戏。
    
    Args:
        game_id: 游戏 ID
        current_user: 当前用户
        
    Returns:
        GameResponse: 更新后的游戏信息
        
    Raises:
        HTTPException: 404 如果游戏不存在
        HTTPException: 403 如果不是房主
        HTTPException: 400 如果游戏状态不是 waiting 或游戏启动失败
    """
    # 检查游戏是否存在
    game = game_manager.get_game(game_id)
    if game is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "GAME_NOT_FOUND",
                "message": "游戏不存在"
            }
        )
    
    # 验证房主
    if game.host_user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "NOT_HOST",
                "message": "只有房主可以启动游戏"
            }
        )
    
    # 检查游戏状态
    if game.status != "waiting":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "GAME_NOT_WAITING",
                "message": "游戏状态不是 waiting"
            }
        )
    
    # 启动游戏
    success, error_result = await game_manager.start_game(game_id)
    
    if not success:
        # 启动失败，返回游戏提供的错误信息
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_result
        )
    
    # 获取更新后的游戏信息
    updated_game = game_manager.get_game(game_id)
    if updated_game is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "INTERNAL_ERROR",
                "message": "启动游戏后获取游戏信息失败"
            }
        )
    
    return await convert_game_response(updated_game)


# 注意：leave_game 已被移除
# WebSocket 断开即自动离开游戏
# 房主可以通过 destroy_game 销毁游戏


@router.delete("/{game_id}", status_code=status.HTTP_204_NO_CONTENT)
async def destroy_game(
    game_id: str,
    current_user: User = Depends(get_current_user),
    game_manager: GameManager = Depends(get_game_manager)
) -> None:
    """
    销毁游戏
    
    只有房主可以销毁游戏。
    
    Args:
        game_id: 游戏 ID
        current_user: 当前用户
        
    Raises:
        HTTPException: 404 如果游戏不存在
        HTTPException: 403 如果不是房主
    """
    # 检查游戏是否存在
    game = game_manager.get_game(game_id)
    if game is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "GAME_NOT_FOUND",
                "message": "游戏不存在",
                "details": None
            }
        )
    
    # 验证房主
    if game.host_user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "NOT_HOST",
                "message": "只有房主可以销毁游戏",
                "details": None
            }
        )
    
    # 销毁游戏
    await game_manager.destroy_game(game_id)


# ========== 系统事件管理端点 ==========

@router.post("/{game_id}/system-event", response_model=SystemEventResponse)
async def send_system_event(
    game_id: str,
    request: SystemEventRequest,
    game_manager: GameManager = Depends(get_game_manager),
    current_user: User = Depends(require_trusted)
) -> SystemEventResponse:
    """
    发送系统控制事件到游戏
    
    用于管理员对游戏进行控制操作，如强制暂停、踢出玩家等。
    需要管理员权限（trusted）。
    
    Args:
        game_id: 游戏ID
        request: 系统事件请求
        game_manager: 游戏管理器
        current_user: 当前用户（需要管理员权限）
        
    Returns:
        SystemEventResponse: 系统事件处理结果
        
    Raises:
        HTTPException: 404 如果游戏不存在
    """
    # 获取游戏会话
    game_session = game_manager.get_game(game_id)
    if not game_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "GAME_NOT_FOUND",
                "message": "游戏不存在",
                "details": None
            }
        )
    
    # 发送系统事件到游戏
    result = await game_session.handle_system_event(
        request.event_type,
        request.data
    )
    
    return SystemEventResponse(
        success=result.get("success", False),
        data=result.get("data"),
        error_code=result.get("error_code"),
        error_message=result.get("error_message")
    )


@router.post("/{game_id}/pause", response_model=SystemEventResponse)
async def pause_game(
    game_id: str,
    reason: str = "admin",
    game_manager: GameManager = Depends(get_game_manager),
    current_user: User = Depends(require_trusted)
) -> SystemEventResponse:
    """
    暂停游戏
    
    需要管理员权限。
    
    Args:
        game_id: 游戏ID
        reason: 暂停原因
        
    Returns:
        SystemEventResponse: 操作结果
    """
    return await send_system_event(
        game_id=game_id,
        request=SystemEventRequest(event_type="force_pause", data={"reason": reason}),
        game_manager=game_manager,
        current_user=current_user
    )


@router.post("/{game_id}/resume", response_model=SystemEventResponse)
async def resume_game(
    game_id: str,
    game_manager: GameManager = Depends(get_game_manager),
    current_user: User = Depends(require_trusted)
) -> SystemEventResponse:
    """
    恢复游戏
    
    需要管理员权限。
    
    Args:
        game_id: 游戏ID
        
    Returns:
        SystemEventResponse: 操作结果
    """
    return await send_system_event(
        game_id=game_id,
        request=SystemEventRequest(event_type="force_resume", data={}),
        game_manager=game_manager,
        current_user=current_user
    )


@router.post("/{game_id}/kick-player", response_model=SystemEventResponse)
async def kick_player(
    game_id: str,
    player_id: str,
    game_manager: GameManager = Depends(get_game_manager),
    current_user: User = Depends(require_trusted)
) -> SystemEventResponse:
    """
    踢出玩家
    
    需要管理员权限。
    
    Args:
        game_id: 游戏ID
        player_id: 要踢出的玩家ID
        
    Returns:
        SystemEventResponse: 操作结果
    """
    return await send_system_event(
        game_id=game_id,
        request=SystemEventRequest(event_type="kick_player", data={"player_id": player_id}),
        game_manager=game_manager,
        current_user=current_user
    )


@router.post("/{game_id}/force-end", response_model=SystemEventResponse)
async def force_end_game(
    game_id: str,
    winner: Optional[str] = None,
    game_manager: GameManager = Depends(get_game_manager),
    current_user: User = Depends(require_trusted)
) -> SystemEventResponse:
    """
    强制结束游戏
    
    需要管理员权限。
    
    Args:
        game_id: 游戏ID
        winner: 指定获胜者（可选）
        
    Returns:
        SystemEventResponse: 操作结果
    """
    return await send_system_event(
        game_id=game_id,
        request=SystemEventRequest(event_type="force_end", data={"winner": winner}),
        game_manager=game_manager,
        current_user=current_user
    )
