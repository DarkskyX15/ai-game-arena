"""
系统常量定义

定义所有全局常量，包括认证、游戏、API 相关常量。
"""


class AuthConstants:
    """认证相关常量"""
    JWT_EXPIRE_HOURS = 1                    # JWT Token 过期时间（小时）
    JWT_ALGORITHM = "HS256"                 # JWT 加密算法
    JWT_SECRET_KEY_ENV = "JWT_SECRET_KEY"   # 环境变量名
    
    API_KEY_PREFIX = "ak_live_"             # API Key 前缀
    API_KEY_LENGTH = 32                     # API Key 随机部分长度
    
    PASSWORD_MIN_LENGTH = 8                 # 密码最小长度
    PASSWORD_MAX_LENGTH = 128               # 密码最大长度
    
    USERNAME_MIN_LENGTH = 3                 # 用户名最小长度
    USERNAME_MAX_LENGTH = 32                # 用户名最大长度


class GameConstants:
    """游戏相关常量"""
    PLAYER_ID_PREFIX = "p_"                 # 人类玩家 ID 前缀
    AGENT_ID_PREFIX = "a_"                  # Agent ID 前缀
    VIEWER_ID_PREFIX = "v_"                 # Viewer ID 前缀
    
    PLAYER_ID_RANDOM_LENGTH = 16             # player_id 随机部分长度
    GAME_ID_PREFIX = "g_"                   # 游戏 ID 前缀
    GAME_ID_RANDOM_LENGTH = 12              # game_id 随机部分长度
    
    DEFAULT_MAX_PLAYERS = 2                 # 默认最大玩家数
    DEFAULT_GAME_TIMEOUT = 30               # 默认行动超时时间（秒）


class APIConstants:
    """API 相关常量"""
    DEFAULT_PAGE_SIZE = 20                  # 默认分页大小
    MAX_PAGE_SIZE = 100                     # 最大分页大小
    API_VERSION = "v1"                      # API 版本
    API_PREFIX = f"/api/{API_VERSION}"      # API 前缀
