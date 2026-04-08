"""
WebSocket 消息模型定义

使用 Pydantic 定义所有 WebSocket 消息类型，提供：
1. 类型安全 - 编译时检查字段类型
2. 自动验证 - 运行时验证数据格式
3. IDE 支持 - 代码补全和跳转
4. 序列化 - 内置 JSON 转换

设计原则：
- 核心字段（game_id, request_id 等）使用强类型
- 游戏特定字段（action, data 等）保持动态 Dict[str, Any]
- 使用 Literal 类型区分不同消息类型
"""

from typing import Dict, Any, List, Literal, Union, Optional
from pydantic import BaseModel, Field
from datetime import datetime, timezone

# 默认使用 UTC 时间的工厂函数
def _utc_now():
    return datetime.now(timezone.utc)


# ========== 服务端 -> 客户端 消息 ==========

class StateFullPayload(BaseModel):
    """全量状态消息载荷"""
    game_id: str
    state: Dict[str, Any]  # 游戏特定状态，保持动态
    version: int = Field(description="状态版本号，用于增量同步")


class StateFullMessage(BaseModel):
    """全量状态同步消息
    
    使用场景：
    - 客户端首次连接
    - 状态同步出错后的恢复
    """
    type: Literal["state_full"]
    payload: StateFullPayload


class StateDeltaPayload(BaseModel):
    """增量状态消息载荷（JSON Patch 格式）"""
    game_id: str
    patch: List[Dict[str, Any]]  # RFC 6902 JSON Patch
    version: int = Field(description="更新后的状态版本号")


class StateDeltaMessage(BaseModel):
    """增量状态更新消息
    
    使用场景：
    - 状态变化频繁时减少数据传输
    - 客户端已持有基础状态
    """
    type: Literal["state_delta"]
    payload: StateDeltaPayload


class ValidationRequestPayload(BaseModel):
    """状态校验请求消息载荷"""
    game_id: str
    state_hash: str = Field(description="当前状态哈希值（前8位）")
    sync_count: int = Field(description="同步计数器")


class ValidationRequestMessage(BaseModel):
    """状态校验请求消息
    
    使用场景：
    - 定期校验客户端状态一致性
    - 客户端发现不一致时请求全量状态
    """
    type: Literal["validation_request"]
    payload: ValidationRequestPayload


class GameEventPayload(BaseModel):
    """游戏事件消息载荷 - 新架构"""
    game_id: str
    event_type: str = Field(description="事件类型，如 'turn_start', 'game_over'")
    data: Dict[str, Any] = Field(default_factory=dict, description="事件数据，游戏特定")
    target_player_id: Optional[str] = Field(default=None, description="目标玩家ID，None表示广播")
    timestamp: datetime = Field(default_factory=_utc_now, description="事件发生时间")


class GameEventMessage(BaseModel):
    """游戏事件通知消息
    
    使用场景：
    - 回合开始/结束
    - 游戏结束
    - 其他游戏生命周期事件
    """
    type: Literal["game_event"]
    payload: GameEventPayload


class SystemEventPayload(BaseModel):
    """系统事件消息载荷"""
    event_type: str = Field(description="事件类型，如 'player_joined', 'player_left'")
    data: Dict[str, Any] = Field(default_factory=dict, description="事件数据")
    timestamp: datetime = Field(default_factory=_utc_now)


class SystemEventMessage(BaseModel):
    """系统事件通知消息
    
    使用场景：
    - 玩家加入/离开
    - 连接断开
    - 系统错误
    """
    type: Literal["system_event"]
    payload: SystemEventPayload


class ErrorPayload(BaseModel):
    """错误消息载荷"""
    code: str = Field(description="错误码，如 'GAME_NOT_FOUND', 'INVALID_MESSAGE'")
    message: str = Field(description="错误描述")


class ErrorMessage(BaseModel):
    """错误响应消息
    
    使用场景：
    - 消息格式错误
    - 无权操作
    - 游戏不存在
    - 其他错误情况
    """
    type: Literal["error"]
    payload: ErrorPayload


# ========== 客户端 -> 服务端 消息 ==========

class PingPayload(BaseModel):
    """心跳请求载荷"""
    timestamp: float = Field(description="客户端发送时间戳")


class PingMessage(BaseModel):
    """心跳请求消息"""
    type: Literal["ping"]
    payload: PingPayload


class PongPayload(BaseModel):
    """心跳响应载荷"""
    ping_timestamp: float = Field(description="对应 ping 的时间戳")
    server_timestamp: float = Field(description="服务端响应时间戳")


class PongMessage(BaseModel):
    """心跳响应消息"""
    type: Literal["pong"]
    payload: PongPayload


# ========== 联合类型（用于类型注解） ==========

