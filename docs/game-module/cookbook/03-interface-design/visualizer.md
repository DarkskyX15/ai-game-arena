# Visualizer 设计指南

> **阶段**: 3.3 接口设计  
> **目标**: 设计前端 Visualizer，负责游戏的可视化展示  
> **产出文件**: `game-modules/{your_game}/docs/visualizer.md`

---

## 概述

Visualizer 是 AIGA 前端的游戏可视化组件，负责：
1. **UI 渲染**: 将游戏状态渲染为可视化界面
2. **用户交互**: 处理用户输入和游戏操作
3. **事件展示**: 展示游戏事件和动画效果
4. **状态响应**: 响应状态更新并刷新界面

> **重要说明**: 游戏状态的同步（WebSocket 连接、状态更新接收等）由 AIGA 前端框架的固定代码自动处理，Visualizer **不需要**实现状态同步逻辑。Visualizer 仅负责完成从游戏状态到 UI 页面的可视化过程。

### 技术选型（重要）

在开始 Visualizer 设计之前，必须先确定技术方案：

| 方案 | 说明 | 适用场景 |
|------|------|----------|
| **原生 JavaScript** | 使用纯 JavaScript + HTML + CSS 编写，不依赖前端框架 | 简单游戏、快速原型、对框架无依赖需求 |
| **Vue 3** | 使用 npm-package/aiga 提供的脚手架工具创建 Vue 3 项目 | 复杂交互、组件化需求、需要现代开发体验 |

**选型建议**:
- 如果游戏 UI 较简单，状态展示为主，选择 **原生 JavaScript**
- 如果游戏有复杂的交互逻辑、多组件协作，选择 **Vue 3**

**注意**: 技术选型会影响后续的设计细节和实现方式，务必在设计文档编写前确定。

---

## Visualizer 接口规范

### 类型定义

源码位置: [index.ts](../../../frontend/src/types/index.ts)

```typescript
export interface VisualizerContext {
  gameId: string
  gameType: string
  playerId: string | null
  mode: 'player' | 'viewer'
  getState: () => { state: any; version: number }
  sendGameEvent: (eventType: string, data: any) => Promise<void>
  getBlob: (filename: string) => Promise<string | null>
}

export interface VisualizerInstance {
  initialize(container: HTMLElement, context: VisualizerContext): void
  cleanup(): void
  onStateUpdate(isFull: boolean, state: any, version: number): void
  onGameEvent(eventType: string, data: any): void
}
```

### 必须实现的方法

| 方法 | 作用 | 调用时机 |
|------|------|----------|
| `initialize(container, context)` | 初始化 Visualizer，创建 UI | Visualizer 被加载时 |
| `cleanup()` | 清理资源，移除事件监听 | Visualizer 被销毁时 |
| `onStateUpdate(isFull, state, version)` | 响应状态更新，刷新 UI | 接收到服务器状态更新时 |
| `onGameEvent(eventType, data)` | 处理游戏事件 | 接收到服务器游戏事件时 |

### Context 属性

| 属性 | 类型 | 说明 |
|------|------|------|
| `gameId` | string | 游戏 ID |
| `gameType` | string | 游戏类型 |
| `playerId` | string \| null | 当前玩家 ID（观战模式为 null） |
| `mode` | 'player' \| 'viewer' | 模式：玩家或观战 |
| `getState` | () => {state, version} | 获取当前游戏状态 |
| `sendGameEvent` | (eventType, data) => Promise<void> | 发送游戏事件到服务器 |
| `getBlob` | (filename) => Promise<string \| null> | 获取资源文件的 Blob URL |

---

## Visualizer 文档内容要点

### 1. 类结构设计

**需要明确的内容**:
- Visualizer 类的名称和实现方式？
- 需要哪些内部属性来维护状态和 DOM 引用？
- 是否需要额外的辅助函数或类？

**必须满足的要求**:
- **必须实现 `VisualizerInstance` 接口**，这是与 AIGA 前端集成的必要条件
- **必须暴露 `createVisualizer` 函数到 `window` 对象** - AIGA 前端通过 `window.createVisualizer()` 创建 Visualizer 实例
- 类名建议以游戏名称命名，如 `GuessNumberVisualizer`

