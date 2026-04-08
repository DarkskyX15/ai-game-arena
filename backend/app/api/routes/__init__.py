"""
API Routes 模块

包含认证、游戏管理、游戏类型、管理功能、健康检查和文件导入六个子模块。
"""

from fastapi import APIRouter

from app.api.routes.auth import router as auth_router
from app.api.routes.games import router as games_router
from app.api.routes.types import router as types_router
from app.api.routes.admin import router as admin_router
from app.api.routes.health import router as health_router
from app.api.routes.imports import router as imports_router
from app.api.routes.files import router as files_router

from app.core.constants import APIConstants

# 创建主路由
api_router = APIRouter(prefix=APIConstants.API_PREFIX)

# 注册各个子模块路由
api_router.include_router(auth_router, tags=["authentication"])
api_router.include_router(games_router, tags=["games"])
api_router.include_router(types_router, tags=["game-types"])
api_router.include_router(admin_router, tags=["admin"])
api_router.include_router(health_router, tags=["health"])
api_router.include_router(imports_router)
api_router.include_router(files_router)

__all__ = ["api_router"]
