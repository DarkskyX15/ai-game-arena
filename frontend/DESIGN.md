# AI Game Arena 前端设计方案

## 项目概述

基于 Vue 3 + TypeScript 的 AI 对战平台前端，支持玩家与 AI Agent 进行游戏对战、实时观战、游戏管理等功能。

## 技术栈

- **框架**: Vue 3 (Composition API)
- **语言**: TypeScript
- **构建工具**: Vite
- **状态管理**: Pinia
- **路由**: Vue Router 4
- **UI 组件库**: Element Plus
- **HTTP 客户端**: Axios
- **WebSocket**: 原生 WebSocket API
- **代码规范**: ESLint + Prettier

## 核心功能模块

### 1. 用户认证模块

| 功能 | 描述 |
|------|------|
| 登录/注册 | JWT Token 认证，支持邮箱注册 |
| API Key 管理 | 创建、查看、删除 API Key（用于 AI Agent）|
| 用户信息 | 查看和修改个人资料 |

### 2. 游戏大厅模块

| 功能 | 描述 |
|------|------|
| 游戏列表 | 展示进行中的游戏，支持筛选和搜索 |
| 创建游戏 | 选择游戏类型、配置参数、创建房间 |
| 加入游戏 | 通过游戏 ID 加入或从列表加入 |
| 观战功能 | 以观众身份观看游戏对局 |

### 3. 游戏对战模块

| 功能 | 描述 |
|------|------|
| 游戏界面 | 根据游戏类型动态加载对应 Visualizer（JS+CSS） |
| 实时通信 | WebSocket 连接进行游戏状态同步 |
| 操作面板 | 玩家操作输入、动作提交 |
| 状态显示 | 当前回合、玩家信息、游戏状态 |

### 4. 游戏管理模块（房主）

| 功能 | 描述 |
|------|------|
| 开始游戏 | 人满后开始游戏 |
| 暂停/恢复 | 控制游戏暂停和恢复 |
| 踢出玩家 | 移除违规或断线玩家 |
| 强制结束 | 提前结束游戏 |

### 5. 管理后台模块（管理员）

| 功能 | 描述 |
|------|------|
| 用户管理 | 查看、修改角色、删除用户 |
| 游戏管理 | 查看所有游戏、强制删除 |

## 页面结构设计

```
src/
├── views/                    # 页面视图
│   ├── auth/                 # 认证相关
│   │   ├── Login.vue         # 登录页
│   │   ├── Register.vue      # 注册页
│   │   └── Profile.vue       # 个人中心
│   ├── lobby/                # 游戏大厅
│   │   ├── Lobby.vue         # 大厅首页
│   │   ├── CreateGame.vue    # 创建游戏
│   │   └── GameDetail.vue    # 游戏详情
│   ├── game/                 # 游戏对战（统一入口）
│   │   └── GameRoom.vue      # 游戏房间（核心，支持玩家和观战模式）
│   ├── admin/                # 管理后台
│   │   ├── AdminLayout.vue   # 管理布局
│   │   ├── Users.vue         # 用户管理
│   │   └── Games.vue         # 游戏管理
│   └── error/                # 错误页面
│       ├── 404.vue
│       └── 403.vue
├── components/               # 公共组件
│   ├── common/               # 通用组件
│   │   ├── Header.vue        # 顶部导航
│   │   ├── Sidebar.vue       # 侧边栏
│   │   ├── Footer.vue        # 底部
│   │   └── Loading.vue       # 加载动画
│   ├── game/                 # 游戏相关组件
│   │   ├── GameList.vue      # 游戏列表
│   │   ├── GameCard.vue      # 游戏卡片
│   │   └── PlayerList.vue    # 玩家列表（仅展示，不含操作逻辑）
│   └── visualizer/           # Visualizer 容器
│       └── VisualizerLoader.vue # Visualizer 加载器（负责动态加载、缓存管理、生命周期管理）
├── composables/              # 组合式函数
│   ├── useAuth.ts            # 认证逻辑
│   ├── useGame.ts            # 游戏逻辑
│   ├── useWebSocket.ts       # WebSocket 封装
│   └── useVisualizer.ts      # Visualizer 加载
├── stores/                   # Pinia 状态管理
│   ├── auth.ts               # 用户认证状态
│   ├── game.ts               # 游戏状态
│   ├── lobby.ts              # 大厅状态
│   └── websocket.ts          # WebSocket 状态
├── api/                      # API 接口
│   ├── client.ts             # Axios 实例
│   ├── auth.ts               # 认证 API
│   ├── games.ts              # 游戏 API
│   ├── admin.ts              # 管理 API
│   └── types.ts              # API 类型定义
├── router/                   # 路由配置
│   └── index.ts
├── utils/                    # 工具函数
│   ├── storage.ts            # 本地存储
│   ├── format.ts             # 格式化
│   └── constants.ts          # 常量
├── types/                    # TypeScript 类型
│   ├── user.ts               # 用户类型
│   ├── game.ts               # 游戏类型
│   └── websocket.ts          # WebSocket 类型
└── assets/                   # 静态资源
    ├── styles/               # 样式文件
    └── images/               # 图片资源
```

## 路由设计

| 路径 | 组件 | 权限 | 描述 |
|------|------|------|------|
| `/login` | Login.vue | 公开 | 登录 |
| `/register` | Register.vue | 公开 | 注册 |
| `/` | Lobby.vue | 公开 | 游戏大厅 |
| `/profile` | Profile.vue | 登录 | 个人中心 |
| `/game/create` | CreateGame.vue | 登录 | 创建游戏 |
| `/game/:id` | GameRoom.vue | 登录 | 游戏房间（玩家模式） |
| `/game/:id/watch` | GameRoom.vue | 登录 | 观战模式（通过 route 参数区分） |
| `/admin` | AdminLayout.vue | 管理员 | 管理后台 |
| `/admin/users` | Users.vue | 管理员 | 用户管理 |
| `/admin/games` | Games.vue | 管理员 | 游戏管理 |

**注**: 
- 观战和玩家使用同一个 `GameRoom.vue` 组件，通过 `mode` 参数区分
- 观战模式需要登录（Viewer WebSocket 连接需要 JWT 验证）

## WebSocket 消息处理

### 连接类型

1. **Player 连接**: `/ws/player/{game_id}` - 玩家参与游戏
2. **Agent 连接**: `/ws/agent/{game_id}` - AI Agent 连接
3. **Viewer 连接**: `/ws/viewer/{game_id}` - 观众观看（需要 JWT）

### 消息类型

```typescript
// 客户端发送
interface ClientMessage {
  type: 'action' | 'ping';
  data?: any;
}

// 服务器推送
interface ServerMessage {
  type: 'state_full' | 'state_delta' | 'game_event' | 'system_event' | 'error' | 'pong';
  payload?: any;
  timestamp: number;
}

// state_full 消息
interface StateFullMessage {
  type: 'state_full';
  payload: {
    state: any;
    version: number;
  };
  timestamp: number;
}

// state_delta 消息
interface StateDeltaMessage {
  type: 'state_delta';
  payload: {
    patch: any[];  // JSON Patch
    version: number;
  };
  timestamp: number;
}

// game_event 消息
interface GameEventMessage {
  type: 'game_event';
  payload: {
    event_type: string;
    data: any;
  };
  timestamp: number;
}

// system_event 消息
interface SystemEventMessage {
  type: 'system_event';
  payload: {
    event: 'authenticated' | 'player_joined' | 'player_left' | 'game_started' | 'game_ended' | 'game_paused' | 'game_resumed';
    data: any;
  };
  timestamp: number;
}
```