**导出示例**:
```typescript
// visualizer.ts 入口文件
class GuessNumberVisualizer implements VisualizerInstance {
  // ... 实现接口方法
}

// 创建 Visualizer 实例的工厂函数
function createVisualizer(): VisualizerInstance {
  return new GuessNumberVisualizer();
}

// 暴露到全局 window 对象，供 AIGA 前端调用
(window as any).createVisualizer = createVisualizer;

export default GuessNumberVisualizer;
export { createVisualizer };
```

**技术选型与类结构的关系**:

| 技术方案 | 类结构特点 | 注意事项 |
|----------|------------|----------|
| **原生 JavaScript** | 使用 ES6 Class 或构造函数定义，手动管理 DOM | 需要自行管理状态绑定和事件监听 |
| **Vue 3** | 使用 Vue 组件（Options API 或 Composition API），框架管理响应式 | 需要正确处理 `container` 与 Vue 挂载点的关系 |

**推荐设计**:
- **DOM 引用管理**: 使用对象存储常用 DOM 元素引用，如 `this.elements = { container, input, button, ... }`
- **辅助函数**: 将 UI 更新、事件处理等逻辑拆分为独立方法

**注意点**:
- 保持类的职责单一，专注于 UI 渲染和用户交互
- 复杂 UI 逻辑拆分为独立方法
- 避免直接修改传入的 state 对象

---

### 2. 方法实现设计

#### 2.1 initialize(container, context)

**职责**: 初始化 Visualizer，创建 UI 结构，绑定事件监听

**实现要点**:
1. 保存 `container` 和 `context` 引用供后续使用
2. 创建完整的 UI 结构（考虑玩家模式与观战模式的差异）
3. 绑定用户交互事件（点击、输入等）
4. 如果有初始状态，调用自己封装的 UI 更新函数进行初始化显示（不要直接调用 `onStateUpdate`，该方法由框架调用）

**注意点**:
- 确保容器元素为空或正确处理已有内容
- 事件绑定后应保存引用以便 cleanup 时移除
- 根据 `context.mode` 动态调整 UI（玩家模式显示输入控件，观战模式隐藏）

#### 2.2 cleanup()

**职责**: 清理资源，防止内存泄漏

**实现要点**:
1. 清空容器内的所有 DOM 元素
2. 移除所有绑定的事件监听器
3. 清理定时器、动画等异步操作
4. 释放对 DOM 元素和 context 的引用

**注意点**:
- 确保事件监听器正确移除，避免内存泄漏
- 清理操作应幂等（多次调用不会出错）

#### 2.3 onStateUpdate(isFull, state, version)

**职责**: 响应状态更新，刷新 UI 显示

**实现要点**:
1. 使用传入的 `state` 参数更新 UI（不要保存到实例属性）
2. 根据 `isFull` 优化渲染性能（全量更新时重置，增量更新时局部更新）
3. 处理玩家模式与观战模式的显示差异

**注意点**:
- 游戏状态始终由 `context.getState()` 提供，不需要在 Visualizer 中额外保存状态副本
- 避免直接修改传入的 state 对象
- **同一 UI 元素不要同时依赖 `onStateUpdate` 和 `onGameEvent` 更新**（见第4节设计建议）

#### 2.4 onGameEvent(eventType, data)

**职责**: 处理游戏事件，展示动画效果或临时提示

**实现要点**:
1. 使用事件分发模式（switch 或对象映射）处理不同事件
2. 展示适当的动画效果增强用户体验
3. 更新相关 UI 组件反映事件结果

**注意点**:
- 事件类型必须与 `game_events.md` 中定义的一致
- **同一 UI 元素不要同时依赖 `onStateUpdate` 和 `onGameEvent` 更新**（见第4节设计建议）
- 动画效果应适度，不影响游戏流畅性
- 未知事件可以选择忽略或记录日志

#### 2.5 多实例的 CustomEvent 隔离

> 当同一页面存在多个 Visualizer 实例（如 DevTool 的双人调试模式），通过 `window.dispatchEvent(CustomEvent)` 传递事件时，**必须对事件名加 scope**，防止跨实例事件泄漏。

**问题**：不加 scope 的事件名（如 `game-event`）会被所有实例的 `window.addEventListener` 接收到，导致每个实例的 UI 被其他实例的事件驱动，产生重复更新。

**修复**：使用 `context.getVID()` 为每个实例生成唯一 ID，对事件名做 scope：

