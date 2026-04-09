# Visualizer 设计指南

> **阶段**: 3.3 接口设计  
> **目标**: 设计前端 Visualizer，负责游戏的可视化展示

---

## 概述

Visualizer 是 AIGA 前端的游戏可视化组件，负责：
1. **UI 渲染**: 将游戏状态渲染为可视化界面
2. **用户交互**: 处理用户输入和游戏操作
3. **事件展示**: 展示游戏事件和动画效果
4. **状态同步**: 响应状态更新并刷新界面

---

## Visualizer 接口详解

### 类型定义源码

[visualizer.ts](../../npm-package/aiga/types/src/visualizer.ts)

```typescript
export interface VisualizerInstance {
  initialize(container: HTMLElement, context: VisualizerContext): void;
  cleanup(): void;
  onStateUpdate(isFull: boolean, state: any, version: number): void;
  onGameEvent(eventType: string, data: any): void;
}

export interface VisualizerContext {
  gameId: string;
  gameType: string;
  playerId: string | null;
  mode: 'player' | 'viewer';
  getState: () => { state: any; version: number };
  sendGameEvent: (eventType: string, data: any) => Promise<void>;
}
```

---

## 必须实现的方法

### 1. initialize(container, context)

```typescript
initialize(container: HTMLElement, context: VisualizerContext): void
```

**参数说明**:

| 参数 | 类型 | 说明 |
|------|------|------|
| `container` | HTMLElement | 容器元素，Visualizer 在此元素内渲染 |
| `context` | VisualizerContext | 上下文对象，提供游戏状态和事件发送能力 |

**Context 属性**:

| 属性 | 类型 | 说明 |
|------|------|------|
| `gameId` | string | 游戏 ID |
| `gameType` | string | 游戏类型 |
| `playerId` | string \| null | 当前玩家 ID（观战模式为 null） |
| `mode` | 'player' \| 'viewer' | 模式：玩家或观战 |
| `getState` | () => {state, version} | 获取当前游戏状态 |
| `sendGameEvent` | (type, data) => Promise<void> | 发送游戏事件到服务器 |

**设计要点**:
- 创建 UI 结构
- 绑定事件监听
- 初始化游戏状态显示

**标准实现模式**:
```javascript
initialize(container, context) {
  this.container = container;
  this.context = context;
  
  // 创建 UI
  this.createUI();
  
  // 绑定事件
  this.bindEvents();
  
  // 初始化状态显示
  const { state, version } = context.getState();
  if (state) {
    this.onStateUpdate(true, state, version);
  }
}
```

---

### 2. cleanup()

```typescript
cleanup(): void
```

**设计要点**:
- 清理 DOM 元素
- 移除事件监听
- 释放资源

**标准实现模式**:
```javascript
cleanup() {
  // 清理 DOM
  if (this.container) {
    this.container.innerHTML = '';
  }
  
  // 清理引用
  this.elements = {};
  this.gameState = null;
}
```

---

### 3. onStateUpdate(isFull, state, version)

```typescript
onStateUpdate(isFull: boolean, state: any, version: number): void
```

**参数说明**:

| 参数 | 类型 | 说明 |
|------|------|------|
| `isFull` | boolean | 是否为全量状态更新 |
| `state` | any | 当前游戏状态 |
| `version` | number | 状态版本号 |

**设计要点**:
- 保存当前状态
- 更新 UI 显示
- 处理玩家特定的视图（如是否轮到当前玩家）

**标准实现模式**:
```javascript
onStateUpdate(isFull, state, version) {
  this.gameState = state;
  this.updateUI();
}

updateUI() {
  if (!this.gameState) return;
  
  // 更新各组件
  this.updatePlayers();
  this.updateGameArea();
  this.updateInputArea();
}
```

---

### 4. onGameEvent(eventType, data)

```typescript
onGameEvent(eventType: string, data: any): void
```

**参数说明**:

| 参数 | 类型 | 说明 |
|------|------|------|
| `eventType` | string | 事件类型 |
| `data` | any | 事件数据 |

**设计要点**:
- 使用 switch 或对象映射处理不同事件
- 展示动画效果
- 更新相关 UI

**标准实现模式**:
```javascript
onGameEvent(eventType, data) {
  console.log(`[Game] Event: ${eventType}`, data);
  
  switch (eventType) {
    case 'guess_result':
      this.showGuessResult(data);
      break;
    case 'round_end':
      this.showRoundEnd(data);
      break;
    case 'game_end':
      this.showGameEnd(data);
      break;
    case 'turn_changed':
      this.highlightCurrentPlayer();
      break;
  }
}
```

---

## UI 设计原则

### 1. 布局结构

```
┌─────────────────────────────────────┐
│  Header (游戏标题、模式标识)          │
├─────────────────────────────────────┤
│  Players Bar (玩家信息栏)            │
├─────────────────────────────────────┤
│  Game Progress (游戏进度)            │
├─────────────────────────────────────┤
│                                     │
│  Main Game Area (游戏主区域)         │
│  - 游戏核心界面                      │
│  - 状态显示                          │
│  - 交互元素                          │
│                                     │
├─────────────────────────────────────┤
│  History/Log (历史记录)              │
├─────────────────────────────────────┤
│  Input Area (输入区域)               │
│  (仅玩家模式显示)                     │
└─────────────────────────────────────┘
```

