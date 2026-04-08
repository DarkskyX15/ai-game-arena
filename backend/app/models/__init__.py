"""
模型模块

包含所有数据模型定义。
"""

from .messages import (
    # 服务端 -> 客户端
    StateFullPayload,
    StateFullMessage,
    StateDeltaPayload,
    StateDeltaMessage,
    ValidationRequestPayload,
    ValidationRequestMessage,
    GameEventPayload,
    GameEventMessage,
    SystemEventPayload,
    SystemEventMessage,
    ErrorPayload,
    ErrorMessage,
    
    # 客户端 -> 服务端
    PingPayload,
    PingMessage,
    PongPayload,
    PongMessage,
    
    # 联合类型
    ServerMessage,
    ClientMessage,
)
from .user import User
from .api_key import APIKey

__all__ = [
    # 消息模型
    "StateFullPayload",
    "StateFullMessage",
    "StateDeltaPayload",
    "StateDeltaMessage",
    "ValidationRequestPayload",
    "ValidationRequestMessage",
    "GameEventPayload",
    "GameEventMessage",
    "SystemEventPayload",
    "SystemEventMessage",
    "ErrorPayload",
    "ErrorMessage",
    "PingPayload",
    "PingMessage",
    "PongPayload",
    "PongMessage",
    "ServerMessage",
    "ClientMessage",
    # 数据模型
    "User",
    "APIKey",
]
