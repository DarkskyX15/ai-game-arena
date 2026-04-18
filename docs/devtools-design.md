# AIGA DevTools 设计方案

> **版本**: v1.0  
> **更新日期**: 2026-04-17  
> **状态**: 设计阶段

---

## 一、设计目标

AIGA DevTools 是一个**游戏模块开发调试工具**，旨在解决以下痛点：

1. **开发割裂**: Visualizer、Renderer、Server Logic 三部分独立开发，难以联调
2. **环境依赖**: 需要完整部署后端才能测试游戏模块
3. **调试困难**: 缺乏实时状态查看、事件追踪、热重载等开发友好功能
4. **反馈滞后**: 修改代码后需要重新打包、安装、重启才能看到效果

### 核心价值

- **一体化开发**: 在一个工具中同时调试 Visualizer、Renderer、Server Logic
- **零配置启动**: 通过命令行快速启动，自动解析 game.json 配置
- **实时热重载**: 代码修改后自动重载对应组件
- **状态可视化**: 实时查看游戏状态、事件流、日志输出

---

## 二、架构设计

### 2.1 整体架构图

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         AIGA DevTools 架构                               │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │                     DevTools CLI (入口)                          │    │
│  │  aiga.devtools.run_dev_server(game_path: str, load_js: bool)     │    │
│  └────────────────────────────────┬────────────────────────────────┘    │
│                                   │                                      │
│                                   ▼                                      │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │                   DevServer (FastAPI)                            │    │
│  │                                                                  │    │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │    │
│  │  │  Static     │  │  WebSocket  │  │  Game Module Loader     │  │    │
│  │  │  Files      │  │  Endpoint   │  │  (Renderer + Server)    │  │    │
│  │  │  /files/*   │  │  /ws/       │  │                         │  │    │
│  │  └─────────────┘  └─────────────┘  └─────────────────────────┘  │    │
│  └────────────────────────────────┬────────────────────────────────┘    │
│                                   │                                      │
│           ┌───────────────────────┼───────────────────────┐              │
│           ▼                       ▼                       ▼              │
│  ┌─────────────┐          ┌─────────────┐          ┌─────────────┐       │
│  │  DevTool    │          │  Renderer   │          │  Server     │       │
│  │  Frontend   │◄────────►│  Process    │◄────────►│  Logic      │       │
│  │  (Vue 3)    │   WS     │  (Python)   │   IPC    │  (Python)   │       │
│  └─────────────┘          └─────────────┘          └─────────────┘       │
│         │                       │                       │                │
│         │                       │                       │                │
│         ▼                       ▼                       ▼                │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │                      Game State Store                            │    │
│  │         (共享状态，支持热重载和状态快照)                           │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

### 2.2 核心组件说明

| 组件 | 职责 | 技术栈 |
|------|------|--------|
| **DevTools CLI** | 命令行入口，解析参数，启动服务器 | Python (Click/Argparse) |
| **DevServer** | FastAPI 服务，提供 HTTP/WebSocket 端点 | FastAPI + Uvicorn |
| **Module Loader** | 加载游戏模块，管理 Renderer 和 Server Logic | Python (importlib) |
| **Renderer Process** | 运行游戏 Renderer，处理状态过滤和渲染 | Python (aiga-bricks) |
| **Server Logic** | 运行游戏核心逻辑，处理事件和状态变更 | Python (GameInterface) |
| **DevTool Frontend** | 调试界面，状态可视化，事件追踪 | Vue 3 + TypeScript |
| **State Store** | 共享游戏状态，支持快照和热重载 | Python (内存/Redis) |

---

## 三、详细设计

### 3.1 目录结构

```
ai-game-arena/
├── aiga-bricks/                          # Python 包
│   ├── aiga_bricks/
│   │   ├── __init__.py
│   │   ├── game_interface.py             # GameInterface 基类
│   │   └── devtools/                     # DevTools 子包
│   │       ├── __init__.py
│   │       ├── cli.py                    # 命令行入口
│   │       ├── server.py                 # FastAPI 服务器
│   │       ├── loader.py                 # 游戏模块加载器
│   │       ├── state_store.py            # 状态管理
│   │       ├── renderer_runner.py        # Renderer 运行器
│   │       ├── server_runner.py          # Server Logic 运行器
│   │       └── websocket_handler.py      # WS 连接管理
│   └── setup.py
│
├── frontend-devtool/                     # DevTool 前端 (Vue 3)
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   ├── index.html
│   └── src/
│       ├── main.ts                       # 入口文件
│       ├── App.vue                       # 根组件
│       ├── stores/
│       │   ├── state.ts                  # 游戏状态存储
│       │   ├── events.ts                 # 事件流存储
│       │   └── logs.ts                   # 日志存储
│       ├── components/
│       │   ├── StateViewer.vue           # 状态查看器
│       │   ├── EventTracer.vue           # 事件追踪器
│       │   ├── LogPanel.vue              # 日志面板
│       │   ├── VisualizerContainer.vue   # Visualizer 容器
│       │   ├── ControlPanel.vue          # 控制面板
│       │   └── ConfigEditor.vue          # 配置编辑器
│       ├── composables/
│       │   ├── useWebSocket.ts           # WS 连接
│       │   ├── useHotReload.ts           # 热重载
│       │   └── useStateSnapshot.ts       # 状态快照
│       └── types/
│           └── index.ts
│
└── docs/
    └── devtools-design.md                # 本文档
```

### 3.2 核心流程设计

#### 3.2.1 启动流程

```
用户执行: aiga-devtools run /path/to/game-module --load-js=true
                    │
                    ▼
            ┌───────────────┐
            │  解析参数      │
            │  - game_path  │
            │  - load_js    │
            │  - port       │
            └───────┬───────┘
                    │
                    ▼
            ┌───────────────┐
            │  读取 game.json│
            │  解析配置结构   │
            │  获取文件清单   │
            └───────┬───────┘
                    │
                    ▼
            ┌───────────────┐
            │  加载游戏模块  │
            │  - Server Logic│
            │  - Renderer    │
            └───────┬───────┘
                    │
                    ▼
            ┌───────────────┐
            │  初始化组件    │
            │  - StateStore  │
            │  - ServerRunner│
            │  - RendererRunner│
            └───────┬───────┘
                    │
                    ▼
            ┌───────────────┐
            │  启动 FastAPI  │
            │  - HTTP 服务   │
            │  - WebSocket   │
            │  - 静态文件    │
            └───────┬───────┘
                    │
                    ▼
            ┌───────────────┐
            │  打开浏览器    │
            │  (可选)        │
            └───────────────┘
```

#### 3.2.2 请求处理流程

**场景 1: --load-js=true (生产模式调试)**

```
浏览器访问 /
    │
    ▼
┌─────────────────┐
│ 返回 devtool    │
│ 静态 HTML       │
└────────┬────────┘
         │
         ▼
浏览器加载 devtool.js
    │
    ▼
devtool 初始化
    │
    ▼
连接 WebSocket /ws/
    │
    ▼
请求加载 Visualizer
    │
    ▼
请求 /files/visualizer.js
    │
    ▼
在指定 div 内执行 visualizer.js
    │
    ▼
调用 window.createVisualizer()
    │
    ▼
Visualizer 与 devtool 通信
```

**场景 2: --load-js=false (HMR 开发模式)**

```
用户执行: npm run dev (vite)
    │
    ▼
Vite 启动开发服务器
    │
    ▼
访问入口文件 (main.ts)
    │
    ▼
入口文件:
1. 下载 /files/devtool.js
2. 创建 Visualizer 容器
3. 初始化 devtool
4. 将 Vue app mount 到 devtool 容器
    │
    ▼
devtool 接管页面
连接 WebSocket
开始调试
```

### 3.3 API 设计

#### 3.3.1 HTTP 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/` | GET | 返回 DevTool 前端页面 |
| `/files/{hash_name}` | GET | 获取静态文件 (Visualizer JS/CSS) |
| `/api/state` | GET | 获取当前游戏状态 |
| `/api/state` | POST | 设置游戏状态 (调试) |
| `/api/config` | GET | 获取游戏配置 |
| `/api/config` | POST | 更新游戏配置 |
| `/api/events` | POST | 发送模拟事件 |
| `/api/snapshot` | POST | 创建状态快照 |
| `/api/snapshot/{id}` | GET | 恢复快照 |
| `/api/reload` | POST | 热重载指定组件 |

#### 3.3.2 WebSocket 协议

**客户端 → 服务器消息:**

```typescript
// 订阅状态更新
{ type: 'subscribe_state', payload: { interval?: number } }

// 发送游戏事件
{ type: 'game_event', payload: { player_id: string, event_type: string, data: any } }

// 发送系统事件
{ type: 'system_event', payload: { event_type: string, data: any } }

// 请求重载
{ type: 'reload', payload: { component: 'server' | 'renderer' | 'visualizer' } }

// 创建快照
{ type: 'snapshot', payload: { name: string } }
```

**服务器 → 客户端消息:**

```typescript
// 状态更新
{ type: 'state_update', payload: { state: any, version: number, timestamp: number } }

// 游戏事件
{ type: 'game_event', payload: { event_type: string, data: any, timestamp: number } }

// 日志输出
{ type: 'log', payload: { level: 'info' | 'warn' | 'error', message: string, source: string } }

// 热重载通知
{ type: 'hot_reload', payload: { component: string, success: boolean } }

// 错误通知
{ type: 'error', payload: { message: string, stack?: string } }
```

---

## 四、关键技术决策

### 4.1 为什么选择 FastAPI 作为 DevServer?

| 优势 | 说明 |
|------|------|
| 异步支持 | 原生支持 async/await，适合 WebSocket |
| 自动文档 | 自动生成 OpenAPI 文档，方便调试 |
| 静态文件 | 内置 StaticFiles 支持 |
| 热重载 | 开发模式下自动重载 |
| 与后端一致 | 与 AIGA 后端技术栈统一 |

### 4.2 两种 Visualizer 加载模式对比

| 特性 | --load-js=true (生产模式) | --load-js=false (HMR模式) |
|------|---------------------------|---------------------------|
| 适用场景 | 测试打包后的 Visualizer | 开发中实时预览 |
| Visualizer 来源 | game.json 配置的打包文件 | Vite 开发服务器 |
| 热重载 | 需手动刷新 | 自动 HMR |
| 调试信息 | 完整 | 完整 |
| 使用方式 | `aiga-devtools run ./game --load-js` | `npm run dev` |

### 4.3 Renderer 与 Server Logic 的通信方式

```
┌─────────────────┐         ┌─────────────────┐
│  Server Logic   │◄───────►│  State Store    │
│  (GameInterface)│  更新状态 │  (共享内存)      │
└─────────────────┘         └────────┬────────┘
                                     │
                                     │ 读取状态
                                     ▼
                            ┌─────────────────┐
                            │    Renderer     │
                            │  (状态过滤/渲染) │
                            └─────────────────┘
```

- **State Store** 使用 Python 的 `multiprocessing.Manager` 或 `asyncio.Queue`
- Server Logic 更新状态后，Renderer 自动获取并处理
- DevTool 通过 WebSocket 将状态推送到前端

---

## 五、开发计划

### 5.1 阶段划分

#### 阶段 1: 基础框架 (Week 1)
- [ ] 创建 `aiga_bricks.devtools` 子包结构
- [ ] 实现 DevServer (FastAPI + WebSocket)
- [ ] 实现游戏模块加载器 (ModuleLoader)
- [ ] 实现基础 StateStore

#### 阶段 2: 核心功能 (Week 2)
- [ ] 实现 ServerRunner (运行 GameInterface)
- [ ] 实现 RendererRunner (运行 Renderer)
- [ ] 实现静态文件服务 (/files/)
- [ ] 实现 WebSocket 状态同步

#### 阶段 3: DevTool 前端 (Week 3)
- [ ] 创建 `frontend-devtool` Vue 项目
- [ ] 实现 StateViewer 组件
- [ ] 实现 EventTracer 组件
- [ ] 实现 LogPanel 组件
- [ ] 实现 VisualizerContainer 组件

#### 阶段 4: 高级功能 (Week 4)
- [ ] 实现热重载 (文件监听)
- [ ] 实现状态快照/恢复
- [ ] 实现配置编辑器
- [ ] 实现控制面板 (开始/暂停/重置)

#### 阶段 5: 集成与优化 (Week 5)
- [ ] 支持 --load-js 两种模式
- [ ] 完善错误处理
- [ ] 编写使用文档
- [ ] 集成测试

### 5.2 依赖关系

```
devtools/
├── cli.py              # 独立
├── server.py           # 依赖: loader, state_store, ws_handler
├── loader.py           # 依赖: 无 (使用 importlib)
├── state_store.py      # 依赖: 无
├── renderer_runner.py  # 依赖: state_store
├── server_runner.py    # 依赖: state_store
└── websocket_handler.py # 依赖: state_store, renderer_runner, server_runner
```

---

## 六、使用示例

### 6.1 安装

```bash
# 安装 aiga-bricks (包含 devtools)
pip install aiga-bricks

# 或者从源码安装
cd aiga-bricks
pip install -e ".[devtools]"
```

### 6.2 启动调试服务器

```bash
# 方式 1: 调试打包后的 Visualizer (生产模式)
aiga-devtools run ./guess-number --load-js --port 8080

# 方式 2: 与 Vite HMR 配合使用 (开发模式)
aiga-devtools run ./guess-number --port 8080
# 然后在另一个终端:
cd guess-number-visualizer
npm run dev
```

### 6.3 DevTool 界面功能

```
┌─────────────────────────────────────────────────────────────┐
│  AIGA DevTool - GuessNumber                                │
├─────────────────┬───────────────────────────────────────────┤
│                 │                                           │
│  Control Panel  │         Visualizer Container              │
│  ├─ Start Game  │                                           │
│  ├─ Pause       │    ┌─────────────────────────────┐       │
│  ├─ Reset       │    │                             │       │
│  └─ Snapshot    │    │     (Game Visualizer)       │       │
│                 │    │                             │       │
│  State Viewer   │    └─────────────────────────────┘       │
│  ├─ players     │                                           │
│  ├─ config      │                                           │
│  └─ rounds      │                                           │
│                 │                                           │
│  Event Tracer   │                                           │
│  ├─ [10:23:12]  │                                           │
│  ├─ [10:23:15]  │                                           │
│  └─ [10:23:18]  │                                           │
│                 │                                           │
│  Log Panel      │                                           │
│  ├─ [INFO] ...  │                                           │
│  └─ [WARN] ...  │                                           │
│                 │                                           │
└─────────────────┴───────────────────────────────────────────┘
```

---

## 七、风险评估

| 风险 | 可能性 | 影响 | 缓解措施 |
|------|--------|------|----------|
| 游戏模块加载失败 | 中 | 高 | 完善的错误提示，隔离加载过程 |
| WebSocket 连接不稳定 | 低 | 中 | 实现自动重连机制 |
| 状态同步延迟 | 中 | 中 | 使用本地状态缓存，乐观更新 |
| 热重载状态丢失 | 中 | 低 | 自动创建快照，恢复后应用 |
| 与后端版本不兼容 | 低 | 高 | 版本检查，明确兼容性说明 |

---

## 八、附录

### 8.1 相关文档

- [aiga-bricks README](../bricks/README.md)
- [Visualizer 设计指南](../cookbook/03-interface-design/visualizer.md)
- [Renderer 设计指南](../cookbook/03-interface-design/renderer.md)
- [游戏配置文件](../shared/game-config.md)

### 8.2 术语表

| 术语 | 说明 |
|------|------|
| **Visualizer** | 前端可视化组件，负责游戏 UI 渲染 |
| **Renderer** | Python 渲染器，负责状态过滤和自然语言渲染 |
| **Server Logic** | 游戏核心逻辑，实现 GameInterface |
| **DevTool** | 开发调试工具前端界面 |
| **DevServer** | 调试服务器，提供 API 和静态文件服务 |
| **HMR** | Hot Module Replacement，热模块替换 |

---

*文档版本: 2026-04-17*