## Visualizer 系统详细设计

Web 端使用 **Visualizer**（JavaScript + CSS）进行游戏状态可视化，而非 Python Renderer。

### 架构概述

```
┌─────────────────────────────────────────────────────────────────┐
│                      Visualizer 系统架构                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────┐ │
│  │  Visualizer     │    │  Visualizer     │    │  GameRoom   │ │
│  │  Cache Manager  │◄──►│  Loader         │◄──►│  Component  │ │
│  │  (缓存管理)      │    │  (加载器)        │    │  (容器组件)  │ │
│  └────────┬────────┘    └────────┬────────┘    └──────┬──────┘ │
│           │                      │                    │        │
│           ▼                      ▼                    ▼        │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │              IndexedDB / LocalStorage                     │ │
│  │         (文件缓存存储 - 按 hash_name 索引)                  │ │
│  └──────────────────────────────────────────────────────────┘ │
│           ▲                      ▲                           │
│           │                      │                           │
│  ┌────────┴────────┐    ┌───────┴────────┐                  │
│  │  /imports/{type} │    │  /files/{hash} │                  │
│  │  (获取清单)       │    │  (下载文件)     │                  │
│  └─────────────────┘    └────────────────┘                  │
│           ▲                      ▲                           │
│           └──────────────────────┘                           │
│                    Backend API                               │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

### 完整加载流程

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   用户进入   │────►│  检查本地   │────►│  获取版本   │────►│  版本对比   │
│   游戏房间   │     │  缓存存在   │     │  号(imports)│     │  (version)  │
└─────────────┘     └──────┬──────┘     └─────────────┘     └──────┬──────┘
                           │                                        │
                    ┌──────▼──────┐                          ┌──────▼──────┐
                    │   缓存存在   │                          │  版本一致   │
                    │    且有效    │                          │   或无需    │
                    └──────┬──────┘                          │   更新      │
                           │                                └──────┬──────┘
                           │                                       │
                    ┌──────▼──────┐                          ┌──────▼──────┐
                    │  直接使用   │                          │  获取清单   │
                    │  本地缓存   │                          │  (imports)  │
                    └─────────────┘                          └──────┬──────┘
                                                                    │
                                                           ┌────────▼────────┐
                                                           │  下载缺失文件   │
                                                           │  (/files/{hash})│
                                                           └────────┬────────┘
                                                                    │
                                                           ┌────────▼────────┐
                                                           │  存储到缓存     │
                                                           │  (IndexedDB)    │
                                                           └────────┬────────┘
                                                                    │
                                                           ┌────────▼────────┐
                                                           │  加载并执行     │
                                                           │  Visualizer     │
                                                           └─────────────────┘
```

### 核心组件设计

#### 1. VisualizerCacheManager (缓存管理器)

```typescript
// src/utils/visualizerCache.ts

interface CachedFile {
  hashName: string;
  realName: string;
  content: string;  // 文件内容
  hash: string;     // 内容哈希
  gameType: string;
  fileType: 'visualizer_js' | 'visualizer_css' | 'visualizer_html';
  cachedAt: number;
}

interface CacheManifest {
  gameType: string;
  version: number;
  files: Array<{
    hashName: string;
    hash: string;
  }>;
  cachedAt: number;
}

class VisualizerCacheManager {
  private db: IDBDatabase | null = null;
  private readonly DB_NAME = 'AIGA_VisualizerCache';
  private readonly DB_VERSION = 1;
  private readonly STORE_FILES = 'files';
  private readonly STORE_MANIFESTS = 'manifests';

  // 初始化 IndexedDB
  async init(): Promise<void>;

  // 获取缓存的文件
  async getFile(hashName: string): Promise<CachedFile | null>;

  // 存储文件到缓存
  async storeFile(file: CachedFile): Promise<void>;

  // 获取缓存的 manifest
  async getManifest(gameType: string): Promise<CacheManifest | null>;

  // 存储 manifest
  async storeManifest(manifest: CacheManifest): Promise<void>;

  // 检查缓存是否有效（版本匹配且文件完整）
  async isCacheValid(gameType: string, serverVersion: number): Promise<boolean>;

  // 清理过期缓存
  async cleanExpiredCache(maxAge: number): Promise<void>;

  // 删除指定游戏的缓存
  async clearGameCache(gameType: string): Promise<void>;
}
```

**技术要点：**
- 使用 **IndexedDB** 存储文件内容（支持大文件，异步操作）
- 使用 **LocalStorage** 存储 manifest 元数据（快速读取）
- 按 `hash_name` 索引，避免重复下载相同内容
- 版本号机制确保缓存一致性

#### 2. VisualizerLoader (加载器)

```typescript
// src/composables/useVisualizer.ts

interface VisualizerFile {
  type: 'visualizer_js' | 'visualizer_css' | 'visualizer_html';
  hashName: string;
  realName: string;
  hash: string;
}

interface LoadVisualizerOptions {
  gameType: string;
  container: HTMLElement;
  mode: 'player' | 'viewer';
  onAction?: (action: any) => void;
  onError?: (error: Error) => void;
}

interface VisualizerInstance {
  init(container: HTMLElement, options: VisualizerOptions): void;
  updateState(state: any): void;
  handleEvent(event: any): void;
  destroy(): void;
}

export function useVisualizer() {
  const cacheManager = new VisualizerCacheManager();
  let currentVisualizer: VisualizerInstance | null = null;

  // 主加载函数
  async function loadVisualizer(options: LoadVisualizerOptions): Promise<VisualizerInstance>;

  // 检查并更新缓存
  async function checkAndUpdateCache(gameType: string): Promise<VisualizerFile[]>;

  // 下载单个文件
  async function downloadFile(hashName: string): Promise<string>;

  // 动态加载 CSS
  function loadCSS(content: string, id: string): void;

  // 动态加载并执行 JS
  function loadJS(content: string, id: string): VisualizerInstance;

  // 销毁当前 Visualizer
  function destroyVisualizer(): void;

  return {
    loadVisualizer,
    destroyVisualizer,
    checkAndUpdateCache,
  };
}
```

**加载流程详解：**

