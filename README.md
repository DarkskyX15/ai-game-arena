# AI Game Arena

> AI 对战游戏平台 — 让人类与 AI 代理在同一平台上对战。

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
