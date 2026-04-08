# 后端文件概览

> 详细说明后端各代码文件的功能和相互引用关系

---

## 文件目录总览

```
backend/
├── main.py                      # 应用入口
├── app/
│   ├── api/
│   │   ├── routes/              # REST API 路由
│   │   │   ├── __init__.py      # 路由聚合
│   │   │   ├── auth.py          # 认证接口
│   │   │   ├── games.py         # 游戏管理接口
│   │   │   ├── admin.py         # 管理员接口
│   │   │   ├── files.py         # 文件服务
│   │   │   ├── health.py        # 健康检查
│   │   │   ├── imports.py       # 游戏模块导入
│   │   │   ├── schemas.py       # API 请求/响应模型
│   │   │   ├── types.py         # 路由层类型定义
│   │   │   └── dependencies.py  # 依赖注入
│   │   └── websocket/           # WebSocket 处理
│   │       ├── __init__.py
│   │       ├── manager.py       # WebSocket 连接管理器
│   │       ├── player_handler.py # 玩家连接处理器
│   │       ├── agent_handler.py # AI 代理连接处理器
│   │       ├── viewer_handler.py # 观众连接处理器
│   │       └── protocol.py      # 消息协议工具
│   ├── core/                    # 核心业务逻辑
│   │   ├── __init__.py
│   │   ├── game_manager.py      # 游戏会话管理
│   │   ├── game_loader.py       # 游戏模块加载
│   │   ├── state_sync.py        # 状态同步
│   │   ├── message_bus.py       # 消息总线
│   │   ├── room_manager.py      # 房间连接管理
│   │   ├── database.py          # 数据库连接
│   │   ├── config.py            # 配置管理
│   │   ├── constants.py         # 常量定义
│   │   └── types.py             # 核心类型定义
│   ├── models/                  # 数据模型
│   │   ├── __init__.py
│   │   ├── user.py              # 用户模型
│   │   ├── api_key.py           # API Key 模型
│   │   └── messages.py          # WebSocket 消息模型
│   ├── repositories/            # 数据访问层
│   │   ├── __init__.py
│   │   ├── user_repository.py   # 用户数据访问
│   │   └── api_key_repository.py # API Key 数据访问
│   └── utils/                   # 工具函数
│       ├── __init__.py
│       ├── id_generator.py      # ID 生成器
│       └── api_key_cache.py     # API Key 缓存
└── tests/                       # 测试目录
```

---

## Core 模块文件

### game_manager.py
**功能**: 游戏会话管理，核心中的核心

**主要职责**:
- `GameManager` 类: 全局单例，管理所有游戏会话
- `GameSession` 类: 管理单个游戏的生命周期
- 游戏创建、销毁、查询
- 玩家加入、移除、断线处理

**被引用**:
- `main.py` - 创建全局实例
- `api/routes/games.py` - REST API 调用
- `api/websocket/manager.py` - WebSocket 连接处理
- `api/websocket/*_handler.py` - 各类连接处理器

**引用**:
- `aiga_bricks.GameInterface` - 游戏接口
- `core.types.GamePlayer` - 玩家类型
- `core.state_sync.StateSync` - 状态同步
- `core.room_manager.RoomManager` - 房间管理
- `core.message_bus.MessageBus` - 消息总线

---

### game_loader.py
**功能**: 游戏模块动态加载

**主要职责**:
- 扫描 `app/games/` 目录发现游戏模块
- 解析 `game.json` 配置文件
- 动态导入游戏类
- 管理游戏注册表

**被引用**:
- `core.game_manager.py` - 加载游戏模块

**引用**:
- `aiga_bricks.GameInterface` - 验证游戏类实现

---

### game.json (游戏配置文件)
**功能**: 游戏模块的配置文件

**位置**: `game-modules/{game_module_name}/game.json`

**主要职责**:
- 定义游戏基本信息（type, name, description, version）
- 定义可配置参数（config 字段）
- 指定前端渲染文件（files.client）
- 指定后端代码文件（files.backend）
- 提供游戏元数据（extra 字段）

**配置项类型**:
- `int` / `float` - 数值类型（支持 slider、enum 模式）
- `str` - 字符串类型（支持 enum 模式）
- `bool` - 布尔类型
- `group` - 分组类型（支持嵌套）

**参考示例**:
- `game-modules/guess_number/game.json` - 猜数字游戏配置

**详细文档**: [game-config.md](../shared/game-config.md)

---

### state_sync.py
**功能**: 游戏状态同步

**主要职责**:
- `StateSync` 类: 管理状态广播
- 全量状态同步 (`state_full`)
- 增量状态更新 (`state_delta`)
- 状态过滤（不同角色看到不同状态）