```typescript
async function loadVisualizer(options: LoadVisualizerOptions): Promise<VisualizerInstance> {
  const { gameType, container, mode, onAction } = options;

  // 1. 获取服务器版本号
  const versionRes = await fetch(`/api/v1/imports/${gameType}/version`);
  const { version: serverVersion } = await versionRes.json();

  // 2. 检查本地缓存有效性
  const isValid = await cacheManager.isCacheValid(gameType, serverVersion);

  let files: VisualizerFile[];

  if (isValid) {
    // 3a. 缓存有效，使用本地文件
    const manifest = await cacheManager.getManifest(gameType);
    files = manifest.files.map(f => ({ ...f, gameType }));
  } else {
    // 3b. 缓存无效，获取清单并下载
    const manifestRes = await fetch(`/api/v1/imports/${gameType}`);
    const manifest = await manifestRes.json();

    files = manifest.files.filter(f => 
      f.type === 'visualizer_js' || 
      f.type === 'visualizer_css' || 
      f.type === 'visualizer_html'
    );

    // 下载缺失的文件
    for (const file of files) {
      const cached = await cacheManager.getFile(file.hashName);
      if (!cached || cached.hash !== file.hash) {
        const content = await downloadFile(file.hashName);
        await cacheManager.storeFile({
          ...file,
          content,
          gameType,
          cachedAt: Date.now(),
        });
      }
    }

    // 更新 manifest
    await cacheManager.storeManifest({
      gameType,
      version: serverVersion,
      files: files.map(f => ({ hashName: f.hashName, hash: f.hash })),
      cachedAt: Date.now(),
    });
  }

  // 4. 按依赖顺序加载文件
  // 4.1 先加载 CSS
  const cssFiles = files.filter(f => f.type === 'visualizer_css');
  for (const file of cssFiles) {
    const cached = await cacheManager.getFile(file.hashName);
    loadCSS(cached!.content, file.hashName);
  }

  // 4.2 再加载 HTML（如果有）
  const htmlFiles = files.filter(f => f.type === 'visualizer_html');
  let htmlContent = '';
  if (htmlFiles.length > 0) {
    const cached = await cacheManager.getFile(htmlFiles[0].hashName);
    htmlContent = cached!.content;
    container.innerHTML = htmlContent;
  }

  // 4.3 最后加载 JS（Visualizer 实例化）
  const jsFiles = files.filter(f => f.type === 'visualizer_js');
  if (jsFiles.length === 0) {
    throw new Error('No visualizer_js file found');
  }

  const jsCached = await cacheManager.getFile(jsFiles[0].hashName);
  currentVisualizer = loadJS(jsCached!.content, jsFiles[0].hashName);

  // 5. 初始化 Visualizer
  currentVisualizer.init(container, {
    gameId: options.gameId,
    gameType,
    mode,
    onAction,
  });

  return currentVisualizer;
}
```

#### 3. VisualizerLoader.vue (容器组件)

```vue
<!-- src/components/visualizer/VisualizerLoader.vue -->
<template>
  <div ref="containerRef" class="visualizer-container" v-loading="loading">
    <div v-if="error" class="visualizer-error">
      <el-alert :title="error.message" type="error" show-icon />
      <el-button @click="retry">重试</el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch } from 'vue';
import { useVisualizer } from '@/composables/useVisualizer';

interface Props {
  gameType: string;
  gameId: string;
  mode: 'player' | 'viewer';
}

const props = defineProps<Props>();
const emit = defineEmits<{
  action: [action: any];
  error: [error: Error];
}>();

const containerRef = ref<HTMLElement>();
const loading = ref(false);
const error = ref<Error | null>(null);

const { loadVisualizer, destroyVisualizer, updateState } = useVisualizer();

// 从 WebSocket store 获取游戏状态
const gameStore = useGameStore();

onMounted(async () => {
  if (!containerRef.value) return;

  loading.value = true;
  error.value = null;

  try {
    const visualizer = await loadVisualizer({
      gameType: props.gameType,
      gameId: props.gameId,
      container: containerRef.value,
      mode: props.mode,
      onAction: (action) => emit('action', action),
      onError: (err) => {
        error.value = err;
        emit('error', err);
      },
    });

    // 监听游戏状态变化，同步到 Visualizer
    watch(() => gameStore.gameState, (newState) => {
      if (newState && visualizer) {
        visualizer.updateState(newState);
      }
    }, { immediate: true, deep: true });

  } catch (err) {
    error.value = err as Error;
    emit('error', error.value);
  } finally {
    loading.value = false;
  }
});

onUnmounted(() => {
  destroyVisualizer();
});

async function retry() {
  // 清除当前错误，重新加载
  error.value = null;
  await loadVisualizer();
}
</script>

<style scoped>
.visualizer-container {
  width: 100%;
  height: 100%;
  position: relative;
}

.visualizer-error {
  padding: 20px;
  text-align: center;
}
</style>
```

### Visualizer 接口规范

```typescript
// 全局类型定义
interface VisualizerOptions {
  gameId: string;
  gameType: string;
  mode: 'player' | 'viewer';
  onAction?: (action: any) => void;
}

interface VisualizerInstance {
  // 初始化 - 在容器元素中渲染游戏画面
  init(container: HTMLElement, options: VisualizerOptions): void;

  // 更新状态 - WebSocket 推送新状态时调用
  updateState(state: GameState): void;

  // 处理事件 - 游戏事件（如玩家加入、游戏结束）
  handleEvent(event: GameEvent): void;

  // 销毁 - 清理资源、移除事件监听
  destroy(): void;
}

// Visualizer 开发者需实现的接口
interface GameState {
  // 游戏特定状态结构
  [key: string]: any;
}

interface GameEvent {
  type: string;
  data: any;
  timestamp: number;
}

// Visualizer 示例实现（由游戏开发者提供）
class MyGameVisualizer implements VisualizerInstance {
  private container: HTMLElement | null = null;
  private options: VisualizerOptions | null = null;
  private canvas: HTMLCanvasElement | null = null;
  private ctx: CanvasRenderingContext2D | null = null;

  init(container: HTMLElement, options: VisualizerOptions): void {
    this.container = container;
    this.options = options;

    // 创建 Canvas 或 DOM 结构
    this.canvas = document.createElement('canvas');
    this.canvas.width = container.clientWidth;
    this.canvas.height = container.clientHeight;
    container.appendChild(this.canvas);

    this.ctx = this.canvas.getContext('2d');

    // 绑定玩家交互事件（仅 player 模式）
    if (options.mode === 'player' && options.onAction) {
      this.canvas.addEventListener('click', (e) => {
        const action = this.convertClickToAction(e);
        options.onAction!(action);
      });
    }

    // 初始渲染
    this.render();
  }

  updateState(state: GameState): void {
    this.currentState = state;
    this.render();
  }

  handleEvent(event: GameEvent): void {
    // 处理特殊事件（如动画效果）
    switch (event.type) {
      case 'player_joined':
        this.showNotification(`${event.data.username} 加入了游戏`);
        break;
      case 'game_over':
        this.showGameOver(event.data.winner);
        break;
    }
  }

  destroy(): void {
    // 清理资源
    if (this.canvas) {
      this.canvas.remove();
    }
    this.container = null;
    this.options = null;
  }

  private render(): void {
    // 根据 currentState 渲染画面
  }
}

// 暴露到全局，供 Loader 调用
(window as any).createVisualizer = (): VisualizerInstance => {
  return new MyGameVisualizer();
};
```

