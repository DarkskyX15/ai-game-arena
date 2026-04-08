"""
游戏类型管理模块 API

提供游戏类型列表和配置格式查询功能。
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status

from app.models.user import User
from app.core.game_manager import GameManager
from app.api.routes.dependencies import (
    get_game_manager,
    require_trusted,
)
from app.api.routes.schemas import GameTypeInfo

router = APIRouter(prefix="/types")


@router.get("", response_model=List[str])
async def list_game_types(
    game_manager: GameManager = Depends(get_game_manager),
    current_user: User = Depends(require_trusted)
) -> List[str]:
    """
    获取所有可用的游戏类型列表

    需要 trusted 权限。

    Returns:
        List[str]: 游戏类型标识列表
    """
    return game_manager.list_game_types()


@router.get("/{game_type}/config", response_model=GameTypeInfo)
async def get_game_config_format(
    game_type: str,
    game_manager: GameManager = Depends(get_game_manager),
    current_user: User = Depends(require_trusted)
) -> GameTypeInfo:
    """
    获取指定游戏类型的详细信息

    需要 trusted 权限。

    Args:
        game_type: 游戏类型标识
        game_manager: 游戏管理器实例（依赖注入）

    Returns:
        GameTypeInfo: 游戏类型详细信息（包含名称、描述、版本、配置格式）

    Raises:
        HTTPException: 404 如果游戏类型不存在
    """
    game_info = game_manager.get_game_info(game_type)

    if not game_info:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "GAME_TYPE_NOT_FOUND",
                "message": "游戏类型不存在",
                "details": None
            }
        )

    return GameTypeInfo(
        game_type=game_type,
        name=game_info.get("name", game_type),
        description=game_info.get("description", ""),
        version=game_info.get("version", "unknown"),
        config_format=game_info.get("config", {})
    )
