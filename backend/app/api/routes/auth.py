"""
认证模块 API

提供用户注册、登录、获取当前用户信息、API Key 管理功能。
"""

import time
import secrets
import string
import hmac
import hashlib
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from jose import jwt
import bcrypt

from app.core.database import Database
from app.core.config import settings
from app.core.constants import AuthConstants
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.repositories.api_key_repository import APIKeyRepository
from app.api.routes.dependencies import get_db, get_current_user
from app.api.routes.schemas import (
    UserCreate,
    UserResponse,
    TokenResponse,
    APIKeyCreate,
    APIKeyResponse,
    APIKeyResponseWithoutKey,
)

router = APIRouter(prefix="/auth")


def hash_password(password: str) -> str:
    """
    使用 bcrypt 哈希密码
    
    使用 SHA-256 预哈希处理长密码，避免 bcrypt 72字节限制
    同时防止具有相同前缀的长密码产生相同哈希值
    
    Args:
        password: 明文密码
        
    Returns:
        str: bcrypt 哈希值
    """
    password_bytes = password.encode('utf-8')
    
    # 如果密码超过72字节，使用 SHA-256 预哈希
    # 这样不同长密码即使前缀相同也会产生不同哈希
    if len(password_bytes) > 72:
        password_bytes = hashlib.sha256(password_bytes).digest()
    
    salt = bcrypt.gensalt(rounds=12)
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode('utf-8')


def verify_password(password: str, hashed: str) -> bool:
    """
    验证密码
    
    Args:
        password: 明文密码
        hashed: 存储的哈希值
        
    Returns:
        bool: 验证是否成功
    """
    password_bytes = password.encode('utf-8')
    
    # 同样使用 SHA-256 预哈希处理长密码
    if len(password_bytes) > 72:
        password_bytes = hashlib.sha256(password_bytes).digest()
    
    hashed_bytes = hashed.encode('utf-8')
    return bcrypt.checkpw(password_bytes, hashed_bytes)


def hash_api_key(api_key: str) -> str:
    """
    使用 HMAC-SHA256 哈希 API Key
    
    相同输入始终产生相同输出，支持 O(1) 缓存查找
    
    Args:
        api_key: 原始 API Key
        
    Returns:
        str: HMAC-SHA256 哈希值（hex 格式）
    """
    secret = settings.API_KEY_HMAC_SECRET or settings.JWT_SECRET_KEY
    return hmac.new(
        secret.encode(),
        api_key.encode(),
        hashlib.sha256
    ).hexdigest()


def verify_api_key(api_key: str, key_hash: str) -> bool:
    """
    验证 API Key
    
    Args:
        api_key: 原始 API Key
        key_hash: 存储的哈希值
        
    Returns:
        bool: 验证是否成功
    """
    computed_hash = hash_api_key(api_key)
    return hmac.compare_digest(computed_hash, key_hash)


def create_access_token(user_id: str) -> TokenResponse:
    """
    创建 JWT 访问 Token
    
    Args:
        user_id: 用户 ID
        
    Returns:
        TokenResponse: Token 响应
    """
    now = time.time()
    expire = now + (AuthConstants.JWT_EXPIRE_HOURS * 3600)
    expire_seconds = int(AuthConstants.JWT_EXPIRE_HOURS * 3600)
    
    to_encode = {
        "sub": user_id,
        "exp": expire,
        "iat": now,
        "type": "access"
    }
    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=AuthConstants.JWT_ALGORITHM
    )
    
    return TokenResponse(
        access_token=encoded_jwt,
        expires_in=expire_seconds
    )