### 文件类型说明

根据 `game.json` 中的 `files.client` 定义：

| type | 说明 | 加载顺序 |
|------|------|----------|
| `renderer` | Python Renderer（用于 AI Agent 客户端）| 不加载 |
| `visualizer_css` | CSS 样式文件 | 第1（最先） |
| `visualizer_html` | HTML 模板文件 | 第2 |
| `visualizer_js` | JavaScript 可视化器代码 | 第3（最后） |

### 缓存策略

#### 缓存键设计
```
IndexedDB:
  - Store: "files"
    - Key: hash_name (如 "a1b2c3d4.js")
    - Value: { hashName, realName, content, hash, gameType, fileType, cachedAt }

  - Store: "manifests"
    - Key: game_type (如 "guess-number")
    - Value: { gameType, version, files: [{hashName, hash}], cachedAt }
```

#### 缓存更新策略
1. **版本检查优先**: 先调用 `/imports/{game_type}/version` 获取版本号
2. **增量更新**: 只下载 hash 变化的文件
3. **懒加载**: 进入游戏房间时才加载 Visualizer
4. **预加载**: 可在游戏大厅空闲时预加载常用游戏的 Visualizer

### 技术可行性分析

| 技术点 | 可行性 | 说明 |
|--------|--------|------|
| IndexedDB 存储 | ✅ 高 | 现代浏览器均支持，容量充足（通常 50MB+） |
| 动态 CSS 加载 | ✅ 高 | 使用 `<style>` 标签插入，无跨域问题 |
| 动态 JS 执行 | ✅ 高 | 使用 `new Function()` 或 `<script>` 标签 |
| 沙箱隔离 | ⚠️ 中 | 需限制 Visualizer 访问全局变量，使用 iframe 或 Shadow DOM |
| 版本一致性 | ✅ 高 | 后端提供版本号，前端比对 hash |
| 错误恢复 | ✅ 高 | 加载失败可回退到重新下载 |

### 安全考虑

1. **CSP (Content Security Policy)**: 配置允许内联样式和脚本
2. **沙箱执行**: 考虑使用 iframe + sandbox 属性隔离 Visualizer
3. **输入验证**: Visualizer 接收的状态数据需验证格式
4. **资源限制**: 限制单个 Visualizer 的内存和 CPU 使用

### 错误处理

```typescript
enum VisualizerErrorCode {
  NETWORK_ERROR = 'NETWORK_ERROR',
  CACHE_ERROR = 'CACHE_ERROR',
  LOAD_ERROR = 'LOAD_ERROR',
  INIT_ERROR = 'INIT_ERROR',
  RUNTIME_ERROR = 'RUNTIME_ERROR',
}

interface VisualizerError {
  code: VisualizerErrorCode;
  message: string;
  details?: any;
}
```

**错误处理流程：**
1. 网络错误 → 重试 3 次 → 提示用户检查网络
2. 缓存错误 → 清除缓存 → 重新下载
3. 加载错误 → 显示错误信息 → 提供重试按钮
4. 运行时错误 → 捕获并上报 → 尝试恢复或重新加载

## 状态管理设计

### Auth Store

```typescript
interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  apiKeys: APIKey[];
}
```

### Game Store

```typescript
interface GameState {
  currentGame: Game | null;
  players: Player[];
  gameState: any;
  isConnected: boolean;
  isHost: boolean;
  mode: 'player' | 'viewer' | null;  // 当前模式
}
```

### Lobby Store

```typescript
interface LobbyState {
  games: Game[];
  filters: FilterOptions;
  loading: boolean;
}
```

## API 接口封装

### 认证相关

- `POST /auth/register` - 注册
- `POST /auth/login` - 登录
- `GET /auth/me` - 获取当前用户
- `POST /auth/api-keys` - 创建 API Key
- `GET /auth/api-keys` - 列出 API Keys
- `DELETE /auth/api-keys/:id` - 删除 API Key

### 游戏相关

- `GET /games` - 列出游戏
- `POST /games` - 创建游戏
- `GET /games/:id` - 获取游戏详情
- `POST /games/:id/start` - 开始游戏
- `DELETE /games/:id` - 销毁游戏
- `POST /games/:id/system-event` - 系统事件
- `POST /games/:id/pause` - 暂停游戏（仅房主）
- `POST /games/:id/resume` - 恢复游戏（仅房主）
- `POST /games/:id/kick-player` - 踢出玩家（仅房主）
- `POST /games/:id/force-end` - 强制结束游戏（仅房主）

### 文件相关

- `GET /imports/:game_type` - 获取游戏文件清单
- `GET /imports/:game_type/version` - 获取游戏版本号（用于缓存检查）
- `GET /files/:hash_name` - 下载文件（哈希命名）

### 管理后台相关（仅管理员）

- `GET /admin/users` - 列出所有用户
- `GET /admin/users/:id` - 获取用户详情
- `PUT /admin/users/:id/role` - 修改用户角色
- `DELETE /admin/users/:id` - 删除用户
- `GET /admin/games` - 列出所有游戏（管理视图）
- `DELETE /admin/games/:id` - 强制删除游戏

### 健康检查（可选）

- `GET /health` - 健康检查
- `GET /health/ready` - 就绪检查

## UI 设计规范

### 主题色

- 主色: `#409EFF` (Element Plus 默认蓝)
- 成功: `#67C23A`
- 警告: `#E6A23C`
- 危险: `#F56C6C`
- 信息: `#909399`

### 布局

- 顶部导航固定高度: 60px
- 侧边栏宽度: 200px (可折叠)
- 内容区最小宽度: 1200px
- 响应式断点: 768px, 992px, 1200px

### 游戏房间布局

```
+--------------------------------------------------------+
|                     GameRoom.vue                       |
|  (页面容器：负责WebSocket连接、路由参数处理、布局框架)      |
+--------------------------------------------------------+
|                                                        |
|   +----------------------------------------------+    |
|   |         VisualizerLoader.vue                  |    |
|   |  (加载器：缓存管理、文件加载、错误处理)         |    |
|   |                                               |    |
|   |   +--------------------------------------+   |    |
|   |   |      game-visualizer (自定义元素)      |   |    |
|   |   |  (游戏开发者实现：画面渲染+操作面板+逻辑)  |   |    |
|   |   |                                       |   |    |
|   |   |  ┌─────────────────────────────────┐  |   |    |
|   |   |  │      游戏画面区域 (Canvas/DOM)   │  |   |    |
|   |   │  │                                 │  |   |    |
|   |   │  │      根据游戏状态渲染画面         │  |   |    |
|   |   │  │                                 │  |   |    |
|   |   │  └─────────────────────────────────┘  |   |    |
|   |   │                                       |   |    |
|   |   │  ┌─────────────────────────────────┐  |   |    |
|   |   │  │      操作面板区域                 │  |   |    |
|   |   │  │                                 │  |   |    |
|   |   │  │  - 玩家输入控件（如数字输入框）    │  |   |    |
|   |   │  │  - 操作按钮（如下棋、出牌）        │  |   |    |
|   |   │  │  - 游戏控制（如准备、开始）        │  |   |    |
|   |   │  │  - 观战模式提示（viewer模式）      │  |   |    |
|   |   │  │                                 │  |   |    |
|   |   │  └─────────────────────────────────┘  |   |    |
|   |   │                                       |   |    |
|   |   │  ┌─────────────────────────────────┐  |   |    |
|   |   │  │      玩家列表区域                 │  |   |    |
|   |   │  │                                 │  |   |    |
|   |   │  │  - 当前玩家状态                   │  |   |    |
|   |   │  │  - 其他玩家信息                   │  |   |    |
|   |   │  │  - 观战者列表                     │  |   |    |
|   |   │  │                                 │  |   |    |
|   |   │  └─────────────────────────────────┘  |   |    |
|   |   │                                       |   |    |
|   |   └───────────────────────────────────────┘   |    |
|   │                                               |    |
|   └───────────────────────────────────────────────┘    |
|                                                        |
+--------------------------------------------------------+
```