**被引用**:
- `core.game_manager.GameSession` - 状态同步

**引用**:
- `core.room_manager.RoomManager` - 获取连接发送状态

---

### message_bus.py
**功能**: 后端组件间事件发布/订阅

**主要职责**:
- `MessageBus` 类: 事件总线
- `Event` 类: 事件数据模型
- `EventType` 枚举: 预定义事件类型
- 支持特定类型订阅和通配符订阅

**被引用**:
- `core.game_manager.GameManager` - 发布游戏生命周期事件
- `core.room_manager.RoomManager` - 发布玩家连接事件

**说明**: 目前主要用于发布事件，无订阅者（预留扩展点）

---

### room_manager.py
**功能**: 房间内的 WebSocket 连接管理

**主要职责**:
- `RoomManager` 类: 管理单个游戏房间的所有连接
- 维护 player_id 到 WebSocket 的映射
- 处理连接添加、移除
- 广播消息到房间内所有连接

**被引用**:
- `core.game_manager.GameSession` - 每个会话一个 RoomManager

**引用**:
- `core.message_bus.MessageBus` - 发布玩家连接事件

---

### database.py
**功能**: SQLite 数据库连接

**主要职责**:
- `Database` 类: 异步数据库连接包装
- 使用 `aiosqlite` 进行原生 SQL 操作
- 提供 `execute`, `fetch_one`, `fetch_all` 方法
- 初始化数据库表结构

**被引用**:
- `main.py` - 初始化数据库
- `repositories/*_repository.py` - 数据访问

---

### config.py
**功能**: 应用配置管理

**主要职责**:
- `Settings` 类: Pydantic Settings 配置
- 从环境变量和 `.env` 文件读取配置
- 支持路径解析（相对/绝对路径）

**配置项**:
- `DATABASE_PATH` - 数据库路径
- `JWT_SECRET_KEY` - JWT 密钥
- `API_KEY_HMAC_SECRET` - API Key HMAC 密钥
- `STATIC_FILES_DIR` - 静态文件目录
- `GAMES_REGISTRY_PATH` - 游戏注册表路径

**被引用**: 几乎所有模块都通过 `from app.core.config import settings` 使用

---

### constants.py
**功能**: 常量定义

**主要职责**:
- `AuthConstants` - 认证相关常量
- `APIConstants` - API 相关常量
- `GameConstants` - 游戏相关常量

---

### types.py
**功能**: 核心类型定义

**主要职责**:
- `GamePlayer` 类: 游戏玩家数据模型
  - `player_id`: 玩家唯一标识（p_/a_/v_ 前缀）
  - `user_id`: 关联的用户 ID
  - `nickname`: 玩家昵称
  - `is_connected`: WebSocket 连接状态
  - `api_key_id`: Agent 使用的 API Key ID
  - `joined_at`: 加入时间

**注意**: 房主身份通过 `GameSession.host_user_id` 判断，不在 `GamePlayer` 中存储

---

## API 模块文件

### routes/__init__.py
**功能**: REST API 路由聚合

**主要职责**:
- 创建 `APIRouter` 实例
- 聚合所有子路由
- 导出 `api_router` 供 `main.py` 使用

**引用**:
- `routes/auth.py`, `routes/games.py`, `routes/admin.py` 等

---

### routes/games.py
**功能**: 游戏管理 REST API

**端点**:
- `GET /games` - 获取游戏列表
- `POST /games` - 创建游戏
- `GET /games/{game_id}` - 获取游戏详情
- `POST /games/{game_id}/start` - 开始游戏
- `POST /games/{game_id}/destroy` - 销毁游戏
- `POST /games/{game_id}/system-event` - 发送系统事件

**引用**:
- `core.game_manager.GameManager`
- `api.routes.schemas` - 请求/响应模型
- `api.routes.dependencies` - 依赖注入

---

### routes/auth.py
**功能**: 认证相关接口

**端点**:
- `POST /auth/register` - 用户注册
- `POST /auth/login` - 用户登录
- `POST /auth/logout` - 用户登出
- `GET /auth/me` - 获取当前用户信息

**引用**:
- `repositories.user_repository` - 用户数据操作
- `models.user` - 用户模型

---

### routes/admin.py
**功能**: 管理员接口

**端点**:
- 用户管理（列表、禁用、删除）
- API Key 管理（创建、撤销、列表）

**引用**:
- `repositories.user_repository`
- `repositories.api_key_repository`

---

### routes/schemas.py
**功能**: API 请求/响应 Pydantic 模型

**主要模型**:
- `GameCreate` - 创建游戏请求
- `GameResponse` - 游戏信息响应
- `PlayerInfo` - 玩家信息
- `SystemEventRequest/Response` - 系统事件请求/响应
- `UserCreate/Response` - 用户相关

