"""
管理模块 API

提供管理员用户管理、游戏管理功能。
只有 admin 用户可以访问这些接口。
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status

from app.models.user import User
from app.core.database import Database
from app.core.game_manager import GameManager
from app.repositories.user_repository import UserRepository
from app.api.routes.dependencies import get_db, require_admin, get_game_manager
from app.api.routes.schemas import (
    UserResponse,
    GameResponse,
    RoleUpdateRequest,
    GameCountResponse,
    UserCountResponse,
)

router = APIRouter(prefix="/admin")


@router.get("/users/count", response_model=UserCountResponse)
async def get_users_count(
    db: Database = Depends(get_db),
    _: User = Depends(require_admin)
) -> UserCountResponse:
    """
    获取用户数量统计（管理员版本）
    
    只有 admin 可以访问，返回用户总数。
    
    Returns:
        UserCountResponse: 用户数量统计
    """
    user_repo = UserRepository(db)
    return UserCountResponse(
        total=await user_repo.count_users()
    )


@router.get("/users", response_model=List[UserResponse])
async def list_users(
    skip: int = 0,
    limit: int = 20,
    db: Database = Depends(get_db),
    _: User = Depends(require_admin)
) -> List[UserResponse]:
    """
    列出所有用户
    
    只有 admin 可以访问。
    
    Args:
        skip: 跳过数量，默认 0
        limit: 返回数量，默认 20
        
    Returns:
        List[UserResponse]: 用户列表
    """
    user_repo = UserRepository(db)
    users = await user_repo.list_users(skip=skip, limit=limit)
    
    return [
        UserResponse(
            user_id=user.user_id,
            username=user.username,
            email=user.email,
            role=user.role,
            created_at=user.created_at
        )
        for user in users
    ]


@router.get("/users/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: str,
    db: Database = Depends(get_db),
    _: User = Depends(require_admin)
) -> UserResponse:
    """
    获取用户详情
    
    只有 admin 可以访问。
    
    Args:
        user_id: 用户 ID
        
    Returns:
        UserResponse: 用户信息
        
    Raises:
        HTTPException: 404 如果用户不存在
    """
    user_repo = UserRepository(db)
    user = await user_repo.get_by_user_id(user_id)
    
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "USER_NOT_FOUND",
                "message": "用户不存在",
                "details": None
            }
        )
    
    return UserResponse(
        user_id=user.user_id,
        username=user.username,
        email=user.email,
        role=user.role,
        created_at=user.created_at
    )


@router.put("/users/{user_id}/role", response_model=UserResponse)
async def update_user_role(
    user_id: str,
    request: RoleUpdateRequest,
    db: Database = Depends(get_db),
    _: User = Depends(require_admin)
) -> UserResponse:
    """
    修改用户角色
    
    只有 admin 可以访问。
    
    Args:
        user_id: 用户 ID
        request: 角色更新请求
        
    Returns:
        UserResponse: 更新后的用户信息
        
    Raises:
        HTTPException: 404 如果用户不存在
        HTTPException: 400 如果角色无效
    """
    # Pydantic 会自动验证 role 是否为 UserRole 枚举值
    user_repo = UserRepository(db)
    user = await user_repo.get_by_user_id(user_id)
    
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "USER_NOT_FOUND",
                "message": "用户不存在",
                "details": None
            }
        )
    
    await user_repo.update_role(user_id, request.role)
    updated_user = await user_repo.get_by_user_id(user_id)
    
    if updated_user is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "INTERNAL_ERROR",
                "message": "更新角色失败",
                "details": None
            }
        )
    
    return UserResponse(
        user_id=updated_user.user_id,
        username=updated_user.username,
        email=updated_user.email,
        role=updated_user.role,
        created_at=updated_user.created_at
    )


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: str,
    db: Database = Depends(get_db),
    _: User = Depends(require_admin)
) -> None:
    """
    删除用户
    
    只有 admin 可以访问。删除用户会级联删除其所有 API Key。
    
    Args:
        user_id: 用户 ID
        
    Raises:
        HTTPException: 404 如果用户不存在
    """
    user_repo = UserRepository(db)
    user = await user_repo.get_by_user_id(user_id)
    
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "USER_NOT_FOUND",
                "message": "用户不存在",
                "details": None
            }
        )
    
    await user_repo.delete(user_id)


@router.get("/games/count", response_model=GameCountResponse)
async def get_games_count(
    game_manager: GameManager = Depends(get_game_manager),
    _: User = Depends(require_admin)
) -> GameCountResponse:
    """
    获取游戏数量统计（管理员版本）
    
    只有 admin 可以访问，返回游戏总数。
    
    Returns:
        GameCountResponse: 游戏数量统计
    """
    return GameCountResponse(
        total=game_manager.count_games()
    )


@router.get("/games", response_model=List[GameResponse])
async def list_all_games(
    status: str = None,
    game_type: str = None,
    skip: int = 0,
    limit: int = 20,
    game_manager: GameManager = Depends(get_game_manager),
    _: User = Depends(require_admin)
) -> List[GameResponse]:
    """
    列出所有游戏（管理员版本）
    
    只有 admin 可以访问，可以查看所有用户的游戏。
    
    Args:
        status: 按状态过滤，可选
        game_type: 按游戏类型过滤，可选
        skip: 跳过数量，默认 0
        limit: 返回数量，默认 20
        
    Returns:
        List[GameResponse]: 游戏列表
    """
    from app.api.routes.games import convert_game_response
    
    games = game_manager.list_games(
        status=status,
        game_type=game_type,
        skip=skip,
        limit=limit
    )
    
    return [await convert_game_response(game) for game in games]


@router.delete("/games/{game_id}", status_code=status.HTTP_204_NO_CONTENT)
async def force_destroy_game(
    game_id: str,
    game_manager: GameManager = Depends(get_game_manager),
    _: User = Depends(require_admin)
) -> None:
    """
    强制销毁游戏
    
    只有 admin 可以访问，可以销毁任意游戏。
    
    Args:
        game_id: 游戏 ID
        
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
    
    await game_manager.destroy_game(game_id)