```typescript
class MyVisualizer implements VisualizerInstance {
  private instanceId: string = ''

  initialize(container: HTMLElement, context: VisualizerContext): void {
    this.instanceId = String(context.getVID())   // 平台提供的递增正整数

    // 在 Vue 组件中:
    window.addEventListener(`game-state-update-${this.instanceId}`, handler)
    window.addEventListener(`game-event-${this.instanceId}`, handler)
  }

  onStateUpdate(_isFull: boolean, state: any, version: number): void {
    window.dispatchEvent(new CustomEvent(`game-state-update-${this.instanceId}`, {
      detail: { state, version }
    }))
  }

  onGameEvent(eventType: string, data: any): void {
    window.dispatchEvent(new CustomEvent(`game-event-${this.instanceId}`, {
      detail: { eventType, data }
    }))
  }

  cleanup(): void {
    window.removeEventListener(`game-state-update-${this.instanceId}`, handler)
    window.removeEventListener(`game-event-${this.instanceId}`, handler)
  }
}
```

**关键点**:
- `context.getVID()` 返回该 Visualizer 实例的唯一递增正整数
- 事件名格式: `{event-name}-{instanceId}`
- `addEventListener` 和 `removeEventListener` 必须使用相同的 scope 名称
- `cleanup()` 中务必移除监听器，防止内存泄漏

---

### 3. UI 设计

#### 3.1 核心要求

**必须支持两种模式**：
- **玩家模式** (`context.mode === 'player'`): 当前玩家可以执行操作、发送事件
- **观战模式** (`context.mode === 'viewer'`): 仅查看游戏状态，不能执行操作

**模式差异处理**:
- 根据 `context.mode` 动态调整 UI
- 观战模式应隐藏输入控件和操作按钮
- 观战模式显示适当的提示（如 "观战模式 - 等待玩家操作"）

#### 3.2 设计自由度

- **排版布局**: 可根据游戏类型自由设计，无强制布局要求
- **视觉风格**: 可根据游戏主题自由设计配色、字体、动画等
- **响应式**: 建议适配不同屏幕尺寸，但具体实现方式自由决定

#### 3.3 建议

- 保持 UI 清晰直观，便于玩家理解游戏状态
- 重要信息（如当前回合、玩家得分）应突出显示
- 考虑加载状态和错误状态的 UI 反馈

---

### 4. 状态更新与事件处理的设计建议

#### 4.1 与 game_events.md 的关联

**重要原则**: Visualizer 中处理的所有事件（接收和发送）必须与 `game_events.md` 中定义的事件保持一致。

- 事件类型名称必须与 `game_events.md` 中的定义完全匹配
- 事件数据结构必须符合 `game_events.md` 中的规范
- 发送的 C2S 事件和接收的 S2C 事件都要遵循文档定义

#### 4.2 关键设计原则

由于单个 WebSocket 连接中的消息顺序是可控的，Visualizer 的设计取决于服务端选择的设计范式：

| 范式 | 服务端设计 | Visualizer 约束 |
|------|-----------|----------------|
| **范式1: 状态优先** | 在事件处理函数末尾，**先触发状态同步，再发送游戏事件** | Visualizer 可以混合依赖 `onStateUpdate` 和 `onGameEvent`，因为状态更新先于游戏事件到达 |
| **范式2: 无特殊设计** | 服务端不保证状态更新与游戏事件的发送顺序 | Visualizer **不能**混合依赖状态和事件。单个行为的 UI 更新来源必须二选一：<br>① **状态驱动**：从 `onStateUpdate` 的状态中抽取行为所需信息<br>② **事件驱动**：从 `onGameEvent` 的事件数据中获取完整信息（要求事件携带完整数据） |

**设计要点**:
- **范式1 下**：Visualizer 可以自由选择混合使用状态和事件来更新 UI
- **范式2 下**：必须明确每个 UI 元素的更新来源（状态或事件，二选一）
  - 方式1（状态驱动）适用于展示游戏当前状态的元素
  - 方式2（事件驱动）适用于需要即时反馈或动画效果的场景

**参考**：具体设计范式见 [server.md](./server.md) 中的详细说明。

#### 4.3 事件处理表（核心产出）

必须提供清晰的事件处理表，说明各游戏事件的处理方式：

| 事件类型 | 处理方法 | UI 响应 | 更新方式 | 动画效果 |
|----------|----------|---------|----------|----------|
| {event_type} | {方法名} | {UI 更新说明} | 状态更新/事件更新 | {动画描述} |

