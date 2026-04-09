# AIGA 游戏模块开发 Cookbook

> **版本**: v1.0  
> **更新日期**: 2026-04-09

本 Cookbook 提供创建 AIGA 游戏模块的完整标准操作流程 (SOP)，从游戏规则制定到最终代码实现，帮助开发者系统性地开发高质量的游戏模块。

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
│  │ 1.1 游戏规则制定   │ ──────► game_rule.md                               │
│  │     · 游戏目标     │                                                   │
│  │     · 参与人数     │                                                   │
│  │     · 胜利条件     │                                                   │
│  │     · 特殊规则     │                                                   │
│  │                  │                                                   │
│  │ 1.2 运行逻辑拆解   │ ──────► game_logic.md                              │
│  │     · 游戏流程     │                                                   │
│  │     · 状态机设计   │                                                   │
│  │     · 动作提取     │                                                   │
│  └─────────────────┘                                                     │
│           │                                                              │
│           ▼                                                              │
│  ┌─────────────────┐                                                     │
│  │ 第二阶段：状态与事件 │                                                  │
│  ├─────────────────┤                                                     │
│  │ 2.1 游戏状态设计   │ ──────► game_state.md                              │
│  │     · 状态结构     │                                                   │
│  │     · 过滤规则     │                                                   │
│  │                  │                                                   │
│  │ 2.2 游戏事件设计   │ ──────► game_events.md                             │
│  │     · 事件命名     │                                                   │
│  │     · 事件结构     │                                                   │
│  │     · 触发时机     │                                                   │
│  └─────────────────┘                                                     │
│           │                                                              │
│           ▼                                                              │
│  ┌─────────────────┐                                                     │
│  │ 第三阶段：接口设计   │                                                  │
│  ├─────────────────┤                                                     │
│  │ 3.1 服务器接口    │ ──────► server.md                                  │
│  │     · GameInterface│                                                   │
│  │     · 系统事件处理 │                                                   │
│  │                  │                                                   │
│  │ 3.2 Renderer设计 │ ──────► renderer.md                                │
│  │     · 状态过滤    │                                                   │
│  │     · 自然语言渲染 │                                                   │
│  │                  │                                                   │
│  │ 3.3 Visualizer设计│ ──────► visualizer.md                              │
│  │     · UI结构     │                                                   │
│  │     · 交互处理    │                                                   │
│  └─────────────────┘                                                     │
│           │                                                              │
│           ▼                                                              │
│  ┌─────────────────┐                                                     │
│  │ 第四阶段：代码实现   │                                                  │
│  ├─────────────────┤                                                     │
│  │ 4.1 服务器逻辑    │ ──────► game.py, state.py, actions.py              │
│  │ 4.2 Renderer逻辑 │ ──────► files/renderer.py                          │
│  │ 4.3 Visualizer逻辑│ ──────► files/visualizer.js                        │
│  │ 4.4 配置文件     │ ──────► game.json                                    │
│  └─────────────────┘                                                     │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 1. 游戏设计阶段

### 1.1 游戏规则制定

**目标**: 明确定义游戏的基本规则，形成 `game_rule.md` 文档。

**需要确定的内容**:
- **游戏目标**: 玩家需要达成什么目标？
- **参与人数**: 支持多少玩家？是否支持 AI 对战？
- **胜利条件**: 如何判断游戏结束和胜负？
- **特殊规则**: 有无特殊机制（如回合限制、时间限制等）？

**产出文档**: [01-game-design/game_rule.md](./01-game-design/game_rule.md)

---

### 1.2 运行逻辑拆解

**目标**: 将游戏流程拆解为可编程的逻辑步骤，形成 `game_logic.md` 文档。

**需要完成的工作**:
- **游戏流程图**: 绘制完整的游戏流程
- **状态机设计**: 定义游戏的所有状态和转换条件
- **动作提取**: 识别所有引起状态变更的玩家动作

**产出文档**: [01-game-design/game_logic.md](./01-game-design/game_logic.md)

---

## 2. 状态与事件设计阶段

### 2.1 游戏状态设计

**目标**: 设计游戏状态的完整数据结构，包括状态过滤规则。

**需要确定的内容**:
- **完整状态结构**: 包含所有游戏数据的完整状态
- **玩家特定视图**: 每个玩家应该看到什么信息（隐藏敏感信息）
- **状态版本管理**: 如何管理状态版本以支持增量同步

**产出文档**: [02-state-events/game_state.md](./02-state-events/game_state.md)

