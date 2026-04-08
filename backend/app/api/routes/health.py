"""
健康检查模块 API

提供服务健康检查和就绪检查功能。
不需要认证即可访问。
"""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from app.core.database import Database

from app.api.routes.schemas import (
    HealthCheckResponse,
    ReadinessCheckResponse
)
from app.core.game_manager import GameManager, get_game_manager
from app.api.routes.dependencies import get_db

router = APIRouter(prefix="/health")

# 服务版本
VERSION = "1.0.0"


@router.get("", response_model=HealthCheckResponse)
async def health_check() -> HealthCheckResponse:
    """
    健康检查
    
    检查服务是否正常运行。
    
    Returns:
        HealthCheckResponse: 健康状态
    """
    return HealthCheckResponse(
        status="healthy",
        timestamp=datetime.now(timezone.utc),
        version=VERSION
    )


@router.get("/ready", response_model=ReadinessCheckResponse)
async def readiness_check(
    db: Database = Depends(get_db),
    game_manager: GameManager = Depends(get_game_manager)
) -> ReadinessCheckResponse:
    """
    就绪检查
    
    检查服务是否就绪，可以处理请求。
    检查数据库连接和 GameManager 状态。
    
    Returns:
        ReadinessCheckResponse: 就绪状态
    """
    checks = {}
    all_ready = True
    
    # 检查数据库连接
    try:
        await db.execute("SELECT 1")
        checks["database"] = "ok"
    except Exception:
        checks["database"] = "error"
        all_ready = False
    
    # 检查 GameManager
    try:
        # 简单检查 GameManager 是否初始化
        if game_manager is not None:
            checks["game_manager"] = "ok"
        else:
            checks["game_manager"] = "error"
            all_ready = False
    except Exception:
        checks["game_manager"] = "error"
        all_ready = False
    
    return ReadinessCheckResponse(
        ready=all_ready,
        checks=checks
    )
