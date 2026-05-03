# Visualizer

> 前端游戏可视化组件——为人类玩家提供图形化游戏界面。

---

## 加载契约：`window.createVisualizer`

Vue 3 前端通过动态 `<script>` 标签加载 Visualizer 的 IIFE 构建产物。加载完成后，**前端调用 `window.createVisualizer()` 工厂函数** 获取 `VisualizerInstance` 实例。因此，Visualizer 模块必须在全局 `window` 对象上暴露此函数：

```typescript
// 必须向 window 添加 createVisualizer 工厂函数
function createVisualizer(): VisualizerInstance {
  return new MyGameVisualizer();
}
(window as any).createVisualizer = createVisualizer;
```

> 如果使用 `aiga create-vue` 创建的 Vue 项目，`src/visualizer.ts` 已自动包含这段代码，**无需手动添加**。

---

## VisualizerInstance 接口

```typescript
interface VisualizerInstance {
  /** 初始化 Visualizer，挂载到指定 DOM 容器 */
  initialize(container: HTMLElement, context: VisualizerContext): void

  /** 清理资源，移除所有 DOM 元素和事件监听 */
  cleanup(): void

  /** 状态更新回调（对应 Python: on_state_update） */
  onStateUpdate(isFull: boolean, state: any, version: number): void

  /** 游戏事件回调（对应 Python: on_game_event） */
  onGameEvent(eventType: string, data: any): void
}
```

### 生命周期

```
1. 前端加载 visualizer.iife.js
2. 前端调用 window.createVisualizer() → 获取实例
3. 调用 instance.initialize(container, context)   ← 挂载 UI
4. 运行时反复调用 onStateUpdate() / onGameEvent() ← 数据更新
5. 调用 instance.cleanup()                        ← 卸载 UI、释放资源
```

---

## VisualizerContext 上下文

前端在初始化 Visualizer 时传入上下文对象，提供游戏状态读取和事件发送能力：

```typescript
interface VisualizerContext {
  gameId: string
  gameType: string
  playerId: string | null
  mode: 'player' | 'viewer'
  getState: () => { state: any; version: number }
  sendGameEvent: (eventType: string, data: any) => Promise<void>
  getBlob: (filename: string) => Promise<string | null>
}
```

---

## 使用 `aiga create-vue` 脚手架

```bash
aiga create-vue my-game-visualizer
```

脚手架生成的目录结构：

```
my-game-visualizer/
├── package.json
├── vite.config.ts            # IIFE 构建，Vue 外部化
├── tsconfig.json
├── index.html                # HMR 开发模式入口
├── src/
│   ├── visualizer.ts         # ★ 生产入口：实现 VisualizerInstance + createVisualizer
│   ├── main.ts               # HMR 开发模式入口
│   ├── App.vue               # 根组件
│   ├── types/index.ts        # VisualizerInstance / VisualizerContext 类型定义
│   └── components/
│       └── GameBoard.vue     # 游戏面板组件
└── public/
```

### `src/visualizer.ts`（生产入口，脚手架已生成）

该文件是构建入口（`vite.config.ts` → `build.lib.entry`），包含完整的 VisualizerInstance 实现模板和 `window.createVisualizer` 注册：

```typescript
// src/visualizer.ts（脚手架自动生成，已包含 createVisualizer）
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

// ★ 关键：向 window 暴露工厂函数
function createVisualizer(): VisualizerInstance {
  return new MyGameVisualizer();
}
(window as any).createVisualizer = createVisualizer;
```

### 双入口说明

| 文件 | 用途 | 加载方式 |
|------|------|---------|
| `src/visualizer.ts` | **生产入口** — 构建为 IIFE，被 AIGA 前端动态加载 | `<script>` 标签加载 `visualizer.iife.js` |
| `src/main.ts` | **HMR 开发入口** — 配合 `aiga run --no-js` 使用 | DevServer 通过 `/assets/index.js` 模块加载 |

生产环境下，前端只加载 `visualizer.iife.js`，调用 `window.createVisualizer()` 获取实例。

---

## 构建配置（脚手架已生成）

```typescript
// vite.config.ts
export default defineConfig({
  build: {
    lib: {
      entry: 'src/visualizer.ts',       // 入口
      name: 'MyGameVisualizer',
      fileName: 'visualizer',
      formats: ['iife']                 // 关键：浏览器可直接执行
    },
    rollupOptions: {
      external: ['vue'],                // Vue 外部化（前端提供全局 Vue）
      output: { globals: { vue: 'Vue' } }
    }
  }
});
```

**关键点**：
- `formats: ['iife']` — 输出为自执行函数，加载后立即向 `window` 注册
- `external: ['vue']` — Vue 不打包进产物，AIGA 前端已挂载全局 `Vue` 对象
- `entry: 'src/visualizer.ts'` — 指向包含 `window.createVisualizer` 的文件

---

## 构建输出

构建产物放在 `dist/` 目录，在 `game.json` 中配置：

```json
{
  "files": {
    "client": [
      { "path": "my-game-visualizer/dist/visualizer.iife.js",
        "prefix": "my-game-visualizer/dist/",
        "type": "visualizer_index" },
      { "path": "my-game-visualizer/dist/style.css",
        "prefix": "my-game-visualizer/dist/",
        "type": "visualizer_style" }
    ]
  }
}
```

`type` 必须以 `"visualizer"` 开头，前端加载器据此筛选需要下载的文件。

---

## getBlob 资源加载

Visualizer 可通过 `context.getBlob(filename)` 加载图片、字体等资源文件：

```typescript
// 在 Visualizer 组件中
const logoUrl = await context.getBlob('assets/logo.png')
```

使用 `real_path`（即 `path` 移除 `prefix` 后的文件名）访问资源。例如：

```json
{ "path": "visualizer/dist/assets/logo.png",
  "prefix": "visualizer/dist/",
  "type": "visualizer_asset" }
```

访问方式：`context.getBlob('assets/logo.png')`
