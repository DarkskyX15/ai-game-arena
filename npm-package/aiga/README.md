# @aiga/cli

AIGA CLI 工具 - 用于创建和管理 Visualizer 项目。

## 安装（本地开发方式）

### 步骤一：进入包目录

```bash
cd frontend/packages/aiga
```

### 步骤二：安装依赖

```bash
npm install
```

### 步骤三：创建全局链接

```bash
npm link
```

这会将本地的 `@aiga/cli` 包链接到全局，使 `aiga` 命令可用。

### 验证安装

```bash
aiga --help
```

如果显示帮助信息，说明安装成功。

## 卸载

### 步骤一：取消全局链接

```bash
npm unlink -g @aiga/cli
```

或简写为：

```bash
npm unlink
```

### 步骤二：验证卸载

```bash
aiga --help
```

如果显示 "command not found" 或类似信息，说明卸载成功。

## 使用

### CLI 命令

```bash
# 创建 Visualizer 项目
aiga create-visualizer

# 查看帮助
aiga --help

# 查看版本
aiga --version
```

### 创建新项目

运行 `aiga create-visualizer` 后按提示输入：

- **Game type**: 游戏类型标识（如 `guess-number`）
- **Game name**: 游戏名称（如 `GuessNumber`）
- **Project folder**: 项目文件夹名（默认 `{game-type}-visualizer`）

### 生成的项目结构

```
my-game-visualizer/
├── src/
│   ├── components/
│   │   └── GameBoard.vue       # 游戏面板组件
│   ├── App.vue                 # 根组件
│   ├── main.ts                 # 开发模式入口
│   └── visualizer.ts           # Visualizer 实现（构建入口）
├── types/                      # 类型定义（来自 @aiga/types）
│   ├── src/
│   │   ├── index.ts
│   │   └── visualizer.ts
│   ├── package.json
│   └── tsconfig.json
├── index.html                  # HTML 模板
├── package.json                # 依赖配置
├── tsconfig.json               # TypeScript 配置
├── tsconfig.node.json          # Node 配置
└── vite.config.ts              # Vite 构建配置
```

### 开发流程

```bash
# 进入项目目录
cd my-game-visualizer

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

开发服务器启动后，访问 `http://localhost:5173` 预览 Visualizer。

### 关键文件说明

#### visualizer.ts

Visualizer 的核心实现，必须实现 `VisualizerInstance` 接口：

```typescript
import type { VisualizerInstance, VisualizerContext } from '@aiga/types';

class MyGameVisualizer implements VisualizerInstance {
  initialize(container, context) { /* 初始化 */ }
  onStateUpdate(isFull, state, version) { /* 状态更新 */ }
  onGameEvent(eventType, data) { /* 事件处理 */ }
  cleanup() { /* 清理资源 */ }
}

(window as any).createVisualizer = () => new MyGameVisualizer();
```

#### App.vue

Vue 根组件，接收从 `visualizer.ts` 传入的 props：

```typescript
const props = defineProps<{
  gameType: string;
  mode: 'player' | 'viewer';
  playerId: string | null;
  getState: () => any;
  sendGameEvent: (eventType: string, data: any) => Promise<void>;
}>();
```

### 状态同步

GameRoom 调用 `updateState` 时，visualizer.ts 通过自定义事件将状态传递给 Vue 组件：

```typescript
// visualizer.ts
window.dispatchEvent(new CustomEvent('game-state-update', {
  detail: { isFull, state, version }
}));

// App.vue
window.addEventListener('game-state-update', (e) => {
  gameState.value = e.detail.state;
});
```

### 发送游戏事件

在组件中调用 `sendGameEvent` 向服务器发送事件：

```typescript
await props.sendGameEvent('game_action', {
  action: 'make_guess',
  value: 42
});
```

### 构建

```bash
npm run build
```

构建输出到 `dist/` 目录：
- `visualizer.js` - 主文件（IIFE 格式）
- `visualizer.css` - 样式文件

### 集成到游戏模块

将构建产物复制到游戏模块目录：

```bash
cp dist/visualizer.js ../backend/games/my-game/visualizer/
cp dist/visualizer.css ../backend/games/my-game/visualizer/
```

然后在 `game.json` 中注册：

```json
{
  "files": {
    "client": [
      { "src": "visualizer/visualizer.js", "type": "script" },
      { "src": "visualizer/visualizer.css", "type": "style" }
    ]
  }
}
```

## 类型定义

本 CLI 工具内置了 `@aiga/types` 类型定义，创建项目时会自动复制到项目中。

### VisualizerInstance 接口

```typescript
interface VisualizerInstance {
  initialize(container: HTMLElement, context: VisualizerContext): void;
  onStateUpdate(isFull: boolean, state: any, version: number): void;
  onGameEvent(eventType: string, data: any): void;
  cleanup(): void;
}
```

### VisualizerContext 接口

```typescript
interface VisualizerContext {
  gameId: string;
  gameType: string;
  mode: 'player' | 'viewer';
  playerId: string | null;
  getState: () => { state: any; version: number };
  sendGameEvent: (eventType: string, data: any) => Promise<void>;
}
```

## 自定义游戏状态类型

在 `visualizer.ts` 中定义游戏特定的状态类型：

```typescript
interface GameState {
  players: PlayerInfo[];
  status: 'waiting' | 'playing' | 'ended';
  currentRound: number;
  // 游戏特定字段
  targetNumber?: number;
  currentPlayer?: string;
}
```

## 技术栈

- Vue 3 + TypeScript
- Vite（构建工具）
- @aiga/types（类型定义，内置于 CLI）
