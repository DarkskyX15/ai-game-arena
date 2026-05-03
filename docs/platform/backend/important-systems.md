# 后端重要系统

> 本文档介绍后端模块包含的重要系统，包括各系统的功能、地位及相互关系

---

## 一、系统总览

后端模块包含以下重要系统：

| 系统 | 功能简介 | 地位 | 涉及文件 |
|------|---------|------|---------|
| [GameSession 系统](#21-gamesession-系统) | 管理单个游戏会话的生命周期 | 核心系统 | `core/game_manager.py` |
| [WebSocket 连接管理](#22-websocket-连接管理) | 处理玩家/AI/观众的 WebSocket 连接 | 核心系统 | `api/websocket/manager.py`, `*_handler.py` |
| [WebSocket 消息协议](#23-websocket-消息协议) | 定义 WebSocket 通信的消息格式 | 核心系统 | `models/messages.py`, `api/websocket/protocol.py` |
| [REST API 端点](#24-rest-api-端点) | 提供 HTTP REST API 接口 | 核心系统 | `api/routes/games.py`, `admin.py`, `files.py`, `imports.py`, `health.py` |
| [游戏模块加载](#25-游戏模块加载) | 动态加载游戏逻辑模块 | 基础系统 | `core/game_loader.py` |
| [游戏配置文件](#26-游戏配置文件) | 定义游戏模块的配置格式和字段 | 配置规范 | `game-modules/{game}/game.json` |
| [状态同步](#27-状态同步) | 游戏状态的广播和同步 | 核心系统 | `core/state_sync.py` |
| [消息总线](#28-消息总线) | 后端组件间事件发布/订阅机制 | 核心系统 | `core/message_bus.py` |
| [认证授权](#29-认证授权) | API Key 和 JWT 认证 | 基础系统 | `api/routes/auth.py`, `utils/api_key_cache.py` |

---

## 二、各系统简介

### 2.1 GameSession 系统

**功能概述**：GameSession 是后端的核心系统，负责管理单个游戏会话的完整生命周期。它协调游戏逻辑、玩家管理、状态同步等多个子系统，是游戏运行的核心容器。

**核心职责**：

- 游戏会话创建与销毁
- 玩家加入、离开、断线处理
- 游戏状态管理（waiting/playing/paused/ended）
- 调用游戏逻辑（通过 GameInterface）
- 管理房间连接
- 触发状态同步

**在模块中的地位**：GameSession 是后端架构的中心枢纽，所有游戏相关操作都围绕它展开。它聚合了状态同步、房间管理、游戏逻辑等多个组件，为游戏运行提供统一的环境。

**涉及代码文件**：`backend/app/core/game_manager.py`

**详细文档**：[game-session.md](systems/game-session.md)

---

### 2.2 WebSocket 连接管理

**功能概述**：WebSocket 连接管理系统处理玩家、AI 代理、观众三种类型的 WebSocket 连接。它负责连接的建立、认证、消息路由和断开处理，是客户端与服务器实时通信的桥梁。

**核心职责**：

- 统一入口路由（`manager.py`）
- 玩家连接处理（`player_handler.py`）
- AI 代理连接处理（`agent_handler.py`）
- 观众连接处理（`viewer_handler.py`）
- 连接身份验证（API Key / JWT）
- 消息转发到游戏逻辑

**在模块中的地位**：作为实时通信的核心组件，WebSocket 连接管理直接关系到用户体验和系统稳定性。它需要处理高并发连接，同时保证消息的低延迟传输。

**涉及代码文件**：

- `backend/app/api/websocket/manager.py`
- `backend/app/api/websocket/player_handler.py`
- `backend/app/api/websocket/agent_handler.py`
- `backend/app/api/websocket/viewer_handler.py`

**详细文档**：[websocket-management.md](systems/websocket-management.md)

---

### 2.3 WebSocket 消息协议

**功能概述**：WebSocket 消息协议定义了客户端与服务端之间的通信格式。它使用 Pydantic 模型提供类型安全的消息定义，包括全量状态同步、增量状态更新、游戏事件、系统事件等多种消息类型。

**核心职责**：

- 定义服务端到客户端消息（state_full, state_delta, game_event, system_event, pong, error）
- 定义客户端到服务端消息（ping, game_event）
- 提供消息解析函数
- 定义错误码枚举

**在模块中的地位**：消息协议是通信的基础，定义了系统各组件之间交互的「语言」。统一的协议设计使得前端、Python 客户端都能正确解析和构造消息。

**涉及代码文件**：

- `backend/app/models/messages.py`
- `backend/app/api/websocket/protocol.py`

**详细文档**：[websocket-protocol.md](systems/websocket-protocol.md)

---

### 2.4 REST API 端点

**功能概述**：REST API 端点提供 HTTP 风格的接口，用于游戏管理、用户认证、管理员操作、文件服务等功能。与 WebSocket 的实时通信不同，REST API 适用于请求-响应模式的场景。

**核心职责**：

- 游戏 API（`games.py`）：游戏列表、创建、启动、销毁
- 管理员 API（`admin.py`）：用户管理、API Key 管理
- 认证 API（`auth.py`）：用户注册、登录、登出
- 文件 API（`files.py`）：文件上传、下载、管理
- 导入 API（`imports.py`）：游戏模块导入
- 健康检查（`health.py`）：系统健康状态

**在模块中的地位**：REST API 是系统管理的主要入口，提供了游戏配置、用户管理等非实时操作的能力。它是 WebSocket 通信的重要补充。

**涉及代码文件**：

- `backend/app/api/routes/games.py`
- `backend/app/api/routes/admin.py`
- `backend/app/api/routes/auth.py`
- `backend/app/api/routes/files.py`
- `backend/app/api/routes/imports.py`
- `backend/app/api/routes/health.py`
- `backend/app/api/routes/schemas.py`
- `backend/app/api/routes/dependencies.py`

**详细文档**：[rest-api.md](systems/rest-api.md)

---

### 2.5 游戏模块加载

**功能概述**：游戏模块加载系统负责发现、加载和管理游戏模块。它扫描指定目录，解析游戏配置文件（game.json），动态导入游戏类，确保游戏模块符合标准接口。

**核心职责**：

- 扫描 `app/games/` 目录发现游戏
- 解析 `game.json` 配置文件
- 动态导入游戏类
- 验证游戏类实现 GameInterface
- 管理游戏注册表

**在模块中的地位**：作为基础系统，游戏模块加载使得系统具备了可扩展性。开发者可以添加新的游戏模块而无需修改核心代码，实现了游戏与平台的解耦。

**涉及代码文件**：`backend/app/core/game_loader.py`

**详细文档**：[game-loader.md](systems/game-loader.md)

---

### 2.6 游戏配置文件

**功能概述**：游戏配置文件（`game.json`）定义了游戏模块的元数据、配置项和文件结构。它是游戏模块与平台之间的契约，确保平台能够正确加载和运行游戏。

**核心职责**：

- 定义游戏基本信息（名称、描述、版本）
- 定义可配置参数（`config` 字段）
- 指定前端渲染文件（`files.client`）
- 指定后端代码文件（`files.backend`）
- 提供游戏元数据（作者、许可证等）

**在模块中的地位**：游戏配置文件是游戏模块的入口点。`GameLoader` 通过解析 `game.json` 来了解如何加载游戏，前端通过它来了解如何渲染游戏界面。统一的配置格式使得游戏开发更加规范。

**涉及代码文件**：

- `game-modules/{game_module_name}/game.json` - 游戏配置文件
- `backend/app/core/game_loader.py` - 解析配置

**参考示例**：

- `game-modules/guess_number/game.json` - 猜数字游戏配置

**详细文档**：[game-config.md](../shared/game-config.md)

---

### 2.7 状态同步

**功能概述**：状态同步系统负责在游戏状态发生变化时，将最新状态广播给所有连接的客户端。它支持全量同步和增量同步两种模式，并提供角色过滤功能，确保不同角色看到不同范围的状态。

**核心职责**：

- 全量状态同步（state_full）
- 增量状态更新（state_delta）
- 状态版本管理
- 角色过滤（不同角色看到不同状态）
- 状态哈希校验

**在模块中的地位**：状态同步是游戏实时性的保障。它需要高效地处理频繁的状态更新，同时保证所有客户端最终达到一致的状态。

**涉及代码文件**：`backend/app/core/state_sync.py`

**详细文档**：[state-sync.md](systems/state-sync.md)

---

### 2.8 消息总线

**功能概述**：消息总线是后端组件间的发布-订阅系统，提供了事件驱动的通信机制。它允许组件之间松耦合地传递游戏生命周期事件、玩家事件等，而无需直接依赖。

**核心职责**：

- 事件发布（publish）
- 事件订阅（subscribe）
- 支持特定类型订阅和通配符订阅
- 异步事件处理

**在模块中的地位**：消息总线是系统可扩展性的关键。它预留了扩展点，允许后续添加日志记录、监控、分析等功能，而无需修改核心业务代码。

**涉及代码文件**：`backend/app/core/message_bus.py`

**详细文档**：[message-bus.md](systems/message-bus.md)

---

### 2.9 认证授权

**功能概述**：认证授权系统提供用户认证和 API Key 管理功能。它支持 JWT 令牌认证（用于人类用户）和 API Key 认证（用于 AI 代理），并通过缓存机制提高认证性能。

**核心职责**：

- 用户注册与登录
- JWT 令牌生成与验证
- API Key 生成与验证
- API Key 缓存（高性能验证）
- 权限控制（user/trusted/admin）

**在模块中的地位**：作为基础系统，认证授权是系统安全的基石。它确保只有经过授权的用户和 AI 代理才能访问游戏资源。

**涉及代码文件**：

- `backend/app/api/routes/auth.py`
- `backend/app/utils/api_key_cache.py`
- `backend/app/models/api_key.py`

**详细文档**：[authentication.md](systems/authentication.md)

---

## 三、系统间关系

后端各系统之间的协作关系如下：

```
                                    ┌─────────────────┐
                                    │   REST API      │
                                    │  (games/admin)  │
                                    └────────┬────────┘
                                             │
                                             ▼
┌─────────────┐    ┌─────────────┐    ┌─────────────────┐
│   前端      │◄──►│  WebSocket  │◄──►│   GameSession   │
│  Python SDK │    │  连接管理   │    │   (核心容器)    │
└─────────────┘    └──────┬──────┘    ├─────────────────┤
                          │           │  - 游戏逻辑      │
                          │           │  - 玩家管理      │
                          │           │  - 状态同步      │
                          │           │  - 房间管理      │
                          ▼           └────────┬────────┘
                   ┌─────────────┐              │
                   │ 消息协议    │              │
                   │ (messages) │              │
                   └─────────────┘              │
                                             ▼
                                    ┌─────────────────┐
                                    │   GameLoader    │
                                    │  (游戏加载)      │
                                    └────────┬────────┘
                                             │
                                             ▼
                                    ┌─────────────────┐
                                    │  GameInterface  │
                                    │  (aiga-bricks)  │
                                    └─────────────────┘

认证授权系统（左侧独立服务）：
┌─────────────┐    ┌─────────────┐
│  API Key   │◄──►│  JWT 认证   │
│   缓存      │    │  (用户)     │
└─────────────┘    └─────────────┘

消息总线（右侧独立服务）：
┌─────────────┐
│ MessageBus  │ ◄── 发布游戏生命周期事件（预留扩展点）
└─────────────┘
```

**关键协作流程**：

1. **游戏创建流程**：REST API 接收创建请求 → GameManager 创建 GameSession → GameLoader 加载游戏模块 → GameSession 注册回调

2. **玩家加入流程**：WebSocket 连接认证 → Handler 验证身份 → GameSession.add_player() → 触发状态同步

3. **游戏运行流程**：客户端发送动作 → Handler 转发 → GameSession 处理 → 调用 GameInterface → 更新状态 → StateSync 广播

4. **状态同步流程**：游戏状态变化 → GameSession 触发回调 → StateSync 计算差异 → 广播给所有连接

---

## 四、文档导航

各系统的详细文档链接：

| 文档 | 说明 |
|------|------|
| [game-session.md](systems/game-session.md) | GameSession 系统详细文档 |
| [websocket-management.md](systems/websocket-management.md) | WebSocket 连接管理详细文档 |
| [websocket-protocol.md](systems/websocket-protocol.md) | WebSocket 消息协议详细文档 |
| [rest-api.md](systems/rest-api.md) | REST API 端点详细文档 |
| [game-loader.md](systems/game-loader.md) | 游戏模块加载详细文档 |
| [game-config.md](../shared/game-config.md) | 游戏配置文件详细文档 |
| [state-sync.md](systems/state-sync.md) | 状态同步详细文档 |
| [message-bus.md](systems/message-bus.md) | 消息总线详细文档 |
| [authentication.md](systems/authentication.md) | 认证授权详细文档 |

---

*文档版本: 2026-04-05*