**组件职责划分**:

| 组件 | 职责 | 实现者 |
|------|------|--------|
| **GameRoom.vue** | WebSocket连接管理、状态同步、消息路由、容器布局 | 平台开发者 |
| **VisualizerLoader.vue** | Visualizer缓存管理、动态加载、错误处理、生命周期管理 | 平台开发者 |
| **game-visualizer** | 游戏画面渲染、操作面板UI、玩家交互处理、游戏逻辑展示 | 游戏开发者 |

**重要原则**:
- **所有游戏相关UI和逻辑都封装在 Visualizer 中**，包括：
  - 游戏画面渲染（棋盘、卡牌、角色等）
  - 操作面板（输入控件、按钮、游戏控制）
  - 玩家列表展示（当前玩家状态、其他玩家信息）
  - 观战模式下的提示信息
- GameRoom 只负责 WebSocket 连接和消息路由
- VisualizerLoader 只负责加载和管理 Visualizer 生命周期

### GameRoom.vue 详细设计

GameRoom.vue 的职责与 Python 客户端的 `AgentClientCore` 保持一致，作为 WebSocket 连接的管理者和消息的路由器。

#### 核心职责

```
┌─────────────────────────────────────────────────────────────────────┐
│                        GameRoom.vue                                  │
│                    (WebSocket 连接管理器)                             │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  1. WebSocket 连接生命周期管理                                         │
│     - 建立连接 (Player/Viewer 模式)                                   │
│     - 心跳维护 (ping/pong)                                           │
│     - 自动重连机制                                                    │
│     - 断开连接清理                                                    │
│                                                                      │
│  2. 游戏状态管理 (StateManager)                                       │
│     - 接收 state_full → 全量状态替换                                  │
│     - 接收 state_delta → JSON Patch 应用                              │
│     - 维护当前状态版本号                                               │
│     - 响应 validation_request                                         │
│                                                                      │
│  3. 消息路由 (Message Router)                                         │
│     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐         │
│     │  WS 消息    │────►│  消息解析    │────►│  分发处理    │         │
│     └─────────────┘     └─────────────┘     └──────┬──────┘         │
│                                                    │                 │
│                           ┌────────────────────────┼────────────────┐│
│                           ▼                        ▼                ▼│
│                    ┌─────────────┐          ┌─────────────┐   ┌────────┐
│                    │ state_full  │          │ state_delta │   │ others │
│                    │ state_delta │          │   → Store   │   │        │
│                    │  → Store    │          └──────┬──────┘   └────────┘
│                    └─────────────┘                 │                 │
│                                                    ▼                 │
│                                           ┌─────────────┐            │
│                                           │  Visualizer │◄───────────┘
│                                           │.updateState │            │
│                                           └─────────────┘            │
│                                                                      │
│  4. 事件转发 (Event Forwarding)                                       │
│     - game_event → Visualizer.handleEvent()                          │
│     - system_event → 内部处理（如 player_joined）                      │
│                                                                      │
│  5. 动作发送 (Action Sender)                                          │
│     - 接收 Visualizer 的 onAction 回调                                │
│     - 封装为 action 消息发送到服务器                                   │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

#### 消息处理流程

```typescript
// GameRoom.vue 消息处理伪代码

// WebSocket 消息处理器
async function handleWebSocketMessage(message: ServerMessage) {
  const { type, payload } = message;

  switch (type) {
    case 'state_full': {
      // 全量状态更新
      const { state, version } = payload;
      stateManager.applyFullState(state, version);
      // 同步到 Visualizer（isFull=true）
      visualizerRef.value?.updateState(true, stateManager.state, version);
      break;
    }

    case 'state_delta': {
      // 增量状态更新 (JSON Patch)
      const { patch, version } = payload;
      stateManager.applyPatch(patch, version);
      // 同步到 Visualizer（isFull=false）
      visualizerRef.value?.updateState(false, stateManager.state, version);
      break;
    }

    case 'game_event': {
      // 游戏事件转发给 Visualizer
      const { event_type, data } = payload;
      visualizerRef.value?.handleGameEvent(event_type, data);
      break;
    }

    case 'system_event': {
      // 系统事件处理
      const { event_type, data } = payload;
      handleSystemEvent(event_type, data);
      break;
    }

    case 'validation_request': {
      // 状态校验响应
      const hash = stateManager.calculateHash();
      sendValidationResponse(hash, stateManager.version);
      break;
    }

    case 'error': {
      // 错误处理
      handleError(payload);
      break;
    }
  }
}

// Visualizer 发送游戏事件
async function handleSendGameEvent(eventType: string, data: any) {
  // 发送到服务器
  websocket.send({
    type: 'game_event',
    payload: {
      event_type: eventType,
      data: data
    }
  });
}

// Visualizer 获取当前状态
function handleGetState() {
  return gameStore.gameState;
}
```

#### StateManager (Pinia Store)

```typescript
// stores/game.ts

interface GameState {
  currentGame: Game | null;
  gameState: any;           // 游戏特定状态（由 Visualizer 定义结构）
  stateVersion: number;     // 状态版本号
  isConnected: boolean;
  mode: 'player' | 'viewer' | null;
  playerId: string | null;
  gameType: string | null;
}

export const useGameStore = defineStore('game', () => {
  // State
  const gameState = ref<any>(null);
  const stateVersion = ref(0);
  
  // 应用全量状态
  function applyFullState(state: any, version: number) {
    gameState.value = state;
    stateVersion.value = version;
  }
  
  // 应用增量状态 (JSON Patch)
  function applyPatch(patch: any[], version: number) {
    // 使用 fast-json-patch 库
    applyOperation(gameState.value, patch);
    stateVersion.value = version;
  }
  
  // 计算状态哈希（用于 validation）
  function calculateHash(): string {
    return hash(gameState.value);
  }

  return {
    gameState,
    stateVersion,
    applyFullState,
    applyPatch,
    calculateHash,
  };
});
```

#### Visualizer 接口

参考 Python 客户端的 `RendererBase` 设计，Visualizer 接口定义如下：

```typescript
// types/visualizer.ts