def generate_api_key() -> str:
    """
    生成 API Key
    
    Returns:
        str: API Key，格式为 ak_live_<32位随机字符串>
    """
    random_part = ''.join(
        secrets.choice(string.ascii_lowercase + string.digits)
        for _ in range(AuthConstants.API_KEY_LENGTH)
    )
    return f"{AuthConstants.API_KEY_PREFIX}{random_part}"


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    db: Database = Depends(get_db)
) -> UserResponse:
    """
    用户注册
    
    创建新用户，默认角色为 user
    
    Args:
        user_data: 用户注册信息
        
    Returns:
        UserResponse: 用户信息
        
    Raises:
        HTTPException: 400 如果用户名或邮箱已存在
    """
    user_repo = UserRepository(db)
    
    # 检查用户名是否已存在
    existing = await user_repo.get_by_username(user_data.username)
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "USERNAME_EXISTS",
                "message": "用户名已存在",
                "details": None
            }
        )
    
    # 检查邮箱是否已存在
    existing = await user_repo.get_by_email(user_data.email)
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "EMAIL_EXISTS",
                "message": "邮箱已存在",
                "details": None
            }
        )
    
    # 创建用户
    hashed_password = hash_password(user_data.password)
    user = await user_repo.create(
        username=user_data.username,
        email=user_data.email,
        hashed_password=hashed_password,
        role="user"
    )
    
    return UserResponse(
        user_id=user.user_id,
        username=user.username,
        email=user.email,
        role=user.role,
        created_at=user.created_at
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Database = Depends(get_db)
) -> TokenResponse:
    """
    用户登录
    
    使用用户名或邮箱 + 密码登录，返回 JWT Token
    
    Args:
        form_data: OAuth2 表单数据，username 可以是用户名或邮箱
        
    Returns:
        TokenResponse: JWT Token
        
    Raises:
        HTTPException: 401 如果用户名/密码错误
    """
    user_repo = UserRepository(db)
    
    # 尝试按用户名查找
    user = await user_repo.get_by_username(form_data.username)
    
    # 找不到就按邮箱查找
    if user is None:
        from pydantic import EmailStr
        try:
            user = await user_repo.get_by_email(form_data.username)
        except Exception:
            pass
    
    # 验证密码
    if user is None or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "INVALID_CREDENTIALS",
                "message": "用户名或密码错误",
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
    
    return create_access_token(user.user_id)


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: User = Depends(get_current_user)
) -> UserResponse:
    """
    获取当前登录用户信息
    
    Args:
        current_user: 当前用户（通过 JWT 认证
        
    Returns:
        UserResponse: 用户信息
    """
    return UserResponse(
        user_id=current_user.user_id,
        username=current_user.username,
        email=current_user.email,
        role=current_user.role,
        created_at=current_user.created_at
    )


@router.post("/api-keys", response_model=APIKeyResponse, status_code=status.HTTP_201_CREATED)
async def create_api_key(
    key_data: APIKeyCreate,
    current_user: User = Depends(get_current_user),
    db: Database = Depends(get_db)
) -> APIKeyResponse:
    """
    创建新的 API Key
    
    每个用户最多创建 6 个 API Key。创建时返回完整 API Key，之后无法再次获取明文。
    
    Args:
        key_data: API Key 创建信息（名称）
        current_user: 当前用户
        
    Returns:
        APIKeyResponse: API Key 信息（包含明文 key）
        
    Raises:
        HTTPException: 403 如果已达到数量上限
    """
    api_key_repo = APIKeyRepository(db)
    
    # 检查当前用户的 API Key 数量
    count = await api_key_repo.count_by_user_id(current_user.user_id)
    if count >= settings.API_KEY_MAX_PER_USER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "API_KEY_LIMIT_REACHED",
                "message": f"API Key 数量已达上限（最多 {settings.API_KEY_MAX_PER_USER} 个）",
                "details": None
            }
        )
    
    # 生成 API Key
    raw_key = generate_api_key()
    key_hash = hash_api_key(raw_key)
    
    # 创建记录
    api_key = await api_key_repo.create(
        user_id=current_user.user_id,
        key_hash=key_hash,
        name=key_data.name
    )
    
    return APIKeyResponse(
        api_key_id=api_key.api_key_id,
        name=api_key.name,
        key=raw_key,
        created_at=api_key.created_at,
        last_used_at=api_key.last_used_at,
        is_active=api_key.is_active
    )


@router.get("/api-keys", response_model=List[APIKeyResponseWithoutKey])
async def list_api_keys(
    current_user: User = Depends(get_current_user),
    db: Database = Depends(get_db)
) -> List[APIKeyResponseWithoutKey]:
    """
    获取当前用户的所有 API Key（不包含明文 key）
    
    Args:
        current_user: 当前用户
        
    Returns:
        List[APIKeyResponseWithoutKey]: API Key 列表
    """
    api_key_repo = APIKeyRepository(db)
    api_keys = await api_key_repo.list_by_user_id(current_user.user_id)
    
    return [
        APIKeyResponseWithoutKey(
            api_key_id=key.api_key_id,
            name=key.name,
            created_at=key.created_at,
            last_used_at=key.last_used_at,
            is_active=key.is_active
        )
        for key in api_keys
    ]


@router.delete("/api-keys/{api_key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_api_key(
    api_key_id: str,
    current_user: User = Depends(get_current_user),
    db: Database = Depends(get_db)
) -> None:
    """
    删除指定的 API Key
    
    Args:
        api_key_id: API Key 唯一标识
        current_user: 当前用户
        
    Raises:
        HTTPException: 404 如果 API Key 不存在
        HTTPException: 403 如果不是当前用户不是拥有者
    """
    api_key_repo = APIKeyRepository(db)
    
    api_key = await api_key_repo.get_by_api_key_id(api_key_id)
    if api_key is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "API_KEY_NOT_FOUND",
                "message": "API Key 不存在",
                "details": None
            }
        )
    
    if api_key.user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "INSUFFICIENT_PERMISSION",
                "message": "无权删除此 API Key",
                "details": None
            }
        )
    
    await api_key_repo.delete(api_key_id)
