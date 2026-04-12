# AI Game Arena 文档中心

> **版本**: v2.0  
> **更新日期**: 2026-04-08

本文档中心包含 AI Game Arena 项目的所有技术文档，按照模块分类组织。

---

## 文档结构

```
docs/
├── backend/          # 后端文档
├── client/           # Python 客户端文档
├── bricks/           # aiga-bricks 包文档
├── frontend/         # 前端文档
├── cookbook/         # 游戏模块开发 Cookbook
├── scripts/          # 脚本文档
├── shared/           # 共享文档
├── DOCUMENTATION_PLAN.md  # 文档编写计划
└── README.md         # 本文档
```

---

## 快速导航

### � 后端文档 (backend/)

后端模块基于 FastAPI + SQLite，负责游戏会话管理、WebSocket 通信、游戏模块加载等核心功能。

| 文档 | 说明 |
|------|------|
| [README.md](backend/README.md) | 后端模块概览 |
| [files-overview.md](backend/files-overview.md) | 后端代码文件目录 |
| [important-systems.md](backend/important-systems.md) | 后端重要系统列表 |

#### 系统文档 (backend/systems/)

| 文档 | 说明 |
|------|------|
| [game-session.md](backend/systems/game-session.md) | GameSession 游戏会话管理系统 |
| [websocket-management.md](backend/systems/websocket-management.md) | WebSocket 连接管理系统 |
| [websocket-protocol.md](backend/systems/websocket-protocol.md) | WebSocket 通信协议 |
| [rest-api.md](backend/systems/rest-api.md) | REST API 系统 |
| [game-loader.md](backend/systems/game-loader.md) | 游戏模块加载系统 |
| [state-sync.md](backend/systems/state-sync.md) | 状态同步系统 |
| [message-bus.md](backend/systems/message-bus.md) | 消息总线系统 |
| [authentication.md](backend/systems/authentication.md) | 认证授权系统 |

---

### 🐍 Python 客户端文档 (client/)

Python 客户端 (aiga-client) 为 AI 代理提供连接游戏服务器的 SDK。

| 文档 | 说明 |
|------|------|
| [README.md](client/README.md) | Python 客户端概览 |
| [files-overview.md](client/files-overview.md) | 客户端代码文件目录 |
| [important-systems.md](client/important-systems.md) | 客户端重要系统列表 |

#### 系统文档 (client/systems/)

| 文档 | 说明 |
|------|------|
| [client-core.md](client/systems/client-core.md) | AgentClientCore 客户端核心系统 |
| [connection-management.md](client/systems/connection-management.md) | WebSocket 连接管理系统 |
| [renderer-system.md](client/systems/renderer-system.md) | Renderer 渲染系统 |
| [state-management.md](client/systems/state-management.md) | 游戏状态管理系统 |
| [event-bus.md](client/systems/event-bus.md) | 事件总线系统 |
| [file-management.md](client/systems/file-management.md) | 文件管理系统 |
| [websocket-protocol.md](client/systems/websocket-protocol.md) | WebSocket 协议实现 |

---

### 🧱 aiga-bricks 文档 (bricks/)

aiga-bricks 是 AIGA 游戏模块开发工具包，定义游戏模块与后端之间的接口契约。

| 文档 | 说明 |
|------|------|
| [README.md](bricks/README.md) | aiga-bricks 概览 |
| [files-overview.md](bricks/files-overview.md) | 包文件目录 |
| [important-systems.md](bricks/important-systems.md) | 重要系统列表 |

#### 系统文档 (bricks/systems/)

| 文档 | 说明 |
|------|------|
| [game-interface.md](bricks/systems/game-interface.md) | GameInterface 抽象基类系统 |

---

### 🖥️ 前端文档 (frontend/)

前端基于 Vue 3 + TypeScript + Element Plus，提供用户界面层。

| 文档 | 说明 |
|------|------|
| [README.md](frontend/README.md) | 前端模块概览 |
| [files-overview.md](frontend/files-overview.md) | 前端代码文件目录 |
| [important-systems.md](frontend/important-systems.md) | 前端重要系统列表 |

#### 系统文档 (frontend/systems/)

| 文档 | 说明 |
|------|------|
| [routing.md](frontend/systems/routing.md) | 路由系统 |
| [state-management.md](frontend/systems/state-management.md) | Pinia 状态管理系统 |
| [api-communication.md](frontend/systems/api-communication.md) | API 通信系统 |
| [websocket.md](frontend/systems/websocket.md) | WebSocket 系统 |
| [visualization.md](frontend/systems/visualization.md) | 游戏可视化系统 |
| [authentication.md](frontend/systems/authentication.md) | 认证系统 |

---

### � 游戏模块开发 Cookbook (cookbook/)

提供创建 AIGA 游戏模块的完整标准操作流程 (SOP)，从游戏规则制定到最终代码实现。

| 文档 | 说明 |
|------|------|
| [README.md](cookbook/README.md) | Cookbook 总览与开发流程 |

#### 第一阶段：游戏设计 (cookbook/01-game-design/)

| 文档 | 说明 |
|------|------|
| [game_rule.md](cookbook/01-game-design/game_rule.md) | 游戏规则制定指南 |
| [game_logic.md](cookbook/01-game-design/game_logic.md) | 运行逻辑拆解指南 |

#### 第二阶段：状态与事件设计 (cookbook/02-state-events/)

