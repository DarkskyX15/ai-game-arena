# Frontend

> AIGA 前端模块 - 基于 Vue 3 + TypeScript + Element Plus 的用户界面层

---

## 模块简介

**Frontend** 是 AIGA (AI Game Arena) 项目的用户界面层，提供游戏大厅、游戏房间、用户管理等功能界面。它是用户与系统交互的入口，通过 REST API 和 WebSocket 与后端服务通信。

### 核心功能

| 功能 | 说明 |
|------|------|
| **游戏大厅** | 浏览、筛选、创建游戏房间 |
| **游戏房间** | 参与游戏对战、观看游戏 |
| **用户管理** | 登录、注册、个人资料管理 |
| **管理后台** | 游戏管理、用户管理、系统监控 |
| **游戏可视化** | 动态加载和渲染游戏可视化组件 |

### 项目地位

```
┌─────────────────────────────────────────────────────────┐
│                      AIGA 架构                           │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  ┌─────────────┐         ┌─────────────┐               │
│  │   Frontend  │◄───────►│   Backend   │               │
│  │   (本模块)   │  HTTP   │   (后端服务) │               │
│  │             │  WS     │             │               │
│  └─────────────┘         └──────┬──────┘               │
│         │                       │                       │
│         │                       │                       │
│         │              ┌────────┴────────┐              │
│         │              │                 │              │
│         │         ┌────┴────┐      ┌────┴────┐         │
│         │         │  Game   │      │  Game   │         │
│         │         │ Module 1│      │ Module 2│         │
│         │         └─────────┘      └─────────┘         │
│         │                                              │
│         │              ┌─────────────┐                 │
│         └─────────────►│  Python     │                 │
│                        │  Client     │                 │
│                        └─────────────┘                 │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

---

## 技术栈

| 技术 | 用途 |
|------|------|
| **Vue 3** | 前端框架，使用 Composition API |
| **TypeScript** | 类型安全的 JavaScript 超集 |
| **Element Plus** | UI 组件库 |
| **Pinia** | 状态管理 |
| **Vue Router** | 路由管理 |
| **Axios** | HTTP 客户端 |
| **Vite** | 构建工具 |
| **fast-json-patch** | JSON Patch 处理 |

---

## 目录结构

```
frontend/
├── src/
│   ├── api/                    # API 接口模块
│   │   ├── client.ts          # Axios 实例配置
│   │   ├── auth.ts            # 认证相关 API
│   │   ├── games.ts           # 游戏相关 API
│   │   ├── admin.ts           # 管理后台 API
│   │   └── index.ts           # API 模块入口
│   ├── stores/                 # Pinia 状态管理
│   │   ├── auth.ts            # 认证状态
│   │   ├── lobby.ts           # 游戏大厅状态
│   │   ├── websocket.ts       # WebSocket 连接状态
│   │   ├── gameState.ts       # 游戏状态管理
│   │   └── index.ts           # Store 入口
│   ├── views/                  # 页面视图
│   │   ├── lobby/             # 大厅相关页面
│   │   │   ├── Lobby.vue
│   │   │   ├── GameDetail.vue
│   │   │   └── CreateGame.vue
│   │   ├── game/              # 游戏房间页面
│   │   │   └── GameRoom.vue   # 全屏游戏房间（支持 play/watch）
│   │   ├── auth/              # 认证相关页面
│   │   │   ├── Login.vue
│   │   │   ├── Register.vue
│   │   │   └── Profile.vue
│   │   ├── admin/             # 管理后台页面
│   │   │   ├── AdminLayout.vue
│   │   │   ├── AdminDashboard.vue
│   │   │   ├── UserManagement.vue
│   │   │   └── GameManagement.vue
│   │   └── error/             # 错误页面
│   │       └── 404.vue
│   ├── components/             # 可复用组件
│   │   ├── game/              # 游戏相关组件
│   │   │   ├── GameCard.vue
│   │   │   └── VisualizerLoader.vue
│   │   ├── config-form/       # 配置表单组件
│   │   │   └── ConfigItem.vue
│   │   ├── SidePanel.vue      # 可展开侧边面板
│   │   ├── SecurityConfirmOverlay.vue  # 安全确认覆盖层
│   │   ├── OpenPanelButton.vue         # 展开面板按钮
│   │   └── GameConfigForm.vue          # 游戏配置表单
│   ├── composables/            # 组合式函数
│   │   ├── useVisualizerLoader.ts   # Visualizer 加载
│   │   └── useGameClientCore.ts     # 游戏客户端核心
│   ├── utils/                  # 工具函数
│   │   └── visualizerCache.ts  # Visualizer 缓存
│   ├── router/                 # 路由配置
│   │   └── index.ts
│   ├── types/                  # TypeScript 类型定义
│   │   └── index.ts
│   ├── layouts/                # 布局组件
│   │   └── MainLayout.vue
│   ├── plugins/                # 插件配置
│   │   └── element-plus.ts
│   ├── App.vue                 # 根组件
│   ├── main.ts                 # 入口文件
│   └── style.css               # 全局样式
├── index.html
├── package.json
├── tsconfig.json
└── vite.config.ts
```

---

## 核心架构

### Visualizer 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                      Visualizer 系统架构                      │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐  │
│  │   API 层     │    │  WebSocket   │    │   缓存系统    │  │
│  │  (games.ts)  │    │  (wsStore)   │    │(visualizerCache)│ │
│  └──────┬───────┘    └──────┬───────┘    └──────┬───────┘  │
│         │                   │                   │          │
│         └───────────────────┼───────────────────┘          │
│                             ▼                              │
│              ┌──────────────────────────┐                   │
│              │   useVisualizerLoader    │                   │
│              │     (Composable)         │                   │
│              └──────────────────────────┘                   │
│                             │                              │
│                             ▼                              │
│              ┌──────────────────────────┐                   │
│              │    VisualizerLoader      │                   │
│              │       (Component)        │                   │
│              └──────────────────────────┘                   │
│                             │                              │
│                             ▼                              │
│              ┌──────────────────────────┐                   │
│              │   useGameClientCore      │                   │
│              │     (Composable)         │                   │
│              └──────────────────────────┘                   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 核心接口

**VisualizerInstance** - 与 Python RendererBase 保持一致：

```typescript
interface VisualizerInstance {
  initialize(container: HTMLElement, context: VisualizerContext): void
  cleanup(): void
  onStateUpdate(isFull: boolean, state: any, version: number): void
  onGameEvent(eventType: string, data: any): void
}
```

**VisualizerContext** - 提供游戏状态和事件发送能力：

```typescript
interface VisualizerContext {
  gameId: string
  gameType: string
  playerId: string | null
  mode: 'player' | 'viewer'
  getState: () => { state: any; version: number }
  sendGameEvent: (eventType: string, data: any) => Promise<void>
}
```

---

## 开发环境搭建

### 1. 安装依赖

```bash
cd frontend
npm install
```

### 2. 配置环境变量

创建 `.env` 文件：

```env
VITE_API_BASE_URL=/api/v1
```

### 3. 启动开发服务器

```bash
npm run dev
```

### 4. 构建生产版本

```bash
npm run build
```

---

## 文档目录

| 文档 | 说明 |
|------|------|
| [files-overview.md](./files-overview.md) | 代码文件结构和功能说明 |
| [important-systems.md](./important-systems.md) | 重要系统列表和简介 |
| [visualizer-implementation.md](./visualizer-implementation.md) | Visualizer 系统实现详解 |
| [visualizer-refactor-report.md](./visualizer-refactor-report.md) | 重构报告 |
| [systems/routing.md](./systems/routing.md) | 路由系统 |
| [systems/state-management.md](./systems/state-management.md) | 状态管理 |
| [systems/api-communication.md](./systems/api-communication.md) | API 通信 |
| [systems/websocket.md](./systems/websocket.md) | WebSocket |
| [systems/visualization.md](./systems/visualization.md) | 可视化系统 |
| [systems/authentication.md](./systems/authentication.md) | 认证系统 |

---

## 相关模块

| 模块 | 说明 |
|------|------|
| [backend](../backend/) | 后端服务文档 |
| [client](../client/) | Python 客户端库 |
| [shared](../shared/) | 共享规范和格式定义 |

---

*文档版本: 2026-04-07*