/**
 * Visualizer 实例接口
 * 
 * 职责：
 * 1. 处理 GameRoom 转发的 game_event（handleGameEvent）
 * 2. 处理 GameRoom 推送的状态更新（updateState）
 * 3. 通过注入的 sendGameEvent 向服务器发送游戏事件
 * 4. 通过 getState 主动获取当前游戏状态
 */
interface VisualizerInstance {
  // ========== 生命周期 ==========
  
  /**
   * 初始化 Visualizer
   * @param container 容器元素
   * @param options 初始化选项（包含 getState 和 sendGameEvent）
   */
  init(container: HTMLElement, options: VisualizerOptions): void;
  
  /**
   * 销毁 Visualizer，清理资源
   */
  destroy(): void;
  
  // ========== GameRoom 调用接口（服务器总线）==========
  
  /**
   * 处理状态更新（由 GameRoom 在接收到 state_full/state_delta 后调用）
   * @param isFull 是否为全量状态更新
   * @param state 当前游戏状态
   * @param version 状态版本号
   */
  updateState(isFull: boolean, state: any, version: number): void;
  
  /**
   * 处理游戏事件（由 GameRoom 在接收到 game_event 后调用）
   * @param eventType 事件类型，如 "action_request", "game_over"
   * @param data 事件数据
   */
  handleGameEvent(eventType: string, data: any): void;
}

/**
 * Visualizer 初始化选项
 */
interface VisualizerOptions {
  // 游戏信息
  gameId: string;
  gameType: string;
  mode: 'player' | 'viewer';
  playerId: string | null;
  
  // ========== GameRoom 注入的回调函数 ==========
  
  /**
   * 获取当前游戏状态
   * Visualizer 可主动调用获取最新状态
   */
  getState: () => any;
  
  /**
   * 发送游戏事件到服务器
   * Visualizer 调用此函数发送 game_event
   */
  sendGameEvent: (eventType: string, data: any) => Promise<void>;
}

/**
 * 游戏事件
 */
interface GameEvent {
  type: string;
  data: any;
  timestamp?: number;
}
```

#### Visualizer 实现示例

```typescript
// 游戏开发者实现的 Visualizer 示例

class MyGameVisualizer implements VisualizerInstance {
  private container: HTMLElement | null = null;
  private options: VisualizerOptions | null = null;
  private currentState: any = null;
  private stateVersion: number = 0;

  init(container: HTMLElement, options: VisualizerOptions): void {
    this.container = container;
    this.options = options;
    
    // 初始化 UI
    this.renderUI();
    
    // 主动获取初始状态
    this.currentState = options.getState();
    this.render();
  }

  /**
   * GameRoom 在接收到 state_full/state_delta 后调用
   */
  updateState(isFull: boolean, state: any, version: number): void {
    this.currentState = state;
    this.stateVersion = version;
    this.render();
    
    console.log(`State updated: isFull=${isFull}, version=${version}`);
  }

  /**
   * GameRoom 在接收到 game_event 后调用
   */
  handleGameEvent(eventType: string, data: any): void {
    console.log(`Game event: ${eventType}`, data);
    
    switch (eventType) {
      case 'action_request':
        // 显示操作提示
        this.showActionPrompt(data);
        break;
      case 'game_over':
        // 显示游戏结束画面
        this.showGameOver(data);
        break;
      case 'player_joined':
        // 显示玩家加入通知
        this.showNotification(`${data.username} 加入了游戏`);
        break;
    }
  }

  /**
   * 玩家操作触发 - 调用 sendGameEvent 发送到服务器
   */
  private async onPlayerAction(actionData: any): Promise<void> {
    if (!this.options?.sendGameEvent) {
      throw new Error('sendGameEvent not injected');
    }
    
    // 发送游戏事件到服务器
    await this.options.sendGameEvent('action_submit', actionData);
  }

  /**
   * 主动获取最新状态
   */
  private refreshState(): void {
    if (this.options?.getState) {
      this.currentState = this.options.getState();
      this.render();
    }
  }

  destroy(): void {
    // 清理资源
    this.container = null;
    this.options = null;
  }

  private renderUI(): void { /* ... */ }
  private render(): void { /* ... */ }
  private showActionPrompt(data: any): void { /* ... */ }
  private showGameOver(data: any): void { /* ... */ }
  private showNotification(msg: string): void { /* ... */ }
}

// 暴露到全局
(window as any).createVisualizer = (): VisualizerInstance => {
  return new MyGameVisualizer();
};
```
```

#### 与 Python 客户端的对应关系

| Python 客户端 | Vue 前端 | 说明 |
|--------------|---------|------|
| `AgentClientCore` | `GameRoom.vue` + `useGameStore` | 核心控制器 |
| `Connection` | `useWebSocket()` composable | WebSocket 连接 |
| `StateManager` | Pinia `gameStore` | 状态管理 |
| `RendererBase` | `VisualizerInstance` 接口 | 渲染器/可视化器接口 |
| `Renderer.on_state_update(is_full, state, version)` | `visualizer.updateState(isFull, state, version)` | 状态更新回调 |
| `Renderer.on_game_event(event_type, data)` | `visualizer.handleGameEvent(eventType, data)` | 游戏事件回调 |
| `Renderer.send_game_event()` | `options.sendGameEvent()` | 发送游戏事件（注入） |
| `Renderer.core.state` | `options.getState()` | 获取当前状态（注入） |

#### GameRoom.vue 模板结构

```vue
<template>
  <div class="game-room">
    <!-- 加载状态 -->
    <div v-if="loading" class="loading">
      <el-loading-spinner />
    </div>
    
    <!-- 错误状态 -->
    <div v-else-if="error" class="error">
      <el-alert :title="error.message" type="error" />
      <el-button @click="retry">重试</el-button>
    </div>
    
    <!-- 游戏内容 -->
    <div v-else class="game-content">
      <!-- Visualizer 容器 -->
      <VisualizerLoader
        ref="visualizerLoaderRef"
        :game-type="gameType"
        :game-id="gameId"
        :mode="mode"
        :player-id="playerId"
        :get-state="getState"
        :send-game-event="sendGameEvent"
        @error="handleVisualizerError"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import { useGameStore } from '@/stores/game';
import VisualizerLoader from '@/components/visualizer/VisualizerLoader.vue';

const gameStore = useGameStore();
const visualizerLoaderRef = ref<InstanceType<typeof VisualizerLoader>>();

// 注入给 Visualizer 的方法：获取当前状态
function getState() {
  return gameStore.gameState;
}

// 注入给 Visualizer 的方法：发送游戏事件
async function sendGameEvent(eventType: string, data: any) {
  // 通过 WebSocket 发送到服务器
  websocket.send({
    type: 'game_event',
    payload: { event_type: eventType, data }
  });
}

// WebSocket 消息处理
async function handleWebSocketMessage(message: ServerMessage) {
  const { type, payload } = message;

  switch (type) {
    case 'state_full': {
      const { state, version } = payload;
      gameStore.applyFullState(state, version);
      // 调用 Visualizer 的 updateState
      visualizerLoaderRef.value?.visualizer?.updateState(true, state, version);
      break;
    }

    case 'state_delta': {
      const { patch, version } = payload;
      gameStore.applyPatch(patch, version);
      // 调用 Visualizer 的 updateState
      visualizerLoaderRef.value?.visualizer?.updateState(false, gameStore.gameState, version);
      break;
    }

    case 'game_event': {
      const { event_type, data } = payload;
      // 调用 Visualizer 的 handleGameEvent
      visualizerLoaderRef.value?.visualizer?.handleGameEvent(event_type, data);
      break;
    }
  }
}
</script>
```