ServerMessage = Union[
    StateFullMessage,
    StateDeltaMessage,
    ValidationRequestMessage,
    GameEventMessage,
    SystemEventMessage,
    PongMessage,
    ErrorMessage,
]
"""服务端发送的消息类型"""

ClientMessage = Union[
    PingMessage,
    GameEventMessage,
]
"""客户端发送的消息类型"""


# ========== 便捷函数 ==========

def parse_message(data: Dict[str, Any]) -> Union[ServerMessage, ClientMessage]:
    """解析消息字典为对应的消息模型
    
    Args:
        data: 消息字典（通常来自 websocket.receive_json()）
        
    Returns:
        对应的消息模型实例
        
    Raises:
        ValueError: 未知的消息类型
        
    Example:
        >>> data = await websocket.receive_json()
        >>> msg = parse_message(data)
        >>> if isinstance(msg, PingMessage):
        ...     print(msg.payload.timestamp)
    """
    msg_type = data.get("type")
    
    # 客户端消息
    if msg_type == "ping":
        return PingMessage.model_validate(data)
    
    # 服务端消息（主要用于测试）
    elif msg_type == "state_full":
        return StateFullMessage.model_validate(data)
    elif msg_type == "state_delta":
        return StateDeltaMessage.model_validate(data)
    elif msg_type == "validation_request":
        return ValidationRequestMessage.model_validate(data)
    elif msg_type == "game_event":
        return GameEventMessage.model_validate(data)
    elif msg_type == "system_event":
        return SystemEventMessage.model_validate(data)
    elif msg_type == "pong":
        return PongMessage.model_validate(data)
    elif msg_type == "error":
        return ErrorMessage.model_validate(data)
    
    raise ValueError(f"Unknown message type: {msg_type}")


def create_state_full_message(
    game_id: str,
    state: Dict[str, Any],
    version: int
) -> Dict[str, Any]:
    """创建全量状态消息（便捷函数）
    
    Args:
        game_id: 游戏ID
        state: 游戏状态
        version: 状态版本
        
    Returns:
        消息字典（可直接 send_json）
    """
    msg = StateFullMessage(
        type="state_full",
        payload=StateFullPayload(
            game_id=game_id,
            state=state,
            version=version
        )
    )
    return msg.model_dump(mode="json")


def create_state_delta_message(
    game_id: str,
    patch: List[Dict[str, Any]],
    version: int
) -> Dict[str, Any]:
    """创建增量状态消息（便捷函数）"""
    msg = StateDeltaMessage(
        type="state_delta",
        payload=StateDeltaPayload(
            game_id=game_id,
            patch=patch,
            version=version
        )
    )
    return msg.model_dump(mode="json")


def create_validation_request_message(
    game_id: str,
    state_hash: str,
    sync_count: int
) -> Dict[str, Any]:
    """创建状态校验请求消息（便捷函数）
    
    Args:
        game_id: 游戏ID
        state_hash: 状态哈希值（前8位）
        sync_count: 同步计数器
        
    Returns:
        消息字典（可直接 send_json）
    """
    msg = ValidationRequestMessage(
        type="validation_request",
        payload=ValidationRequestPayload(
            game_id=game_id,
            state_hash=state_hash,
            sync_count=sync_count
        )
    )
    return msg.model_dump(mode="json")


def create_game_event_message(
    game_id: str,
    event_type: str,
    data: Optional[Dict[str, Any]] = None,
    target_player_id: Optional[str] = None
) -> Dict[str, Any]:
    """创建游戏事件消息（便捷函数）
    
    Args:
        game_id: 游戏ID
        event_type: 事件类型
        data: 事件数据
        target_player_id: 目标玩家ID，None表示广播给所有玩家
        
    Returns:
        消息字典（可直接 send_json）
    """
    msg = GameEventMessage(
        type="game_event",
        payload=GameEventPayload(
            game_id=game_id,
            event_type=event_type,
            data=data or {},
            target_player_id=target_player_id
        )
    )
    return msg.model_dump(mode="json")


def create_system_event_message(
    event_type: str,
    data: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """创建系统事件消息（便捷函数）"""
    msg = SystemEventMessage(
        type="system_event",
        payload=SystemEventPayload(
            event_type=event_type,
            data=data or {}
        )
    )
    return msg.model_dump(mode="json")


def create_error_message(
    code: str,
    message: str
) -> Dict[str, Any]:
    """创建错误消息（便捷函数）"""
    msg = ErrorMessage(
        type="error",
        payload=ErrorPayload(
            code=code,
            message=message
        )
    )
    return msg.model_dump(mode="json")


def create_pong_message() -> Dict[str, Any]:
    """创建心跳响应消息（便捷函数）"""
    msg = PongMessage(
        type="pong",
        payload=PongPayload(
            ping_timestamp=0.0,
            server_timestamp=_utc_now().timestamp()
        )
    )
    return msg.model_dump(mode="json")