| 文档 | 说明 |
|------|------|
| [game_state.md](cookbook/02-state-events/game_state.md) | 游戏状态设计指南 |
| [game_events.md](cookbook/02-state-events/game_events.md) | 游戏事件设计指南 |

#### 第三阶段：接口设计 (cookbook/03-interface-design/)

| 文档 | 说明 |
|------|------|
| [server.md](cookbook/03-interface-design/server.md) | 服务器接口设计指南 |
| [renderer.md](cookbook/03-interface-design/renderer.md) | Renderer 设计指南 |
| [visualizer.md](cookbook/03-interface-design/visualizer.md) | Visualizer 设计指南 |

#### 第四阶段：实现 (cookbook/04-implementation/)

| 文档 | 说明 |
|------|------|
| [README.md](cookbook/04-implementation/README.md) | 游戏模块实现指南 |

---

### � 脚本文档 (scripts/)

后端管理脚本的使用说明。

| 文档 | 说明 |
|------|------|
| [README.md](scripts/README.md) | 脚本文档总览 |
| [aiga.md](scripts/aiga.md) | 游戏模块安装工具 (aiga.py) |
| [create-first-admin.md](scripts/create-first-admin.md) | 创建首个管理员脚本 |

---

### 📦 共享文档 (shared/)

跨模块共享的规范和参考文档。

| 文档 | 说明 |
|------|------|
| [README.md](shared/README.md) | 共享文档总览 |
| [game-config.md](shared/game-config.md) | 游戏配置文件规范 |
| [file-manifest.md](shared/file-manifest.md) | 文件清单格式规范 |
| [json-patch-reference.md](shared/json-patch-reference.md) | JSON Patch 参考 |

---

## 项目架构概览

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
│                    │   Backend    │                        │
│                    │  (FastAPI)   │                        │
│                    └──────────────┘                        │
└─────────────────────────────────────────────────────────────┘
```

---

## 技术栈

| 模块 | 技术 |
|------|------|
| **后端** | FastAPI + SQLite (aiosqlite) + WebSocket |
| **前端** | Vue 3 + TypeScript + Element Plus + Pinia |
| **Python 客户端** | websockets + httpx + jsonpatch |
| **游戏接口** | aiga-bricks (接口契约) |

---

## 阅读建议

### 新成员入门

1. 阅读 [backend/README.md](backend/README.md) 了解后端架构
2. 阅读 [client/README.md](client/README.md) 了解 Python 客户端
3. 阅读 [bricks/README.md](bricks/README.md) 了解游戏模块接口
4. 阅读 [frontend/README.md](frontend/README.md) 了解前端架构

### 后端开发者

1. [backend/README.md](backend/README.md) - 后端总览
2. [backend/systems/game-session.md](backend/systems/game-session.md) - 游戏会话管理
3. [backend/systems/websocket-protocol.md](backend/systems/websocket-protocol.md) - WebSocket 协议
4. [bricks/systems/game-interface.md](bricks/systems/game-interface.md) - 游戏接口规范

### 游戏开发者

1. [cookbook/README.md](cookbook/README.md) - 游戏模块开发 Cookbook
2. [cookbook/01-game-design/game_rule.md](cookbook/01-game-design/game_rule.md) - 游戏规则制定指南
3. [cookbook/02-state-events/game_state.md](cookbook/02-state-events/game_state.md) - 游戏状态设计指南
4. [cookbook/03-interface-design/server.md](cookbook/03-interface-design/server.md) - 服务器接口设计指南
5. [bricks/README.md](bricks/README.md) - aiga-bricks 概览
6. [bricks/systems/game-interface.md](bricks/systems/game-interface.md) - GameInterface 接口
7. [shared/game-config.md](shared/game-config.md) - 游戏配置文件规范
8. [backend/systems/game-loader.md](backend/systems/game-loader.md) - 游戏加载系统

### 客户端开发者

1. [client/README.md](client/README.md) - Python 客户端概览
2. [client/systems/client-core.md](client/systems/client-core.md) - 客户端核心
3. [cookbook/03-interface-design/renderer.md](cookbook/03-interface-design/renderer.md) - Renderer 设计指南
4. [backend/systems/websocket-protocol.md](backend/systems/websocket-protocol.md) - WebSocket 协议

### 前端开发者

1. [frontend/README.md](frontend/README.md) - 前端概览
2. [cookbook/03-interface-design/visualizer.md](cookbook/03-interface-design/visualizer.md) - Visualizer 设计指南
3. [frontend/systems/routing.md](frontend/systems/routing.md) - 路由系统
4. [frontend/systems/state-management.md](frontend/systems/state-management.md) - 状态管理
5. [frontend/systems/api-communication.md](frontend/systems/api-communication.md) - API 通信

---

## 文档维护

- 所有文档采用 Markdown 格式
- 文档应与代码实现保持一致
- 重大架构变更时应更新相关文档
- 新功能开发时应同步编写文档

---

## 相关文件

- [DOCUMENTATION_PLAN.md](./DOCUMENTATION_PLAN.md) - 文档编写计划
- [backend/README.md](backend/README.md) - 后端文档入口
- [client/README.md](client/README.md) - Python 客户端文档入口
- [bricks/README.md](bricks/README.md) - aiga-bricks 文档入口
- [frontend/README.md](frontend/README.md) - 前端文档入口
- [cookbook/README.md](cookbook/README.md) - 游戏模块开发 Cookbook 入口

---

**最后更新**: 2026-04-09