"""
依赖注入定义

定义所有 API 需要的依赖，包括数据库会话、当前用户获取、权限检查等。
"""

from jose import JWTError, jwt
from typing import AsyncGenerator, Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, SecurityScopes

from app.models.user import User
from app.core.config import settings
from app.core.database import Database
from app.core.constants import AuthConstants
from app.repositories.user_repository import UserRepository


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/login", auto_error=False)


async def get_db() -> AsyncGenerator[Database, None]:
    """
    获取数据库会话
    
    使用 asynccontextmanager 确保会话正确关闭
    
    Yields:
        Database: 数据库会话
    """
    from app.core.database import db
    yield db


async def get_current_user(
    security_scopes: SecurityScopes,
    token: Optional[str] = Depends(oauth2_scheme),
    db: Database = Depends(get_db)
) -> User:
    """
    通过 JWT Token 获取当前用户
    
    Args:
        security_scopes: 安全范围（用于权限检查）
        token: JWT Token
        db: 数据库会话
        
    Returns:
        User: 当前用户
        
    Raises:
        HTTPException: 401 如果 Token 无效或过期
    """
    if token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "INVALID_CREDENTIALS",
                "message": "未提供认证信息",
                "details": None
            }
        )
    
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[AuthConstants.JWT_ALGORITHM]
        )
        user_id: str = payload.get("sub")
        if user_id is None:
            raise JWTError("Missing sub claim")
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "INVALID_TOKEN",
                "message": "Token 无效或已过期",
                "details": None
            }
        )
    
    user_repo = UserRepository(db)
    user = await user_repo.get_by_user_id(user_id)
    
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "INVALID_CREDENTIALS",
                "message": "用户不存在",
                "details": None
            }
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "INVALID_CREDENTIALS",
                "message": "用户已被禁用",
                "details": None
            }
        )
    
    # 权限检查
    if security_scopes.scopes:
        required_role = security_scopes.scopes[0]
        if user.role != required_role and user.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "code": "INSUFFICIENT_PERMISSION",
                    "message": f"需要 {required_role} 权限",
                    "details": None
                }
            )
    
    return user


async def get_optional_user(
    token: Optional[str] = Depends(oauth2_scheme),
    db: Database = Depends(get_db)
) -> Optional[User]:
    """
    获取当前用户（可选，用于不需要登录的接口）
    
    Args:
        token: JWT Token
        db: 数据库会话
        
    Returns:
        Optional[User]: 当前用户，如果未提供 Token 或 Token 无效则返回 None
    """
    if token is None:
        return None
    
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[AuthConstants.JWT_ALGORITHM]
        )
        user_id: str = payload.get("sub")
        if user_id is None:
            return None
    except JWTError:
        return None
    
    user_repo = UserRepository(db)
    user = await user_repo.get_by_user_id(user_id)
    
    if user is None or not user.is_active:
        return None
    
    return user


def require_trusted(current_user: User = Depends(get_current_user)) -> User:
    """
    需要 trusted 或更高权限
    
    Args:
        current_user: 当前用户
        
    Returns:
        User: 当前用户
        
    Raises:
        HTTPException: 403 如果权限不足
    """
    if current_user.role not in ("trusted", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "INSUFFICIENT_PERMISSION",
                "message": "需要 trusted 权限才能创建游戏",
                "details": None
            }
        )
    return current_user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """
    需要 admin 权限
    
    Args:
        current_user: 当前用户
        
    Returns:
        User: 当前用户
        
    Raises:
        HTTPException: 403 如果权限不足
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "INSUFFICIENT_PERMISSION",
                "message": "需要 admin 权限",
                "details": None
            }
        )
    return current_user


def get_game_manager() -> "GameManager":
    """
    获取 GameManager 实例
    
    从 main 模块获取已初始化的 GameManager 实例。
    确保在应用启动后才调用此依赖。
    
    Returns:
        GameManager: 游戏管理器实例
        
    Raises:
        HTTPException: 503 如果 GameManager 尚未初始化
    """
    from fastapi import HTTPException
    import main
    
    if main.game_manager is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "SERVICE_NOT_READY",
                "message": "游戏服务尚未就绪",
                "details": None
            }
        )
    return main.game_manager