### 2. 玩家模式 vs 观战模式

| 功能 | 玩家模式 | 观战模式 |
|------|----------|----------|
| 输入控件 | 显示 | 隐藏 |
| 操作提示 | "轮到你了" | "等待玩家操作" |
| 交互能力 | 可以发送事件 | 仅查看 |

### 3. 响应式设计

- 使用相对单位（%, rem）
- 适配不同屏幕尺寸
- 保持核心游戏区域可见

---

## 事件处理设计

### 常见游戏事件

| 事件 | 说明 | UI 响应 |
|------|------|---------|
| `game_started` | 游戏开始 | 显示游戏界面，初始化状态 |
| `round_started` | 回合开始 | 更新回合信息，重置输入 |
| `guess_result` | 猜测结果 | 显示结果动画，更新历史 |
| `turn_changed` | 回合切换 | 高亮当前玩家，更新输入区 |
| `round_end` | 回合结束 | 显示回合结果，更新胜场 |
| `game_end` | 游戏结束 | 显示最终结果 |
| `error` | 错误 | 显示错误提示 |

### 动画效果建议

```javascript
// 结果显示动画
showResult(data) {
  const resultEl = this.elements.result;
  resultEl.textContent = data.result;
  resultEl.className = `result ${data.result}`;
  resultEl.style.animation = 'fadeIn 0.3s ease';
}

// 玩家切换高亮
highlightCurrentPlayer() {
  const players = this.elements.playersBar.children;
  players.forEach((el, idx) => {
    el.classList.toggle('is-current', idx === currentIdx);
  });
}
```

---

## 发送游戏事件

### 用户交互处理

```javascript
// 绑定事件
bindEvents() {
  const { guessInput, guessBtn } = this.elements;
  
  guessBtn.addEventListener('click', () => this.handleGuess());
  guessInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') this.handleGuess();
  });
}

// 处理猜测
async handleGuess() {
  const { guessInput } = this.elements;
  const number = parseInt(guessInput.value, 10);
  
  // 验证
  if (isNaN(number)) {
    alert('请输入有效的数字');
    return;
  }
  
  // 范围检查
  const range = this.gameState?.round_state?.current_range;
  if (range && (number < range.min || number > range.max)) {
    alert(`数字必须在 ${range.min} 到 ${range.max} 之间`);
    return;
  }
  
  // 发送到服务器
  await this.context.sendGameEvent('guess', { number });
  guessInput.value = '';
}
```

---

## 文档结构模板

```markdown
# {游戏名称} Visualizer 设计

## 1. 类定义

```javascript
class {GameName}Visualizer {
  constructor() {
    this.container = null;
    this.context = null;
    this.gameState = null;
    this.elements = {};
  }
}
```

## 2. 方法实现

### 2.1 initialize(container, context)
**职责**: {说明}
**实现步骤**:
1. 保存 container 和 context
2. 调用 createUI() 创建界面
3. 调用 bindEvents() 绑定事件
4. 初始化状态显示

### 2.2 cleanup()
**职责**: {说明}
**清理内容**:
- {内容1}
- {内容2}

### 2.3 onStateUpdate(isFull, state, version)
**职责**: {说明}
**更新内容**:
- {内容1}
- {内容2}

### 2.4 onGameEvent(eventType, data)
**职责**: {说明}
**事件处理表**:

| 事件类型 | 处理方法 | UI 响应 |
|----------|----------|---------|
| {event} | {handler} | {响应} |

## 3. UI 设计

### 3.1 布局结构
```
{布局图示}
```

### 3.2 组件说明

| 组件 | ID | 说明 |
|------|-----|------|
| {组件} | {id} | {说明} |

### 3.3 样式规范
- 主色调: {颜色}
- 字体大小: {大小}
- 间距: {间距}

## 4. 交互设计

### 4.1 用户操作

| 操作 | 触发方式 | 处理函数 | 发送到服务器 |
|------|----------|----------|--------------|
| {操作} | {方式} | {函数} | {事件} |

### 4.2 输入验证

| 验证项 | 验证逻辑 | 错误提示 |
|--------|----------|----------|
| {验证} | {逻辑} | {提示} |
```

---

## 参考实现

### 猜数字 Visualizer 实现

完整源码: [guess_number/files/visualizer.js](../../game-modules/guess_number/files/visualizer.js)

### 关键代码片段

**UI 创建**:
```javascript
createUI() {
  this.container.innerHTML = `
    <div class="game-container">
      <header class="game-header">
        <h1>猜数字 Pro Plus</h1>
      </header>
      <div class="players-bar" id="players-bar"></div>
      <div class="game-area" id="game-area"></div>
      <div class="input-area" id="input-area"></div>
    </div>
  `;
  // ...
}
```

**状态更新**:
```javascript
updateUI() {
  this.updatePlayers();
  this.updateGameArea();
  this.updateInputArea();
}
```

---

## 下一步

完成 Visualizer 设计后，进入 [04-implementation/README.md](../04-implementation/README.md) 查看实现指南。

---

**参考**: 
- [Visualizer 类型定义](../../npm-package/aiga/types/src/visualizer.ts)
- [猜数字 Visualizer 实现](../../game-modules/guess_number/files/visualizer.js)
