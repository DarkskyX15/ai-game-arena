"""
Pydantic 数据模型定义

定义所有 API 请求和响应的 Pydantic 模型。
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, EmailStr, Field

from app.models.user import UserRole
from app.core.constants import AuthConstants


class UserCreate(BaseModel):
    """用户注册请求"""
    username: str = Field(
        ...,
        min_length=AuthConstants.USERNAME_MIN_LENGTH,
        max_length=AuthConstants.USERNAME_MAX_LENGTH,
        description="用户名"
    )
    email: EmailStr = Field(..., description="邮箱地址")
    password: str = Field(
        ...,
        min_length=AuthConstants.PASSWORD_MIN_LENGTH,
        max_length=AuthConstants.PASSWORD_MAX_LENGTH,
        description="密码"
    )


class UserResponse(BaseModel):
    """用户信息响应"""
    user_id: str = Field(..., description="用户唯一标识")
    username: str = Field(..., description="用户名")
    email: EmailStr = Field(..., description="邮箱地址")
    role: UserRole = Field(..., description="用户角色")
    created_at: datetime = Field(..., description="创建时间")


class TokenResponse(BaseModel):
    """Token 响应"""
    access_token: str = Field(..., description="JWT Access Token")
    token_type: str = Field(default="bearer", description="Token 类型")
    expires_in: int = Field(..., description="过期时间（秒）")


class APIKeyCreate(BaseModel):
    """创建 API Key 请求"""
    name: str = Field(..., min_length=1, max_length=64, description="API Key 名称")


class APIKeyResponse(BaseModel):
    """API Key 响应（包含完整 key，仅创建时返回）"""
    api_key_id: str = Field(..., description="API Key 唯一标识")
    name: str = Field(..., description="API Key 名称")
    key: str = Field(..., description="原始 API Key（仅返回一次）")
    created_at: datetime = Field(..., description="创建时间")
    last_used_at: Optional[datetime] = Field(None, description="最后使用时间")
    is_active: bool = Field(..., description="是否激活")


class APIKeyResponseWithoutKey(BaseModel):
    """API Key 列表响应（不包含 key）"""
    api_key_id: str = Field(..., description="API Key 唯一标识")
    name: str = Field(..., description="API Key 名称")
    created_at: datetime = Field(..., description="创建时间")
    last_used_at: Optional[datetime] = Field(None, description="最后使用时间")
    is_active: bool = Field(..., description="是否激活")


class PlayerInfo(BaseModel):
    """玩家信息（用于游戏列表，不包含 player_id）"""
    user_id: str = Field(..., description="关联的用户 ID")
    username: str = Field(..., description="用户名")
    is_connected: bool = Field(..., description="是否已连接 WebSocket")


class GameCreate(BaseModel):
    """创建游戏请求
    
    注意：max_players 已合并到 config 中，应在 config 中指定。
    示例: config={"max_players": 2, "other_setting": "value"}
    """
    game_type: str = Field(..., description="游戏类型")
    config: Dict[str, Any] = Field(default_factory=dict, description="游戏配置")
    session_name: Optional[str] = Field(default=None, description="会话名称（可选，默认为'房主名's 游戏类型'）")


class GameResponse(BaseModel):
    """游戏信息响应"""
    game_id: str = Field(..., description="游戏唯一标识")
    session_name: str = Field(..., description="会话名称")
    game_type: str = Field(..., description="游戏类型")
    host_user_id: str = Field(..., description="房主用户 ID")
    host_user: str = Field(..., description="房主用户名")
    status: str = Field(..., description="游戏状态：waiting/playing/finished")
    players: List[PlayerInfo] = Field(..., description="玩家列表")
    config: Dict[str, Any] = Field(..., description="游戏配置")
    created_at: datetime = Field(..., description="创建时间")
    started_at: Optional[datetime] = Field(None, description="开始时间")


class HealthCheckResponse(BaseModel):
    """健康检查响应"""
    status: str = Field(..., description="健康状态")
    timestamp: datetime = Field(..., description="当前时间戳")
    version: str = Field(..., description="服务版本")


class ReadinessCheckResponse(BaseModel):
    """就绪检查响应"""
    ready: bool = Field(..., description="是否就绪")
    checks: Dict[str, str] = Field(..., description="各项检查结果")


class RoleUpdateRequest(BaseModel):
    """修改用户角色请求"""
    role: UserRole = Field(..., description="新角色：user/trusted/admin")


class ErrorDetail(BaseModel):
    """统一错误响应细节"""
    code: str = Field(..., description="错误码")
    message: str = Field(..., description="错误描述")
    details: Optional[Dict[str, Any]] = Field(None, description="额外细节")


class ErrorResponse(BaseModel):
    """统一错误响应"""
    detail: ErrorDetail = Field(..., description="错误细节")


class GameTypeInfo(BaseModel):
    """游戏类型信息"""
    game_type: str = Field(..., description="游戏类型标识")
    name: str = Field(..., description="游戏显示名称")
    description: str = Field(default="", description="游戏描述")
    version: str = Field(..., description="游戏版本")
    config_format: Dict[str, Any] = Field(default_factory=dict, description="配置格式定义")


class SystemEventRequest(BaseModel):
    """系统事件请求"""
    event_type: str = Field(..., description="系统事件类型")
    data: Dict[str, Any] = Field(default_factory=dict, description="事件数据")


class SystemEventResponse(BaseModel):
    """系统事件响应"""
    success: bool = Field(..., description="是否成功")
    data: Optional[Dict[str, Any]] = Field(default=None, description="成功时的数据")
    error_code: Optional[str] = Field(default=None, description="失败时的错误码")
    error_message: Optional[str] = Field(default=None, description="失败时的错误信息")


class GameCountResponse(BaseModel):
    """游戏数量统计响应"""
    total: int = Field(..., description="游戏总数")


class UserCountResponse(BaseModel):
    """用户数量统计响应"""
    total: int = Field(..., description="用户总数")


# ==================== Imports 模块 ====================

class FileInfo(BaseModel):
    """文件信息"""
    type: str = Field(..., description="文件类型")
    hash_name: str = Field(..., description="哈希文件名")
    real_path: str = Field(..., description="原始文件路径")
    hash: str = Field(..., description="文件哈希值")
    size: int = Field(..., description="文件大小（字节）")


class ImportManifest(BaseModel):
    """导入清单响应"""
    game_type: str = Field(..., description="游戏类型标识")
    version: str = Field(..., description="游戏版本号")
    files: List[FileInfo] = Field(..., description="文件列表")


class VersionResponse(BaseModel):
    """版本响应"""
    game_type: str = Field(..., description="游戏类型标识")
    version: str = Field(..., description="游戏版本号")
