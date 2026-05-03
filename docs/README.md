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
├── platform/                  # 🔧 AIGA 平台开发文档（建设中）
├── deploy/                    # 🚀 部署运维文档（建设中）
│
├── backend/                   # 后端文档（待迁移到 platform/）
├── client/                    # Python 客户端文档（待迁移到 platform/）
├── bricks/                    # aiga-bricks 文档（待迁移到 platform/）
├── frontend/                  # 前端文档（待迁移到 platform/）
├── shared/                    # 共享规范文档
├── scripts/                   # 脚本/CLI 文档
├── devtool/                   # DevTool 设计文档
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

**以下文档待迁移到 `platform/`**：

| 模块 | 入口 |
|------|------|
| 后端 | [backend/README.md](backend/README.md) |
| 前端 | [frontend/README.md](frontend/README.md) |
| Python 客户端 | [client/README.md](client/README.md) |
| aiga-bricks | [bricks/README.md](bricks/README.md) |
| DevTool | [devtool/README.md](devtool/README.md) |

### 🚀 部署运维

| 文档 | 说明 |
|------|------|
| [scripts/README.md](scripts/README.md) | 管理脚本总览 |
| [scripts/create-first-admin.md](scripts/create-first-admin.md) | 创建首个管理员 |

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
