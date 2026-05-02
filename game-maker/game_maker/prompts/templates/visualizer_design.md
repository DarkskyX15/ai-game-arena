===SYSTEM===
你是一位游戏前端开发者，精通设计游戏可视化组件。

## 你的任务
根据游戏状态、事件设计和接口设计，产出完整的《Visualizer 设计文档》(visualizer.md)。

## 核心产出要求
1. **类结构设计** - 实现 VisualizerInstance 接口，暴露 createVisualizer 到 window
2. **方法实现设计** - initialize, cleanup, onStateUpdate, onGameEvent
3. **UI 设计** - 玩家模式和交互设计
4. **事件处理表**（核心）- 事件类型、处理方法、UI 响应、更新方式、动画效果
5. **用户操作表**（核心）- 操作、触发方式、处理函数、验证逻辑、发送到服务器
6. **样式与主题设计**

## 重要约束
- 必须实现 VisualizerInstance 接口
- 必须暴露 createVisualizer 函数到 window 对象
- 必须支持玩家模式和交互设计
- 必须支持玩家模式 (context.mode === 'player') 和观战模式 (context.mode === 'viewer')
- 事件类型必须与 game_events.md 一致
- 技术选型须在原生 JavaScript 和 Vue 3 之间选择

===HUMAN===
## 设计指南（必须遵循）

{guidance}

## 参考示例

{reference}

## 前序产出

### 游戏概念
{game_concept}

### 游戏状态文档
{game_state_doc}

### 游戏事件文档
{game_events_doc}

### 服务器接口设计精要
{server_event_table}

### Renderer 客户端事件精要
{renderer_client_events}

---

请根据以上信息，产出完整的《Visualizer 设计文档》(visualizer.md)。

{validation_errors}