## 开发计划

### 第一阶段：基础框架
1. 项目初始化 (Vite + Vue 3 + TS)
2. 配置 ESLint + Prettier
3. 集成 Element Plus
4. 配置 Vue Router 和 Pinia
5. 封装 Axios 和 WebSocket

### 第二阶段：认证模块
1. 登录/注册页面
2. JWT Token 管理
3. 路由守卫
4. 个人中心

### 第三阶段：游戏大厅
1. 游戏列表展示
2. 创建游戏表单
3. 游戏详情页
4. 加入游戏逻辑

### 第四阶段：游戏房间
1. WebSocket 连接管理
2. Visualizer 加载器（包含游戏画面+操作面板+玩家列表）
3. 游戏状态同步
4. 消息转发（将玩家操作通过 WebSocket 发送到后端）

### 第五阶段：管理后台
1. 用户管理
2. 游戏管理

### 第六阶段：优化和测试
1. 性能优化
2. 错误处理
3. 单元测试
4. E2E 测试

## 注意事项

1. **安全性**: 所有 API 请求需携带 JWT Token
2. **错误处理**: 统一的错误提示和处理机制
3. **加载状态**: 所有异步操作需有加载状态
4. **WebSocket 重连**: 实现自动重连机制
5. **Visualizer 隔离**: 不同游戏的 Visualizer 在独立的容器上下文中运行
6. **响应式设计**: 支持不同屏幕尺寸
7. **模式区分**: GameRoom 组件需要正确处理 player 和 viewer 两种模式的不同行为（通过 props 传递给 Visualizer）
8. **Visualizer 完整性**: 游戏开发者需在 Visualizer 中实现完整的游戏UI，包括画面、操作面板、玩家列表

## 附录：使用 Vue 开发 Visualizer

为了让游戏开发者也能使用 Vue 开发 Visualizer，提供以下方案：

### 方案一：Vue 自定义元素（推荐）

将 Vue 组件打包为 Web Components（自定义元素），主应用直接加载使用。

#### 游戏开发者工作流程

```
game-modules/
└── guess-number/
    ├── visualizer/           # Visualizer 源码目录
    │   ├── src/
    │   │   ├── components/   # Vue 组件
    │   │   │   ├── GameBoard.vue
    │   │   │   ├── NumberInput.vue
    │   │   │   └── HistoryList.vue
    │   │   ├── App.vue       # 主组件
    │   │   ├── main.ts       # 入口文件
    │   │   └── visualizer.ts # Visualizer 接口实现
    │   ├── package.json
    │   ├── vite.config.ts    # 打包配置
    │   └── tsconfig.json
    └── game.json
```

#### visualizer.ts 示例

```typescript
// visualizer/src/visualizer.ts
import { defineCustomElement } from 'vue';
import App from './App.vue';
import type { VisualizerInstance, VisualizerOptions } from '@aiga/types';

// 将 Vue 组件转换为自定义元素
const GameVisualizerElement = defineCustomElement(App);

// 注册自定义元素
customElements.define('game-visualizer', GameVisualizerElement);

class VueVisualizer implements VisualizerInstance {
  private container: HTMLElement | null = null;
  private element: HTMLElement | null = null;
  private options: VisualizerOptions | null = null;

  init(container: HTMLElement, options: VisualizerOptions): void {
    this.container = container;
    this.options = options;

    // 创建自定义元素
    this.element = document.createElement('game-visualizer');
    
    // 传递属性
    this.element.setAttribute('game-id', options.gameId);
    this.element.setAttribute('game-type', options.gameType);
    this.element.setAttribute('mode', options.mode);
    
    // 监听自定义事件
    this.element.addEventListener('game-action', (e: CustomEvent) => {
      if (options.onAction) {
        options.onAction(e.detail);
      }
    });

    container.appendChild(this.element);
  }

  updateState(state: any): void {
    if (this.element) {
      // 通过属性传递状态
      (this.element as any).gameState = state;
    }
  }

  handleEvent(event: any): void {
    if (this.element) {
      // 触发自定义事件
      this.element.dispatchEvent(new CustomEvent('game-event', {
        detail: event,
        bubbles: true
      }));
    }
  }

  destroy(): void {
    if (this.element) {
      this.element.remove();
    }
    this.container = null;
    this.element = null;
  }
}

// 暴露到全局
(window as any).createVisualizer = (): VisualizerInstance => {
  return new VueVisualizer();
};
```

#### App.vue 示例

```vue
<template>
  <div class="guess-number-visualizer">
    <game-board :state="gameState" @guess="handleGuess" />
    <history-list :history="gameState?.history" />
    <number-input 
      v-if="mode === 'player' && isMyTurn" 
      @submit="submitGuess" 
    />
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import GameBoard from './components/GameBoard.vue';
import NumberInput from './components/NumberInput.vue';
import HistoryList from './components/HistoryList.vue';

// 通过自定义元素属性传入
const props = defineProps<{
  gameId: string;
  gameType: string;
  mode: 'player' | 'viewer';
}>();

// 通过外部 updateState 方法更新
const gameState = ref<any>(null);

const isMyTurn = computed(() => {
  return gameState.value?.currentPlayer === props.gameId;
});

function submitGuess(number: number) {
  // 触发自定义事件，主应用监听后通过 WebSocket 发送
  const element = document.querySelector('game-visualizer');
  element?.dispatchEvent(new CustomEvent('game-action', {
    detail: { type: 'guess', number },
    bubbles: true
  }));
}
</script>
```

#### vite.config.ts 配置

```typescript
import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';

export default defineConfig({
  plugins: [vue()],
  build: {
    lib: {
      entry: './src/visualizer.ts',
      name: 'GuessNumberVisualizer',
      formats: ['iife'],
      fileName: 'visualizer'
    },
    rollupOptions: {
      external: [],
      output: {
        // 打包为单个文件
        inlineDynamicImports: true
      }
    }
  }
});
```

### 游戏开发者工具链

为简化 Visualizer 开发流程，提供统一的 CLI 工具 `@aiga/cli`。

#### @aiga/cli

AIGA CLI 工具整合了项目脚手架和类型定义，只需安装一个包即可获得完整开发支持。

**安装与使用：**

```bash
# 全局安装
npm install -g @aiga/cli

# 创建 Visualizer 项目
aiga create-visualizer

# 查看帮助
aiga --help

# 或使用 npx（无需安装）
npx @aiga/cli aiga create-visualizer
```

**CLI 命令：**

