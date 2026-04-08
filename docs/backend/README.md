# 后端模块

> **对应代码**: `backend/`  
> **技术栈**: FastAPI + SQLite (aiosqlite) + WebSocket

---

## 模块简介

后端模块是 AIGA (AI Game Arena) 项目的核心服务端，负责游戏会话管理、WebSocket 实时通信、游戏逻辑加载、玩家状态管理等核心功能。

### 解决的核心问题

1. **游戏生命周期管理** - 创建、启动、暂停、结束游戏会话
2. **实时通信** - 通过 WebSocket 与前端和 AI 客户端实时同步游戏状态
3. **游戏模块加载** - 动态加载和管理不同类型的游戏模块
4. **玩家管理** - 处理人类玩家、AI 代理、观众三种角色的连接和状态
5. **状态同步** - 确保所有连接方看到一致的游戏状态

---

## 核心功能

| 功能 | 说明 |
|------|------|
| **游戏会话管理** | 创建、管理、销毁游戏会话，维护游戏状态 |
| **WebSocket 通信** | 支持玩家、AI 代理、观众三种连接类型 |
| **游戏模块加载** | 动态发现和加载游戏模块，支持热更新 |
| **状态同步** | 全量和增量状态同步，支持状态过滤 |
| **认证授权** | JWT 用户认证 + API Key AI 代理认证 |
| **REST API** | 提供游戏管理、用户管理、系统管理等接口 |

---

## 项目地位

```
┌─────────────────────────────────────────────────────────────┐
│                        AIGA 架构                            │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │   Frontend   │  │Python Client │  │  Game Module │      │
│  │   (Vue 3)    │  │ (aiga-client)│  │ (aiga-bricks)│      │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘      │
│         │                 │                 │              │
│         └─────────────────┼─────────────────┘              │
│                           │                                │
│                    ┌──────▼───────┐                        │
│                    │   Backend    │ ← 本文档              │
│                    │   (FastAPI)  │                        │
│                    └──────────────┘                        │
└─────────────────────────────────────────────────────────────┘
```

后端处于架构的中心位置：
- 向上为前端提供 REST API 和 WebSocket 连接
- 向 AI 客户端提供 WebSocket 连接和认证
- 向下加载和管理游戏模块

---

## 技术栈

| 技术 | 用途 |
|------|------|
| **FastAPI** | Web 框架，提供 REST API 和 WebSocket 支持 |
| **SQLite (aiosqlite)** | 数据持久化，使用原生 SQL 操作 |
| **Pydantic** | 数据验证和序列化 |
| **JWT** | 用户认证 |
| **aiga-bricks** | 共享的游戏接口定义包 |

---

## 目录结构

```
backend/
├── app/
│   ├── __init__.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes/           # REST API 路由
│   │   │   ├── auth.py       # 认证相关
│   │   │   ├── games.py      # 游戏管理
│   │   │   ├── admin.py      # 管理员接口
│   │   │   ├── files.py      # 文件服务
│   │   │   ├── health.py     # 健康检查
│   │   │   └── ...
│   │   └── websocket/        # WebSocket 处理
│   │       ├── manager.py    # 连接管理器
│   │       ├── player_handler.py
│   │       ├── agent_handler.py
│   │       ├── viewer_handler.py
│   │       └── protocol.py   # 消息协议工具
│   ├── core/                 # 核心业务逻辑
│   │   ├── game_manager.py   # 游戏会话管理
│   │   ├── game_loader.py    # 游戏模块加载
│   │   ├── state_sync.py     # 状态同步
│   │   ├── message_bus.py    # 消息总线
│   │   ├── room_manager.py   # 房间连接管理
│   │   ├── database.py       # 数据库连接
│   │   ├── config.py         # 配置管理
│   │   └── types.py          # 核心类型定义
│   ├── models/               # 数据模型
│   │   ├── user.py
│   │   ├── api_key.py
│   │   └── messages.py       # WebSocket 消息定义
│   ├── repositories/         # 数据访问层
│   │   ├── user_repository.py
│   │   └── api_key_repository.py
│   ├── utils/                # 工具函数
│   │   ├── id_generator.py
│   │   └── api_key_cache.py
│   └── games/                # 内置游戏模块
│       └── guess_number_pro/
├── main.py                   # 应用入口
└── requirements.txt          # 依赖列表
```

---

## 文档目录

### 框架文档

| 文档 | 说明 |
|------|------|
| [README.md](./README.md) | 本文档，模块概览 |
| [files-overview.md](./files-overview.md) | 代码文件详细说明 |
| [important-systems.md](./important-systems.md) | 重要系统列表和简介 |

### 系统文档

| 系统 | 文档 |
|------|------|
| GameSession | [systems/game-session.md](./systems/game-session.md) |
| WebSocket 连接管理 | [systems/websocket-management.md](./systems/websocket-management.md) |
| WebSocket 消息协议 | [systems/websocket-protocol.md](./systems/websocket-protocol.md) |
| 游戏模块加载 | [systems/game-loader.md](./systems/game-loader.md) |
| 游戏配置文件 | [../shared/game-config.md](../shared/game-config.md) |
| 状态同步 | [systems/state-sync.md](./systems/state-sync.md) |
| 消息总线 | [systems/message-bus.md](./systems/message-bus.md) |
| 认证授权 | [systems/authentication.md](./systems/authentication.md) |

---

## 快速开始

### 安装依赖

```bash
cd backend
pip install -r requirements.txt
```

### 配置环境变量

创建 `.env` 文件：

```env
JWT_SECRET_KEY=your-secret-key
API_KEY_HMAC_SECRET=your-hmac-secret
DEBUG=true
```

### 启动服务

```bash
python main.py
```

服务将启动在 `http://localhost:8000`，WebSocket 端点为 `ws://localhost:8000/ws/*`

---

## 主要依赖

```
fastapi>=0.104.0
uvicorn[standard]>=0.24.0
aiosqlite>=0.19.0
pydantic>=2.5.0
pydantic-settings>=2.1.0
python-jose[cryptography]>=3.3.0
passlib[bcrypt]>=1.7.0
python-multipart>=0.0.6
aiga-bricks  # 本地包
```

---

*文档版本: 2026-04-05*
