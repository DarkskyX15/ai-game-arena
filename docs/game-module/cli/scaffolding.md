# 脚手架

> `aiga create-module` / `aiga create-vue` — 快速生成游戏模块和 Visualizer 项目模板。

---

## 创建游戏模块

### 命令格式

```bash
aiga create-module <module_name> [target_dir] [--author AUTHOR]
```

| 参数 | 说明 | 必需 |
|------|------|------|
| `module_name` | 游戏模块名称（小写字母 + 连字符） | 是 |
| `target_dir` | 输出目录（位置参数） | 否，默认当前目录 |
| `--author` | 作者名称 | 否 |

### 示例

```bash
# 在当前目录创建
aiga create-module tic-tac-toe

# 指定输出目录
aiga create-module gomoku ../game-modules/

# 指定作者
aiga create-module my-game . --author "YourName"
```

### 生成的目录结构

```
tic-tac-toe/
├── __init__.py              # 模块入口 + game_factory 导出
├── .gitignore
├── game.json                # 游戏配置模板
├── server.py                # GameInterface 骨架实现
├── renderer/                # Renderer Python 包
│   ├── __init__.py
│   └── renderer.py          # RendererBase 骨架实现
└── visualizer/              # 纯 JS Visualizer
    └── visualizer.js        # VisualizerInstance 骨架 + window.createVisualizer
```

### 各模板文件详解

**`__init__.py`** — 模块入口，导出 `game_factory`：

```python
from .server import TicTacToeGame

# AIGA 后端通过此工厂函数创建游戏实例
game_factory = TicTacToeGame
```

> `game_factory` 可以是类本身（`__init__` 接受 `game_id` 参数），也可以是一个函数。后端在加载模块后调用 `game_factory(game_id)` 创建游戏实例。

**`server.py`** — GameInterface 骨架：

```python
from aiga_bricks import GameInterface

class TicTacToeGame(GameInterface):
    def setup(self, config):
        """设置游戏配置，返回 None 表示成功"""
        return None

    def get_state(self):
        """返回当前游戏状态"""
        return {}

    async def on_game_event(self, player_id, event_type, data):
        """处理游戏事件"""
        pass

    async def on_system_event(self, event_type, data):
        """处理系统事件"""
        return {"success": True, "message": "OK"}

    async def initialize(self):
        """初始化游戏"""
        return True

    def is_game_over(self):
        return False

    def is_full(self):
        return False
```

**`game.json`** — 配置模板：

```json
{
  "type": "tic-tac-toe",
  "name": "Tic-tac-toe",
  "description": "AIGA game module created by YourName",
  "module": "tic_tac_toe",
  "version": "1.0.0",
  "config": {},
  "files": {
    "backend": ["__init__.py", "server.py"],
    "client": [
      {"path": "renderer/renderer.py", "prefix": "renderer/", "type": "renderer"},
      {"path": "renderer/__init__.py", "prefix": "renderer/", "type": "renderer"},
      {"path": "visualizer/visualizer.js", "prefix": "visualizer/", "type": "visualizer_index"}
    ]
  }
}
```

> `{{game_type}}`、`{{module_name}}` 等占位符在生成时自动替换。

**`renderer/renderer.py`** — RendererBase 骨架：

```python
from aiga_bricks import RendererBase

class TicTacToeRenderer(RendererBase):
    async def on_game_event(self, event_type, data):
        """处理服务器游戏事件"""
        pass

    async def on_state_update(self, is_full, state, version):
        """处理状态更新"""
        pass

    async def handle_client_event(self, event_type, data):
        """预处理客户端事件，验证后转发到服务器"""
        pass

    def get_filtered_state(self):
        """返回当前玩家的过滤状态"""
        return self.state
```

---

## 创建 Visualizer 项目

### 命令格式

```bash
aiga create-vue <project_name> [target_dir] [--author AUTHOR]
```

| 参数 | 说明 | 必需 |
|------|------|------|
| `project_name` | 项目名称 | 是 |
| `target_dir` | 输出目录（位置参数） | 否 |
| `--author` | 作者名称 | 否 |

### 示例

```bash
aiga create-vue tic-tac-toe-visualizer
```

