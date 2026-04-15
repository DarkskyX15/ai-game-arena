# AIGA 游戏模块开发 Cookbook

> **版本**: v2.0  
> **更新日期**: 2026-04-15

本 Cookbook 提供创建 AIGA 游戏模块的完整标准操作流程 (SOP)，从游戏规则制定到最终代码实现，帮助开发者系统性地开发高质量的游戏模块。

---

## 重要概念区分

本文档中的内容分为两类，请开发者注意区分：

| 类型 | 说明 | 位置 | 示例 |
|------|------|------|------|
| **📚 指导文档** | 教开发者如何编写设计文档的指南 | `docs/cookbook/` | `game_rule.md` (本文件) |
| **📝 产出文档** | 开发者在自己的游戏模块中创建的设计文档 | `game-modules/{game_name}/docs/build/` | `game_rule.md` (你的游戏规则) |

**例如**：
- 你正在阅读的 `docs/cookbook/01-game-design/game_rule.md` 是**指导文档**，告诉你如何编写游戏规则
- 你需要在自己的游戏模块中创建 `game-modules/my_game/docs/build/game_rule.md`，这才是你的**产出文档**

---

## 目录

1. [游戏设计阶段](#1-游戏设计阶段)
2. [状态与事件设计阶段](#2-状态与事件设计阶段)
3. [接口设计阶段](#3-接口设计阶段)
4. [实现阶段](#4-实现阶段)

---

## 开发流程概览

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        AIGA 游戏模块开发 SOP                             │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌─────────────────┐                                                     │
│  │  第一阶段：游戏设计  │                                                  │
│  ├─────────────────┤                                                     │
│  │ 1.1 游戏规则制定   │ ──────► game_rule.md (产出文档)                     │
│  │     · 游戏目标     │                                                   │
│  │     · 参与人数     │                                                   │
│  │     · 胜利条件     │                                                   │
│  │     · 特殊规则     │                                                   │
│  │                  │                                                   │
│  │ 1.2 运行逻辑拆解   │ ──────► game_logic.md (产出文档)                    │
│  │     · 游戏流程     │                                                   │
│  │     · 状态机设计   │                                                   │
│  │     · 动作提取     │                                                   │
│  └─────────────────┘                                                     │
│           │                                                              │
│           ▼                                                              │
│  ┌─────────────────┐                                                     │
│  │ 第二阶段：状态与事件 │                                                  │
│  ├─────────────────┤                                                     │
│  │ 2.1 游戏状态设计   │ ──────► game_state.md (产出文档)                    │
│  │     · 状态结构     │                                                   │
│  │     · 过滤规则     │                                                   │
│  │                  │                                                   │
│  │ 2.2 游戏事件设计   │ ──────► game_events.md (产出文档)                   │
│  │     · 事件命名     │                                                   │
│  │     · 事件结构     │                                                   │
│  │     · 触发时机     │                                                   │
│  └─────────────────┘                                                     │
│           │                                                              │
│           ▼                                                              │
│  ┌─────────────────┐                                                     │
│  │ 第三阶段：接口设计   │                                                  │
│  ├─────────────────┤                                                     │
│  │ 3.1 服务器接口    │ ──────► server.md (产出文档)                        │
│  │     · GameInterface│                                                   │
│  │     · 系统事件处理 │                                                   │
│  │                  │                                                   │
│  │ 3.2 Renderer设计 │ ──────► renderer.md (产出文档)                      │
│  │     · 状态过滤    │                                                   │
│  │     · 自然语言渲染 │                                                   │
│  │                  │                                                   │
│  │ 3.3 Visualizer设计│ ──────► visualizer.md (产出文档)                    │
│  │     · UI结构     │                                                   │
│  │     · 交互处理    │                                                   │
│  └─────────────────┘                                                     │
│           │                                                              │
│           ▼                                                              │
│  ┌─────────────────┐                                                     │
│  │ 第四阶段：代码实现   │                                                  │
│  ├─────────────────┤                                                     │
│  │ 4.1 服务器逻辑    │ ──────► game.py, state.py, types.py                │
│  │ 4.2 Renderer逻辑 │ ──────► renderer/renderer.py                       │
│  │ 4.3 Visualizer逻辑│ ──────► {game_name}-visualizer/dist/visualizer.js  │
│  │ 4.4 配置文件     │ ──────► game.json                                    │
│  └─────────────────┘                                                     │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 1. 游戏设计阶段

### 1.1 游戏规则制定

**目标**: 明确定义游戏的基本规则，形成 `game_rule.md` **产出文档**。

**需要确定的内容**:
- **游戏目标**: 玩家需要达成什么目标？
- **参与人数**: 支持多少玩家？
- **胜利条件**: 如何判断游戏结束和胜负？
- **特殊规则**: 有无特殊机制（如回合限制、时间限制等）？
- **其他内容**: 任何其他重要内容。

**📚 指导文档**: [01-game-design/game_rule.md](./01-game-design/game_rule.md) - 学习如何编写游戏规则文档

**📝 产出文档**: `game-modules/{your_game}/docs/build/game_rule.md`

---

### 1.2 运行逻辑拆解

**目标**: 将游戏流程拆解为可编程的逻辑步骤，形成 `game_logic.md` **产出文档**。

**需要完成的工作**:
- **游戏流程表**: 整理完整的游戏流程
- **状态机设计**: 定义游戏的所有状态和转换条件
- **动作提取**: 识别所有引起状态变更的玩家动作

**📚 指导文档**: [01-game-design/game_logic.md](./01-game-design/game_logic.md) - 学习如何拆解游戏逻辑

**📝 产出文档**: `game-modules/{your_game}/docs/build/game_logic.md`

---

## 2. 状态与事件设计阶段

### 2.1 游戏状态设计

**目标**: 设计游戏状态的完整数据结构，包括状态过滤规则。

**需要确定的内容**:
- **完整状态结构**: 包含所有游戏数据的完整状态
- **玩家特定视图**: 每个玩家应该看到什么信息（隐藏敏感信息）
- **状态版本管理**: 如何管理状态版本以支持增量同步

**📚 指导文档**: [02-state-events/game_state.md](./02-state-events/game_state.md) - 学习如何设计游戏状态

**📝 产出文档**: `game-modules/{your_game}/docs/build/game_state.md`

---

### 2.2 游戏事件设计

**目标**: 统计并命名所有游戏事件，定义事件结构。

**需要完成的工作**:
- **事件命名**: 为每种游戏事件定义唯一的类型名称
- **事件结构**: 定义每种事件的数据字段
- **触发时机**: 明确每种事件在何时触发

**📚 指导文档**: [02-state-events/game_events.md](./02-state-events/game_events.md) - 学习如何设计游戏事件

**📝 产出文档**: `game-modules/{your_game}/docs/build/game_events.md`

---

## 3. 接口设计阶段

### 3.1 服务器接口设计

**目标**: 设计游戏服务器端的接口实现，基于 `GameInterface`。

**需要实现的方法**:
- `setup()` - 游戏配置
- `get_state()` - 状态获取
- `on_game_event()` - 游戏事件处理
- `on_system_event()` - 系统事件处理
- `initialize()` - 游戏初始化
- `is_game_over()` - 游戏结束检查
- `is_full()` - 满员检查

**📚 指导文档**: [03-interface-design/server.md](./03-interface-design/server.md) - 学习如何设计服务器接口

**📝 产出文档**: `game-modules/{your_game}/docs/build/server.md`

---

### 3.2 Renderer 设计

**目标**: 设计 Python Renderer，负责状态过滤和自然语言渲染。

**需要实现的方法**:
- `initialize()` - 初始化
- `cleanup()` - 清理renderer
- `on_state_update()` - 状态更新处理
- `on_game_event()` - 游戏事件处理
- `handle_client_event()` - 客户端事件预处理

**📚 指导文档**: [03-interface-design/renderer.md](./03-interface-design/renderer.md) - 学习如何设计 Renderer

**📝 产出文档**: `game-modules/{your_game}/docs/build/renderer.md`

---

### 3.3 Visualizer 设计

**目标**: 设计前端 Visualizer，负责游戏的可视化展示。

**需要实现的方法**:
- `initialize(container, context)` - 初始化
- `cleanup()` - 清理资源
- `onStateUpdate(isFull, state, version)` - 状态更新
- `onGameEvent(eventType, data)` - 游戏事件处理

**📚 指导文档**: [03-interface-design/visualizer.md](./03-interface-design/visualizer.md) - 学习如何设计 Visualizer

**📝 产出文档**: `game-modules/{your_game}/docs/build/visualizer.md`

---

## 4. 实现阶段

实现阶段按照以下顺序进行：

| 顺序 | 阶段 | 主要任务 |
|------|------|----------|
| 1 | 服务端逻辑 | 实现 GameInterface，处理状态和事件 |
| 2 | Renderer | 实现 RendererBase，处理状态过滤和事件转换 |
| 3 | Visualizer | 实现 VisualizerInstance，提供可视化界面 |
| 4 | game.json | 编写配置文件，确保文件映射正确 |

详细实现指南请参考 [04-implementation/README.md](./04-implementation/README.md)。

## 快速导航

### 📚 指导文档（本文档）

| 阶段 | 指导文档 | 用途 |
|------|----------|------|
| 游戏设计 | [01-game-design/game_rule.md](./01-game-design/game_rule.md) | 学习编写游戏规则 |
| 游戏设计 | [01-game-design/game_logic.md](./01-game-design/game_logic.md) | 学习拆解游戏逻辑 |
| 状态与事件 | [02-state-events/game_state.md](./02-state-events/game_state.md) | 学习设计游戏状态 |
| 状态与事件 | [02-state-events/game_events.md](./02-state-events/game_events.md) | 学习设计游戏事件 |
| 接口设计 | [03-interface-design/server.md](./03-interface-design/server.md) | 学习设计服务器接口 |
| 接口设计 | [03-interface-design/renderer.md](./03-interface-design/renderer.md) | 学习设计 Renderer |
| 接口设计 | [03-interface-design/visualizer.md](./03-interface-design/visualizer.md) | 学习设计 Visualizer |
| 实现 | [04-implementation/README.md](./04-implementation/README.md) | 学习代码实现 |

### 📝 产出文档（你的游戏模块）

在你的游戏模块目录 `game-modules/{your_game}/docs/build/` 中创建以下文档：

| 阶段 | 产出文档 | 用途 |
|------|----------|------|
| 游戏设计 | `game_rule.md` | 你的游戏规则 |
| 游戏设计 | `game_logic.md` | 你的游戏逻辑 |
| 状态与事件 | `game_state.md` | 你的状态设计 |
| 状态与事件 | `game_events.md` | 你的事件设计 |
| 接口设计 | `server.md` | 你的服务器接口设计 |
| 接口设计 | `renderer.md` | 你的 Renderer 设计 |
| 接口设计 | `visualizer.md` | 你的 Visualizer 设计 |

---

## 开发检查清单

在开始编码前，确保已在你的游戏模块中完成以下设计文档：

- [ ] `docs/game_rule.md` - 游戏规则已明确
- [ ] `docs/game_logic.md` - 运行逻辑已拆解
- [ ] `docs/game_state.md` - 状态结构已设计
- [ ] `docs/game_events.md` - 事件已定义
- [ ] `docs/server.md` - 服务器接口已规划
- [ ] `docs/renderer.md` - Renderer 已设计
- [ ] `docs/visualizer.md` - Visualizer 已设计

完成以上所有设计文档后，参考 [04-实现阶段](./04-implementation/) 中的指示开始实际的代码实现。

---

**最后更新**: 2026-04-09