---

### routes/dependencies.py
**功能**: FastAPI 依赖注入

**主要依赖**:
- `get_current_user` - 获取当前登录用户（JWT）
- `get_optional_user` - 可选用户认证
- `require_admin` / `require_trusted` - 权限检查
- `get_game_manager` - 获取 GameManager 实例

---

### websocket/manager.py
**功能**: WebSocket 连接管理器（入口）

**主要职责**:
- `register_websocket_routes()` - 注册 WebSocket 路由
- 连接身份验证（API Key / JWT）
- 分发连接到对应 Handler

**端点**:
- `/ws/agent/{game_id}` - AI 代理连接
- `/ws/player/{game_id}` - 玩家连接
- `/ws/viewer/{game_id}` - 观众连接

**引用**:
- `*_handler.py` - 各类连接处理器
- `utils.api_key_cache` - API Key 验证

---

### websocket/player_handler.py
**功能**: 玩家 WebSocket 连接处理

**主要职责**:
- 处理人类玩家的 WebSocket 连接
- 玩家认证和加入游戏
- 消息转发到游戏逻辑

---

### websocket/agent_handler.py
**功能**: AI 代理 WebSocket 连接处理

**主要职责**:
- 处理 AI 代理的 WebSocket 连接
- API Key 认证
- 代理加入游戏
- 消息转发

---

### websocket/viewer_handler.py
**功能**: 观众 WebSocket 连接处理

**主要职责**:
- 处理观众（只读）连接
- 观众认证
- 只接收状态更新，不能发送游戏事件

---

### websocket/protocol.py
**功能**: WebSocket 消息协议工具

**主要职责**:
- `ErrorCode` - 错误码定义
- `handle_common_message()` - 处理通用消息（ping, state_request）
- `send_error()` - 发送错误响应
- 消息解析辅助函数

---

## 数据层文件

### models/user.py
**功能**: 用户数据模型

**主要职责**:
- `User` dataclass: 用户实体
- `UserRole` 枚举: 用户角色（user/trusted/admin）

---

### models/api_key.py
**功能**: API Key 数据模型

**主要职责**:
- `APIKey` dataclass: API Key 实体
- 包含 key_hash, owner_id, permissions 等字段

---

### models/messages.py
**功能**: WebSocket 消息 Pydantic 模型

**主要职责**:
- 所有 WebSocket 消息类型的 Pydantic 模型
- `StateFullMessage`, `StateDeltaMessage`
- `GameEventMessage`, `SystemEventMessage`
- `PingMessage`, `PongMessage`, `ErrorMessage`
- `parse_message()` - 消息解析函数

---

### repositories/user_repository.py
**功能**: 用户数据访问

**主要职责**:
- 用户 CRUD 操作
- 用户名/邮箱查询
- 密码验证

**引用**:
- `core.database.db` - 数据库连接
- `models.user` - 用户模型

---

### repositories/api_key_repository.py
**功能**: API Key 数据访问

**主要职责**:
- API Key CRUD 操作
- 通过 key_hash 查询
- 权限验证

**引用**:
- `core.database.db` - 数据库连接
- `models.api_key` - API Key 模型

---

## 工具模块文件

### utils/id_generator.py
**功能**: ID 生成器

**主要职责**:
- `generate_game_id()` - 生成游戏 ID（g_ 前缀）
- `generate_player_id()` - 生成玩家 ID（p_ 前缀）
- `generate_agent_id()` - 生成代理 ID（a_ 前缀）
- `generate_viewer_id()` - 生成观众 ID（v_ 前缀）

---

### utils/api_key_cache.py
**功能**: API Key 缓存

**主要职责**:
- `APIKeyCache` 抽象基类
- `MemoryAPIKeyCache` 内存缓存实现
- 高性能 API Key 验证（避免每次查询数据库）
- `get_api_key_cache()` - 获取缓存实例

---

## 文件引用关系图

```
main.py
├── api.routes.api_router
│   ├── routes.auth
│   ├── routes.games ────────┐
│   ├── routes.admin         │
│   └── ...                  │
├── api.websocket.manager    │
│   ├── player_handler ──────┤
│   ├── agent_handler ───────┤
│   └── viewer_handler ──────┤
└── core.game_manager ◄──────┼──────┐
    ├── GameSession          │      │
    │   ├── room_manager ◄───┘      │
    │   ├── state_sync              │
    │   └── game (GameInterface) ◄──┘
    └── game_loader ────────────────┘

repositories/*
└── core.database

utils/*
└── core.config.settings
```

---

*文档版本: 2026-04-05*