### 生成的项目结构

```
tic-tac-toe-visualizer/
├── package.json
├── vite.config.ts             # IIFE 构建配置（Vue 外部化）
├── tsconfig.json
├── tsconfig.node.json
├── index.html                 # HMR 开发模式入口
├── .gitignore
├── public/
│   └── favicon.png
└── src/
    ├── visualizer.ts          # ★ 生产入口：实现 VisualizerInstance + window.createVisualizer
    ├── main.ts                # HMR 开发模式入口
    ├── App.vue                # 根组件
    ├── types/
    │   └── index.ts           # VisualizerInstance / VisualizerContext 类型定义
    └── components/
        └── GameBoard.vue      # 游戏面板组件（示例）
```

### 关键模板文件

**`src/visualizer.ts`** — 生产入口，**已自动包含 `window.createVisualizer`**：

```typescript
import type { VisualizerInstance, VisualizerContext } from './types';
import { createApp, App } from 'vue';
import AppComponent from './App.vue';

class MyGameVisualizer implements VisualizerInstance {
  private app: App | null = null;

  initialize(container: HTMLElement, context: VisualizerContext): void {
    this.app = createApp(AppComponent, {
      gameType: context.gameType,
      mode: context.mode,
      playerId: context.playerId,
      getState: context.getState,
      sendGameEvent: context.sendGameEvent,
      getBlob: context.getBlob,
    });
    this.app.mount(container);
  }

  cleanup(): void {
    if (this.app) { this.app.unmount(); this.app = null; }
  }

  onStateUpdate(isFull: boolean, state: any, version: number): void {
    window.dispatchEvent(new CustomEvent('game-state-update', {
      detail: { state, version, isFull }
    }));
  }

  onGameEvent(eventType: string, data: any): void {
    window.dispatchEvent(new CustomEvent('game-event', {
      detail: { eventType, data }
    }));
  }
}

function createVisualizer(): VisualizerInstance {
  return new MyGameVisualizer();
}
(window as any).createVisualizer = createVisualizer;
```

**`src/types/index.ts`** — 完整的 TypeScript 类型定义，包含 `VisualizerInstance`、`VisualizerContext` 接口及 JSDoc 注释。

**`vite.config.ts`** — 构建配置：

```typescript
export default defineConfig({
  plugins: [vue()],
  build: {
    lib: {
      entry: 'src/visualizer.ts',
      name: 'MyGameVisualizer',
      fileName: 'visualizer',
      formats: ['iife']
    },
    rollupOptions: {
      external: ['vue'],
      output: { globals: { vue: 'Vue' } }
    }
  }
});
```

### 双入口说明

| 文件 | 用途 | 使用场景 |
|------|------|---------|
| `src/visualizer.ts` | 生产入口 — IIFE 构建 | `npm run build` → 前端动态加载 |
| `src/main.ts` | HMR 开发入口 | `aiga run --no-js` + `npm run dev` |

**开发流程：**

```bash
# 1. 在游戏模块目录启动 DevServer（HMR 模式）
cd tic-tac-toe
aiga run . --no-js

# 2. 在 Visualizer 项目目录启动 Vite 开发服务器
cd tic-tac-toe-visualizer
npm install
npm run dev

# 3. 浏览器打开 Vite 地址（默认 http://localhost:5173）
#    前端自动连接 DevServer，修改代码实时热更新
```

**构建流程：**

```bash
cd tic-tac-toe-visualizer
npm run build
# 输出: dist/visualizer.iife.js  → 在 game.json 中配置为 visualizer_index
```

---

## 命名规范

| 项目 | 规范 | 示例 |
|------|------|------|
| 模块名（命令行参数） | 小写字母 + 连字符 | `guess-number`, `tic-tac-toe` |
| 游戏类型 (`game.json type`) | 小写字母 + 连字符 | `guess-number` |
| Python 模块名 (`game.json module`) | 小写字母 + 下划线 | `guess_number` |
| Python 类名 | PascalCase + `Game`/`Renderer` | `GuessNumberGame`, `GuessNumberRenderer` |
| Visualizer 项目名 | 小写字母 + 连字符 + `-visualizer` | `guess-number-visualizer` |
