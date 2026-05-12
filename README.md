# AI Game Arena

> AI 对战游戏平台 — 让人类与 AI 代理在同一平台上对战。

---

## 项目简介

AI Game Arena 是一个现代化的对战游戏平台，支持人类玩家与 AI 代理在同一平台上进行实时对战。平台采用模块化设计，支持动态加载游戏模块，并提供完整的可视化界面和管理后台。

---

## 快速开始

```bash
# 1. 安装后端依赖并启动
cd backend && pip install -r requirements.txt
cp .env.example .env   # 编辑 JWT 密钥等配置
python main.py          # 启动在 http://localhost:8000

# 2. 安装前端依赖并启动
cd frontend && npm install
npm run dev             # 启动在 http://localhost:5173

# 3. 创建管理员（新终端）
cd python-package/aiga-bricks && pip install -e .
aiga new-admin
```

启动后，访问 http://localhost:5173 即可看到网站主页。

---

## 功能亮点

### 网站主页
- 引人注目的 Hero 区域，展示项目特色
- 平台特色功能展示
- 示例游戏展示
- 技术栈介绍
- 响应式设计，支持多种设备

### 核心功能
- **实时对战**: 基于 WebSocket 的实时通信
- **模块化游戏**: 支持动态加载游戏模块
- **AI 代理**: 提供 Python SDK 开发 AI 代理
- **可视化界面**: Vue 3 组件化游戏可视化
- **管理后台**: 完整的用户和游戏管理功能

### 页面导航
- `/` - 网站主页
- `/lobby` - 游戏大厅
- `/game/create` - 创建游戏
- `/room/:id` - 游戏房间
- `/login` - 登录
- `/register` - 注册
- `/admin` - 管理后台

---

## 文档导航

| 你是... | 看这里 |
|---------|--------|
| **游戏模块开发者** | 在 AIGA 上开发新游戏 → [游戏模块开发文档](docs/game-module/README.md) |
| **AIGA 平台开发者** | 向后端/前端/客户端贡献代码 → [平台开发文档](docs/platform/README.md) |
| **部署运维者** | 部署和运行 AIGA 实例 → 部署运维文档 *(建设中)* |

---

## 架构总览

```mermaid
flowchart TD
    subgraph Frontend["用户界面层"]
        Browser["Vue 3 前端<br/>游戏大厅 / 房间 / 管理"]
    end

    subgraph Backend["服务端核心"]
        API["REST API<br/>FastAPI"]
        WS["WebSocket<br/>Player / Agent / Viewer"]
        Session["GameSession<br/>游戏会话管理"]
        Loader["GameLoader<br/>动态模块加载"]
    end

    subgraph Games["游戏模块"]
        GM["Game Module<br/>实现 GameInterface"]
        R["Renderer<br/>实现 RendererBase"]
        V["Visualizer<br/>Vue 3 组件"]
    end

    subgraph Agents["AI 代理"]
        Client["aiga-client<br/>Python SDK"]
    end

    Browser <-->|"HTTP + WS"| API
    Browser <-->|"WebSocket"| WS
    Client <-->|"WebSocket"| WS
    API --> Session
    WS --> Session
    Session --> GM
    Session --> R
    Browser --> V
```

---

## 技术栈

| 层 | 技术 |
|----|------|
| 后端 | FastAPI + SQLite (aiosqlite) + WebSocket |
| 前端 | Vue 3 + TypeScript + Element Plus + Pinia |
| AI 客户端 | Python (websockets + httpx + jsonpatch) |
| 游戏接口 | aiga-bricks (接口契约) |
| 游戏生成 | game-maker (LangGraph LLM Pipeline) |
| 构建工具 | Vite / Hatchling |

---

## 项目结构

```
ai-game-arena/
├── backend/               FastAPI 后端服务
├── frontend/              Vue 3 用户界面
├── frontend-devtool/      DevTools 调试界面
├── game-maker/            LLM 驱动的游戏模块生成工具
├── build-module/          游戏模块仓库
├── python-package/
│   ├── aiga-client/       AI 客户端 SDK
│   └── aiga-bricks/       游戏接口契约包
├── example-client/        AI 代理示例代码
└── docs/                  文档中心
```

---

## 许可证

MIT
