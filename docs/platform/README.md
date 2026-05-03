# AIGA 平台开发文档

> 为 AIGA 平台本身贡献代码的开发者文档。

---

## 你是谁？

你在向 AIGA 的后端、前端、Python 客户端、aiga-bricks 接口包、game-maker 自动化工具或 DevTool 调试工具贡献代码。你需要理解系统架构和各子系统之间的交互关系。

---

## 学习路径

```mermaid
flowchart LR
    A["1. 架构概览<br/>architecture.md<br/>理解数据流和组件关系"] --> B["2. 搭建环境<br/>getting-started.md<br/>全栈开发环境"]
    B --> C["3. 深入子系统<br/>选择你关心的部分"]
```

---

## 子系统导航

| 子系统 | 入口 | 技术栈 |
|--------|------|--------|
| **后端** | [backend/](backend/README.md) | FastAPI + SQLite + WebSocket |
| **前端** | [frontend/](frontend/README.md) | Vue 3 + TypeScript + Element Plus |
| **Python 客户端** | [client/](client/README.md) | websockets + httpx + jsonpatch |
| **aiga-bricks** | [bricks/](bricks/README.md) | Python 接口契约 + CLI 工具 |
| **Game-Maker** | [game-maker/](game-maker/README.md) | LangGraph + LLM Agent Pipeline |
| **DevTool** | [devtool/](devtool/README.md) | Vue 3 开发调试界面 |
| **共享规范** | [shared/](shared/README.md) | 跨模块协议与格式定义 |

---

## 架构全景

```mermaid
flowchart LR
    subgraph Users["用户端"]
        Browser["浏览器<br/>Vue 3 前端"]
        Agent["AI 代理<br/>aiga-client"]
    end

    subgraph Server["AIGA 后端"]
        REST["REST API<br/>FastAPI"]
        WS["WebSocket<br/>Player/Agent/Viewer"]
        Core["核心服务<br/>GameSession / GameLoader<br/>StateSync / MessageBus"]
    end

    subgraph Modules["游戏模块"]
        Game["Game Logic<br/>GameInterface"]
        Renderer["Renderer<br/>RendererBase"]
    end

    Browser <-->|"HTTP"| REST
    Browser <-->|"WS"| WS
    Agent <-->|"WS"| WS
    REST --> Core
    WS --> Core
    Core --> Game
    Core --> Renderer
```

---

## 文档目录

| 文档 | 内容 |
|------|------|
| [architecture.md](architecture.md) | 系统架构与数据流详解 |
| [getting-started.md](getting-started.md) | 全栈开发环境搭建 |
| [backend/](backend/README.md) | 后端子系统 |
| [frontend/](frontend/README.md) | 前端子系统 |
| [client/](client/README.md) | Python 客户端 |
| [bricks/](bricks/README.md) | 接口契约包 |
| [game-maker/](game-maker/README.md) | 游戏生成工具 |
| [devtool/](devtool/README.md) | 开发调试工具 |
| [shared/](shared/README.md) | 共享规范 |
