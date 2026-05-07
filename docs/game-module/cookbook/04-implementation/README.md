# 游戏模块实现指南

> **阶段**: 4. 实现阶段  
> **目标**: 将设计文档转化为实际代码

---

## 概述

本指南帮助你根据前面阶段的设计文档，实际编写游戏模块的代码。

---

## 1. 文件结构

### 1.1 推荐结构

```
game-modules/{game_name}/
├── __init__.py              # 模块初始化
├── game.json                # 游戏配置文件
├── game.py                  # 游戏主类（实现 GameInterface）
├── state.py                 # 状态管理
├── types.py                 # 类型定义
├── ...                      # 更多服务器端文件
|
├── renderer/                # Renderer Python 包
│   ├── __init__.py          # Renderer 包初始化
│   ├── renderer.py          # Renderer 实现
│   └── ...                  # 更多 Renderer 文件
|
├── {game_name}-visualizer/  # Visualizer 前端项目（Vue 3）
│   ├── package.json         # 项目配置
│   ├── vite.config.ts       # Vite 配置
│   ├── tsconfig.json        # TypeScript 配置
│   ├── index.html           # 入口 HTML
│   └── src/                 # 源码目录
│       ├── main.ts          # 入口文件
│       ├── App.vue          # 根组件
│       ├── visualizer.ts    # Visualizer 实现
│       └── components/      # 组件目录
│           └── ...
|
├── docs/                    # 游戏文档
│   ├── build/               # 设计阶段产出的文档
│   │   ├── game_rule.md     # 游戏规则
│   │   ├── game_logic.md    # 游戏逻辑
│   │   ├── game_state.md    # 状态设计
│   │   ├── game_events.md   # 游戏事件
│   │   ├── server.md        # 服务器接口
│   │   ├── renderer.md      # Renderer 设计
│   │   └── visualizer.md    # Visualizer 设计
│   ├── game.md              # 游戏详细说明（面向用户）
│   └── client.md            # AI 玩家开发指南（面向用户）
|
└── files/                   # 资源文件（图片、音频等）
    └── ...
```

### 1.2 结构说明

> **重要**: 上述文件结构仅为推荐示例，实际项目可以根据需要调整。唯一的要求是 **`game.json` 中的文件配置必须与实际的文件结构一致**。

**服务端逻辑（Python 包）**:
- 根目录下的 `.py` 文件实现游戏服务器逻辑
- `renderer/` 是独立的 Python 包，用于 Renderer 实现

**前端 Visualizer**:
- `{game_name}-visualizer/` 是完整的前端项目
- **Vue 3 项目**: 由 `npm-package/aiga` 脚手架生成，包含完整的 Vue + TypeScript + Vite 项目结构
- **原生 JavaScript**: 如果选择原生 JS，不需要遵循上述目录结构，只需提供 `visualizer.js` 文件即可

**文档组织**:
- `docs/build/` 存放设计阶段产出的所有设计文档（game_rule.md, game_logic.md 等）
- `docs/game.md` 面向用户的游戏详细说明
- `docs/client.md` 面向用户的 AI 玩家开发指南

---

## 2. 实现顺序

建议按照以下顺序实现：

| 顺序 | 阶段 | 参考文档 | 主要任务 |
|------|------|----------|----------|
| 1 | 服务端逻辑 | `docs/build/server.md` | 实现 GameInterface，处理状态和事件 |
| 2 | Renderer | `docs/build/renderer.md` | 实现 RendererBase，处理状态过滤和事件转换 |
| 3 | Visualizer | `docs/build/visualizer.md` | 实现 VisualizerInstance，提供可视化界面 |
| 4 | game.json | [游戏配置规范](../../config/game-json.md) | 编写配置文件，确保文件映射正确 |

### 2.1 阶段间潜在的复用关系

**Renderer → 服务端逻辑**:
- 游戏事件（game_event）的定义与服务端一致
- 理解服务端对各种消息的处理逻辑和响应方式
- 客户端事件与服务端事件的转换逻辑正确

**Visualizer → Renderer**:
- 状态过滤逻辑与 Renderer 保持一致
- 游戏事件（game_event）的处理与 Renderer 一致
- 共享内容（状态结构、事件格式等）的实际代码实现保持一致

### 2.2 实现一致性要求

| 共享内容 | 一致性要求 |
|----------|------------|
| **游戏事件** | game_event 的类型名称、数据结构、发送时机必须与服务端一致 |
| **状态结构** | 状态字段命名、数据类型必须与服务端 `get_state()` 返回的一致 |
| **状态过滤** | Renderer 和 Visualizer 的状态过滤逻辑应保持一致 |
| **动作映射** | 用户操作到 game_event 的映射关系必须一致 |

---

## 调试标记注册 (Markers)

开发调试时，通过 `aiga_bricks.utils.markers` 向 DevTool 前端注册调试信息:

| 注册函数 | 调用位置 | 用途 |
|----------|----------|------|
| `mark_event_descriptor({...})` | `server.py` 顶层 | 定义 S2C 事件的副标题提取规则（`$field_name` 会被替换为事件数据的对应字段值） |
| `mark_server_descriptor([...])` | `server.py` 顶层 | 定义服务端状态速查字段 `[(key, label), ...]` |
| `mark_game_actions({...})` | `server.py` 顶层 | 定义 DevTool 可模拟的服务端事件及示例数据 |
| `mark_renderer_descriptor([...])` | `renderer/renderer.py` 顶层 | 定义 Renderer 视图速查字段 |
| `mark_client_actions({...})` | `renderer/renderer.py` 顶层 | 定义客户端可发送动作 `{name: (group, example_payload)}` |

这些是**声明式注册** — 在模块 `import` 时自动执行，零侵入。参考 `build-module/guess-number/` 中的完整示例。

- `mark_event_descriptor` 的 `$field_name` 语法: 从事件数据的对应字段取值，拼接后显示为事件副标题。若字段不存在，保留原文。
- 不注册的游戏模块不受影响，DevTool 自动回退到默认行为。
- `reset_markers()` 可在热重载时清空旧数据。

详细文档: [Markers API 参考](../../api/markers.md)

---

## 3. game.json 配置

### 3.1 关键字段

- **type**: 游戏类型标识
- **name**: 游戏显示名称
- **module**: Python 模块名
- **config**: 游戏配置项定义
- **files**: 文件映射，指定客户端和服务器端文件

### 3.2 重要提示

`files` 字段中的文件路径必须与实际的文件结构一致。

### 3.3 参考文档

[游戏配置规范](../../config/game-json.md)

---

## 4. 参考资源

| 资源 | 链接 |
|------|------|
| GameInterface 文档 | [game-interface.md](../../api/game-interface.md) |
| RendererBase 源码 | [base.py](../../python-package/aiga-client/src/aiga_client/renderer/base.py) |
| Visualizer 类型 | [visualizer.ts](../../npm-package/aiga/types/src/visualizer.ts) |
| 游戏配置规范 | [game-config.md](../../config/game-json.md) |

---

**最后更新**: 2026-04-09
