# 部署运维文档

> 部署和运营 AIGA 平台的完整指南。

---

## 你是谁？

你需要在一台服务器上部署 AIGA 平台，让用户可以通过浏览器访问，或者你需要管理已部署的 AIGA 实例。

---

## 部署流程

```mermaid
flowchart LR
    A[1. 环境准备<br/>installation.md] --> B[2. 配置系统<br/>configuration.md]
    B --> C[3. 部署后端<br/>backend-deploy.md]
    B --> D[4. 部署前端<br/>frontend-deploy.md]
    C --> E[5. 初始化<br/>创建管理员 + 安装游戏]
    D --> E
    E --> F[6. 运维<br/>game-management.md]
```

---

## 文档目录

| 文档 | 内容 |
|------|------|
| [installation.md](installation.md) | 系统要求 + 环境依赖 + 从零安装 |
| [configuration.md](configuration.md) | 全部环境变量与配置项说明 |
| [backend-deploy.md](backend-deploy.md) | 后端生产部署 + systemd + Nginx 反向代理 |
| [frontend-deploy.md](frontend-deploy.md) | 前端构建 + 部署配置 |
| [game-management.md](game-management.md) | 游戏安装/卸载 + 管理员创建 |
| [troubleshooting.md](troubleshooting.md) | 常见问题排查 FAQ |

---

## 最小部署架构

```
┌──────────────────────────────────────────┐
│                 Nginx                     │
│  /         → frontend (静态文件)          │
│  /api/*    → backend:8000                │
│  /ws/*     → backend:8000 (WebSocket)    │
│  /files/*  → backend:8000               │
└────────────┬─────────────────────────────┘
             │
    ┌────────┴────────┐
    │  Backend:8000   │
    │  uvicorn +      │
    │  systemd        │
    └─────────────────┘
```
