# AI Game Arena 文档中心

> **版本**: v2.0  
> **更新日期**: 2026-05-03

---

## 文档结构

```
docs/
├── index.md                   # MkDocs 站点首页
├── game-module/               # 🎮 游戏模块开发文档（新建）
│   ├── README.md              #    概览 + 学习路径
│   ├── quick-start.md         #    5 分钟快速上手
│   ├── cookbook/              #    开发 SOP（4 阶段 7 步骤）
│   ├── api/                   #    API 参考（GameInterface / RendererBase / Visualizer）
│   ├── config/                #    game.json 完整规范
│   ├── cli/                   #    aiga CLI 命令大全
│   └── examples/              #    猜数字完整开发拆解
│
├── platform/                  # 🔧 AIGA 平台开发文档
│   ├── README.md              #    概览 + 学习路径
│   ├── architecture.md        #    系统架构与数据流
│   ├── getting-started.md     #    开发环境搭建
│   ├── backend/               #    后端子系统
│   ├── frontend/              #    前端子系统
│   ├── client/                #    Python AI 客户端
│   ├── bricks/                #    aiga-bricks 接口契约
│   ├── game-maker/            #    游戏生成工具
│   ├── devtool/               #    开发调试工具
│   ├── shared/                #    共享规范
│   └── scripts/               #    管理脚本
├── deploy/                    # 🚀 部署运维文档
└── README.md                  # 本文档
```

---

## 快速导航

### 🎮 游戏模块开发 (game-module/)

| 文档 | 说明 |
|------|------|
| [README.md](game-module/README.md) | 概览 + 学习路径 |
| [quick-start.md](game-module/quick-start.md) | 5 分钟快速上手 |
| [cookbook/](game-module/cookbook/README.md) | 开发 SOP 总览 |
| [api/game-interface.md](game-module/api/game-interface.md) | GameInterface API 参考 |
| [api/renderer-base.md](game-module/api/renderer-base.md) | RendererBase API 参考 |
| [api/visualizer.md](game-module/api/visualizer.md) | Visualizer 接口规范 |
| [config/game-json.md](game-module/config/game-json.md) | game.json 配置规范 |
| [cli/README.md](game-module/cli/README.md) | aiga CLI 命令大全 |
| [examples/guess-number.md](game-module/examples/guess-number.md) | 猜数字完整拆解 |

### 🔧 AIGA 平台开发

| 模块 | 入口 |
|------|------|
| 概览 | [platform/README.md](platform/README.md) |
| 架构设计 | [platform/architecture.md](platform/architecture.md) |
| 开发环境 | [platform/getting-started.md](platform/getting-started.md) |
| 后端 | [platform/backend/README.md](platform/backend/README.md) |
| 前端 | [platform/frontend/README.md](platform/frontend/README.md) |
| Python 客户端 | [platform/client/README.md](platform/client/README.md) |
| aiga-bricks | [platform/bricks/README.md](platform/bricks/README.md) |
| Game-Maker | [platform/game-maker/README.md](platform/game-maker/README.md) |
| DevTool | [platform/devtool/README.md](platform/devtool/README.md) |

### 🚀 部署运维

| 文档 | 说明 |
|------|------|
| [deploy/README.md](deploy/README.md) | 部署概览与流程 |
| [deploy/installation.md](deploy/installation.md) | 系统安装 |
| [deploy/configuration.md](deploy/configuration.md) | 配置参考 |
| [deploy/backend-deploy.md](deploy/backend-deploy.md) | 后端部署 |
| [deploy/frontend-deploy.md](deploy/frontend-deploy.md) | 前端部署 |
| [deploy/game-management.md](deploy/game-management.md) | 游戏与用户管理 |
| [deploy/troubleshooting.md](deploy/troubleshooting.md) | 问题排查 |

---

## 技术栈

| 模块 | 技术 |
|------|------|
| **后端** | FastAPI + SQLite (aiosqlite) + WebSocket |
| **前端** | Vue 3 + TypeScript + Element Plus + Pinia |
| **Python 客户端** | websockets + httpx + jsonpatch |
| **游戏接口** | aiga-bricks (接口契约) |

---

## 相关文档

- [MkDocs 站点首页](index.md)
- [游戏模块开发文档](game-module/README.md)