---

### 5. 用户交互设计

#### 5.1 交互流程

1. 在 `initialize()` 中绑定事件监听器
2. 用户操作时，在事件处理函数中进行验证
3. 验证通过后，调用 `context.sendGameEvent()` 发送事件到服务器
4. 提供适当的反馈（成功、错误、加载状态）

#### 5.2 用户操作表（核心产出）

必须提供清晰的用户操作表：

| 操作 | 触发方式 | 处理函数 | 验证逻辑 | 发送到服务器 |
|------|----------|----------|----------|--------------|
| {操作名称} | {点击/输入/快捷键} | {方法名} | {验证规则} | {game_event} |

#### 5.3 重要提示

- 验证逻辑应与 `game_logic.md` 中的动作提取对应
- **发送的 game_event 格式必须与 `game_events.md` 中的设计完全一致**
- 发送事件前验证，避免无效请求
- 提供清晰的错误提示

#### 5.4 错误处理

**需要明确的内容**:
- 如何处理用户输入验证失败？
- 如何处理服务器返回的错误？
- 如何向用户展示错误信息？

**设计要点**:
- **客户端验证**: 在发送事件前进行本地验证，提供即时反馈
- **服务器错误**: 处理服务器返回的错误消息，展示给用户
- **错误展示**: 使用非阻塞的方式展示错误（如提示条、浮动提示），避免使用 `alert` 打断用户体验

**注意点**:
- 客户端验证是用户体验的第一道防线，但服务器验证才是最终保障
- 错误信息应该清晰、具体，告诉用户如何修正
- 考虑网络错误和超时情况的处理

---

### 6. 样式与主题设计

**需要明确的内容**:
- 采用何种视觉风格？
- 主色调和配色方案？
- 响应式适配策略？
- 是否需要使用图片、音频等资源文件？

**设计要点**:
- **主色调**: 选择符合游戏主题的主色和辅助色
- **字体规范**: 定义标题、正文、提示等不同层级的字体大小
- **间距系统**: 使用一致的间距（如 4px、8px、16px 等）
- **响应式**: 使用相对单位（%, rem, flex, grid）适配不同屏幕

**资源文件使用**:

如果 Visualizer 需要使用图片、音频等资源文件：

1. **资源文件位置**: 将资源文件放在 Visualizer 项目目录中，与 manifest 配置对应
2. **获取资源**: 使用 `context.getBlob(filename)` 获取资源的 Blob URL
3. **使用方式**:
   ```javascript
   const imageUrl = await this.context.getBlob('images/card.png');
   imgElement.src = imageUrl;
   ```

**注意点**:
- 保持视觉一致性，遵循设计系统
- 考虑深色/浅色主题支持
- 确保足够的对比度，提升可读性
- 动画效果应流畅，不影响性能
- 资源文件应优化大小，避免加载过慢

---

## 文档撰写建议

### 设计顺序建议
1. **确定技术选型** - 原生 JavaScript 或 Vue 3
2. **设计类结构** - 定义 Visualizer 类的属性和方法
3. **设计 UI 布局** - 确定整体界面结构（考虑两种模式）
4. **设计事件处理** - 确定各游戏事件的处理方式和更新来源
5. **设计用户交互** - 确定用户操作和验证逻辑
6. **设计样式主题** - 确定视觉风格和配色

### 核心产出物
- **类结构定义**: Visualizer 类的名称、属性、方法
- **事件处理表**: 说明各游戏事件的处理方式、UI 响应、更新来源、动画效果
- **用户操作表**: 说明用户操作、验证逻辑和对应 game_event
- **样式规范**: 颜色、字体、间距等设计规范

### 与前后文档衔接
- **事件处理**必须与 `game_events.md` 中的事件定义对应
- **用户操作**必须与 `game_logic.md` 中的动作提取对应
- **状态显示**必须与 `game_state.md` 中的状态结构一致

### 实用性优先
- 设计应便于前端实现
- 复杂 UI 拆分为独立组件或方法
- 考虑异常情况和边界条件
- 保持代码可测试性

---

## 下一步

完成 Visualizer 设计后，进入 [04-implementation/README.md](../04-implementation/README.md) 查看实现指南。

---

**参考**: [Visualizer 类型定义](../../../frontend/src/types/index.ts)