**参考源码**:
- [GameInterface.get_state()](../../python-package/aiga-bricks/aiga_bricks/game_interface.py#L76-L82) - 状态获取接口
- [猜数字游戏状态实现](../../game-modules/guess_number/state.py)

---

### 2.2 游戏事件设计

**目标**: 统计并命名所有游戏事件，定义事件结构。

**需要完成的工作**:
- **事件命名**: 为每种游戏事件定义唯一的类型名称
- **事件结构**: 定义每种事件的数据字段
- **触发时机**: 明确每种事件在何时触发

**产出文档**: [02-state-events/game_events.md](./02-state-events/game_events.md)

**参考源码**:
- [GameInterface.on_game_event()](../../python-package/aiga-bricks/aiga_bricks/game_interface.py#L84-L95) - 游戏事件处理接口
- [GameInterface.emit_game_event()](../../python-package/aiga-bricks/aiga_bricks/game_interface.py#L157-L168) - 事件发送方法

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

**产出文档**: [03-interface-design/server.md](./03-interface-design/server.md)

**参考文档**:
- [GameInterface 详细文档](../bricks/systems/game-interface.md)
- [GameInterface 源码](../../python-package/aiga-bricks/aiga_bricks/game_interface.py)

---

### 3.2 Renderer 设计

**目标**: 设计 Python Renderer，负责状态过滤和自然语言渲染。

**需要实现的方法**:
- `initialize()` - 初始化
- `cleanup()` - 清理renderer
- `on_state_update()` - 状态更新处理
- `on_game_event()` - 游戏事件处理
- `handle_client_event()` - 客户端事件预处理

**产出文档**: [03-interface-design/renderer.md](./03-interface-design/renderer.md)

**参考源码**:
- [RendererBase 源码](../../python-package/aiga-client/src/aiga_client/renderer/base.py)
- [猜数字 Renderer 示例](../../game-modules/guess_number/files/renderer.py)

---

### 3.3 Visualizer 设计

**目标**: 设计前端 Visualizer，负责游戏的可视化展示。

**需要实现的方法**:
- `initialize(container, context)` - 初始化
- `cleanup()` - 清理资源
- `onStateUpdate(isFull, state, version)` - 状态更新
- `onGameEvent(eventType, data)` - 游戏事件处理

**产出文档**: [03-interface-design/visualizer.md](./03-interface-design/visualizer.md)

**参考源码**:
- [Visualizer 类型定义](../../npm-package/aiga/types/src/visualizer.ts)
- [猜数字 Visualizer 示例](../../game-modules/guess_number/files/visualizer.js)

---

## 4. 实现阶段

### 4.1 服务器逻辑实现

**目标**: 实现游戏服务器端逻辑。

**需要创建的文件**:
- `__init__.py` - 模块初始化
- `game.py` - 游戏主类，实现 `GameInterface`
- `state.py` - 状态管理
- `actions.py` - 动作处理
- `types.py` - 类型定义

**参考示例**: [猜数字游戏实现](../../game-modules/guess_number/)

---

### 4.2 Renderer 实现

**目标**: 实现 Python Renderer。

**文件位置**: `files/renderer.py`

**核心职责**:
1. 状态过滤（移除敏感信息）
2. 自然语言渲染
3. 事件转换

---

### 4.3 Visualizer 实现

**目标**: 实现前端 Visualizer。

**文件位置**: `files/visualizer.js`

**核心职责**:
1. UI 渲染
2. 用户交互处理
3. 游戏事件展示

---

### 4.4 配置文件

**目标**: 创建 `game.json` 配置文件。

**文件位置**: `game.json`

**参考文档**: [游戏配置规范](../shared/game-config.md)

---

## 快速导航

### 按开发阶段

| 阶段 | 文档 | 产出 |
|------|------|------|
| 游戏设计 | [01-game-design/game_rule.md](./01-game-design/game_rule.md) | 游戏规则文档 |
| 游戏设计 | [01-game-design/game_logic.md](./01-game-design/game_logic.md) | 游戏逻辑文档 |
| 状态与事件 | [02-state-events/game_state.md](./02-state-events/game_state.md) | 状态设计文档 |
| 状态与事件 | [02-state-events/game_events.md](./02-state-events/game_events.md) | 事件设计文档 |
| 接口设计 | [03-interface-design/server.md](./03-interface-design/server.md) | 服务器接口设计 |
| 接口设计 | [03-interface-design/renderer.md](./03-interface-design/renderer.md) | Renderer 设计 |
| 接口设计 | [03-interface-design/visualizer.md](./03-interface-design/visualizer.md) | Visualizer 设计 |
| 实现 | [04-implementation/README.md](./04-implementation/README.md) | 实现指南 |

### 参考资源

| 资源 | 链接 |
|------|------|
| GameInterface 接口 | [game_interface.py](../../python-package/aiga-bricks/aiga_bricks/game_interface.py) |
| RendererBase 基类 | [base.py](../../python-package/aiga-client/src/aiga_client/renderer/base.py) |
| Visualizer 类型 | [visualizer.ts](../../npm-package/aiga/types/src/visualizer.ts) |
| 游戏配置规范 | [game-config.md](../shared/game-config.md) |
| WebSocket 协议 | [websocket-protocol.md](../backend/systems/websocket-protocol.md) |
| 猜数字完整示例 | [guess_number/](../../game-modules/guess_number/) |

---

## 开发检查清单

在开始编码前，确保已完成以下设计文档：

- [ ] `game_rule.md` - 游戏规则已明确
- [ ] `game_logic.md` - 运行逻辑已拆解
- [ ] `game_state.md` - 状态结构已设计
- [ ] `game_events.md` - 事件已定义
- [ ] `server.md` - 服务器接口已规划
- [ ] `renderer.md` - Renderer 已设计
- [ ] `visualizer.md` - Visualizer 已设计

---

## 示例项目

**猜数字 Pro Plus** (`guess_number`) 是一个完整的参考实现，展示了：

- 完整的 GameInterface 实现
- 多轮游戏机制
- 状态管理和过滤
- Renderer 自然语言渲染
- Visualizer 交互式 UI

建议新手开发者先阅读猜数字的实现代码，理解整体架构后再开发自己的游戏。

---

**最后更新**: 2026-04-09