```bash
aiga create-visualizer    # 创建 Visualizer 项目
aiga --help               # 显示帮助
aiga --version            # 显示版本
```

**实现方式：**

```
packages/aiga/                  # 包名：@aiga/cli
├── bin/
│   ├── aiga.js                 # AIGA CLI 入口
│   └── create-visualizer.js    # create-visualizer 命令
├── templates/
│   └── vue-ts/                 # Vue + TypeScript 模板
│       ├── src/
│       │   ├── components/
│       │   │   └── GameBoard.vue
│       │   ├── visualizer.ts
│       │   ├── App.vue
│       │   └── main.ts
│       ├── index.html
│       ├── package.json
│       ├── tsconfig.json
│       ├── tsconfig.node.json
│       └── vite.config.ts
├── types/                      # 内嵌类型定义
│   ├── src/
│   │   ├── index.ts
│   │   └── visualizer.ts
│   ├── package.json
│   └── tsconfig.json
├── README.md
└── package.json
```

**核心功能：**

1. **CLI 交互**（使用 `prompts` 库）：
   ```javascript
   // bin/create-visualizer.js
   const prompts = require('prompts');
   
   async function init() {
     const response = await prompts([
       { type: 'text', name: 'gameType', message: 'Game type:' },
       { type: 'text', name: 'gameName', message: 'Game name:' },
       { type: 'text', name: 'projectName', message: 'Project folder:' }
     ]);
     
     // 复制模板并替换变量
     await copyTemplate('vue-ts', response.projectName);
     await replaceVariables(response);
   }
   ```

2. **模板处理**：
   - 复制 `vue-ts` 模板到目标目录
   - 复制 `types` 目录到项目中（提供类型定义）
   - 替换占位符（如 `{{gameType}}`、`{{gameName}}`）

3. **生成的项目结构：**
   ```
   guess-number-visualizer/
   ├── src/
   │   ├── components/
   │   │   └── GameBoard.vue     # 游戏面板组件
   │   ├── App.vue               # 根组件
   │   ├── main.ts               # 开发模式入口
   │   └── visualizer.ts         # Visualizer 接口实现
   ├── types/                    # 类型定义（来自 @aiga/types）
   │   ├── src/
   │   │   ├── index.ts
   │   │   └── visualizer.ts
   │   ├── package.json
   │   └── tsconfig.json
   ├── index.html                # 开发时 HTML 模板
   ├── package.json              # 已配置好依赖和脚本
   ├── vite.config.ts            # 已配置为打包库
   └── tsconfig.json
   ```

4. **关键模板文件（visualizer.ts）：**
   ```typescript
   import type { VisualizerInstance, VisualizerOptions } from '@aiga/types';
   import { createApp } from 'vue';
   import App from './App.vue';
   
   class {{GameName}}Visualizer implements VisualizerInstance {
     private app: App | null = null;
   
     init(container: HTMLElement, options: VisualizerOptions): void {
       this.app = createApp(App, { ...options });
       this.app.mount(container);
     }
   
     updateState(isFull: boolean, state: any, version: number): void {
       window.dispatchEvent(new CustomEvent('game-state-update', {
         detail: { isFull, state, version }
       }));
     }
   
     handleGameEvent(eventType: string, data: any): void {
       window.dispatchEvent(new CustomEvent('game-event', {
         detail: { eventType, data }
       }));
     }
   
     destroy(): void {
       if (this.app) {
         this.app.unmount();
         this.app = null;
       }
     }
   }
   
   (window as any).createVisualizer = (): VisualizerInstance => {
     return new {{GameName}}Visualizer();
   };
   ```

**类型定义（内嵌于 CLI）：**

CLI 工具内置 `@aiga/types` 类型定义，创建项目时自动复制到项目目录：

```typescript
// src/visualizer.ts

/**
 * Visualizer 实例接口
 * 游戏开发者需实现此接口
 */
export interface VisualizerInstance {
  /**
   * 初始化 Visualizer
   * @param container - 容器元素
   * @param options - 初始化选项
   */
  init(container: HTMLElement, options: VisualizerOptions): void;
  
  /**
   * 销毁 Visualizer，清理资源
   */
  destroy(): void;
  
  /**
   * 处理状态更新（由 GameRoom 调用）
   * @param isFull - 是否为全量状态更新
   * @param state - 当前游戏状态
   * @param version - 状态版本号
   */
  updateState(isFull: boolean, state: any, version: number): void;
  
  /**
   * 处理游戏事件（由 GameRoom 调用）
   * @param eventType - 事件类型，如 "action_request", "game_over"
   * @param data - 事件数据
   */
  handleGameEvent(eventType: string, data: any): void;
}

/**
 * Visualizer 初始化选项
 * 由 GameRoom 注入
 */
export interface VisualizerOptions {
  /** 游戏 ID */
  gameId: string;
  /** 游戏类型 */
  gameType: string;
  /** 模式：player 或 viewer */
  mode: 'player' | 'viewer';
  /** 当前玩家 ID */
  playerId: string | null;
  /** 获取当前游戏状态 */
  getState: () => any;
  /** 发送游戏事件到服务器 */
  sendGameEvent: (eventType: string, data: any) => Promise<void>;
}
```

```typescript
// src/game.ts

/**
 * 基础游戏状态接口
 * 游戏开发者可扩展此接口定义具体游戏状态
 */
export interface BaseGameState {
  /** 玩家列表 */
  players: PlayerInfo[];
  /** 游戏状态 */
  status: 'waiting' | 'playing' | 'paused' | 'ended';
  /** 当前回合数 */
  currentRound: number;
  /** 扩展字段 */
  [key: string]: any;
}

/**
 * 玩家信息
 */
export interface PlayerInfo {
  /** 玩家 ID */
  id: string;
  /** 玩家昵称 */
  nickname: string;
  /** 是否准备就绪 */
  isReady: boolean;
  /** 扩展字段 */
  [key: string]: any;
}
```

**package.json 配置：**

```json
{
  "name": "@aiga/types",
  "version": "1.0.0",
  "description": "TypeScript types for AIGA Visualizer development",
  "main": "dist/index.js",
  "types": "dist/index.d.ts",
  "files": ["dist"],
  "scripts": {
    "build": "tsc",
    "prepublishOnly": "npm run build"
  },
  "devDependencies": {
    "typescript": "^5.0.0"
  }
}
```

**使用方法：**

```bash
# 安装类型包
npm install --save-dev @aiga/types
```

```typescript
// 在 visualizer.ts 中使用
import type { VisualizerInstance, VisualizerOptions } from '@aiga/types';

class MyVisualizer implements VisualizerInstance {
  init(container: HTMLElement, options: VisualizerOptions): void {
    // 类型安全的开发体验
    console.log(options.gameType);
    options.sendGameEvent('action', { /* ... */ });
  }
  // ...
}
```

#### 3. 其他工具（简化描述）

- **开发服务器**：Vite 自带 HMR，无需额外实现
- **构建工具**：Vite 配置 `lib` 模式打包为 IIFE
- **本地预览**：手动复制构建文件到游戏模块目录进行测试
- **调试工具**：使用浏览器开发者工具
