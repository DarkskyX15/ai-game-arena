# 游戏模块开发文档

> 在 AIGA 平台上开发和发布游戏模块的完整指南。

---

## 你是谁？

你是想在 AIGA 上开发一个新游戏（比如"五子棋"、"井字棋"、"猜数字"）的开发者。你只需要关心游戏逻辑本身，不需要了解 AIGA 平台的内部架构。

---

## 学习路径

```mermaid
flowchart LR
    A["1. 快速上手<br/>quick-start.md<br/>5 分钟创建第一个游戏模块"] --> B["2. 系统学习<br/>cookbook/<br/>4 阶段 7 步骤<br/>设计方法论"]
    B --> C["3. 深入参考<br/>api/ 接口完整参考<br/>config/ game.json 规范<br/>examples/ 猜数字完整拆解"]
```

---

## 文档目录

| 文档 | 类型 | 内容 |
|------|------|------|
| [quick-start.md](quick-start.md) | 教程 | 5 分钟快速上手，从零创建游戏模块 |
| [cookbook/](cookbook/README.md) | 指导 | 游戏模块开发 SOP，4 阶段 7 步骤 |
| [api/game-interface.md](api/game-interface.md) | 参考 | GameInterface 所有方法签名 |
| [api/renderer-base.md](api/renderer-base.md) | 参考 | RendererBase 所有方法签名 |
| [api/visualizer.md](api/visualizer.md) | 参考 | Visualizer 接口规范 |
| [config/game-json.md](config/game-json.md) | 参考 | game.json 配置完整规范 |
| [cli/README.md](cli/README.md) | 参考 | aiga CLI 命令大全 |
| [examples/guess-number.md](examples/guess-number.md) | 示例 | 猜数字游戏完整开发拆解 |

---

## 前置条件

- Python 3.10+
- Node.js 18+ (仅 Visualizer 开发需要)
- 已安装 `aiga-bricks` 包：`pip install aiga-bricks`

---

## 游戏模块是什么？

一个 AIGA 游戏模块包含三部分：

```
my-game/
├── game.json              # 游戏配置（元信息、参数、文件映射）
├── server.py              # 游戏逻辑（实现 GameInterface）
├── renderer/              # 状态渲染（实现 RendererBase）
│   ├── __init__.py
│   └── renderer.py
└── my-game-visualizer/    # 前端可视化（实现 VisualizerInstance）
    ├── src/
    ├── package.json
    └── vite.config.ts
```

这三部分分别负责：
- **server.py** — 游戏规则、状态管理、事件处理
- **renderer/** — 将游戏状态翻译为 AI 可理解的自然语言
- **visualizer/** — 为人类玩家提供图形化界面
