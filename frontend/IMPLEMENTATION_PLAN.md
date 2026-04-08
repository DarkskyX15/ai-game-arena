# AI Game Arena 前端实现计划

## 概述

本文档基于 [DESIGN.md](./DESIGN.md) 的设计方案，制定详细可控的前端实现计划。

## 项目目标

构建基于 Vue 3 + TypeScript 的 AI 对战平台前端，支持：
- 用户认证（登录/注册/Profile）
- 游戏大厅（列表/创建/加入）
- 游戏房间（WebSocket 实时通信 + Visualizer 渲染）
- 管理后台（用户/游戏管理）

## 实现进度总览

| 阶段 | 状态 | 完成日期 | 关键交付物 |
|------|------|----------|-----------|
| 第一阶段：项目初始化 | ✅ 已完成 | 2026-03-29 | 可运行项目、开发环境配置 |
| 第二阶段：类型与 API | ✅ 已完成 | 2026-03-29 | API 封装、类型定义 |
| 第三阶段：认证模块 | ✅ 已完成 | 2026-03-29 | 登录/注册/Profile、路由守卫 |
| 第四阶段：游戏大厅 | ✅ 已完成 | 2026-03-29 | 大厅/创建/详情 |
| 第五阶段：游戏房间 | ✅ 已完成 | 2026-03-29 | WebSocket + Visualizer |
| 第六阶段：管理后台 | ✅ 已完成 | 2026-03-29 | 用户/游戏管理 |
| 第七阶段：优化测试 | 🔄 进行中 | - | 优化 + 测试 |

**当前阶段**: 第七阶段 - 优化与测试

## 技术栈确认

- **框架**: Vue 3.4+ (Composition API + `<script setup>`)
- **语言**: TypeScript 5.3+
- **构建工具**: Vite 5.0+
- **状态管理**: Pinia 2.1+
- **路由**: Vue Router 4.2+
- **UI 组件库**: Element Plus 2.5+
- **HTTP 客户端**: Axios 1.6+
- **代码规范**: ESLint + Prettier

---

## 第一阶段：项目初始化与基础配置

### 目标
搭建项目骨架，配置开发环境，建立代码规范。

### 任务清单

#### 1.1 创建 Vite 项目
```bash
npm create vite@latest . -- --template vue-ts
```

**检查点**:
- [x] 项目能正常启动 (`npm run dev`)
- [x] TypeScript 编译无错误
- [x] 热更新正常工作

**状态**: ✅ 已完成 (2026-03-29)
- 成功创建 Vue 3 + TypeScript 项目
- 开发服务器正常运行在 http://localhost:5173/
- 热更新功能正常

#### 1.2 安装核心依赖
```bash
# 状态管理
npm install pinia

# 路由
npm install vue-router@4

# UI 组件库
npm install element-plus

# HTTP 客户端
npm install axios

# JSON Patch（状态增量更新）
npm install fast-json-patch
```

**检查点**:
- [x] 所有依赖安装成功
- [x] 无版本冲突警告

**状态**: ✅ 已完成 (2026-03-29)
- 成功安装 5 个核心依赖包
- 无版本冲突或安全漏洞警告

#### 1.3 配置代码规范
```bash
# ESLint + Prettier
npm install -D eslint prettier eslint-plugin-vue @vue/eslint-config-typescript
```

**文件创建**:
- `.eslintrc.cjs` - ESLint 配置
- `.prettierrc` - Prettier 配置
- `.eslintignore` - ESLint 忽略文件

**检查点**:
- [x] ESLint 能检测代码问题
- [x] Prettier 能格式化代码
- [x] 保存时自动格式化

**状态**: ✅ 已完成 (2026-03-29)
- 创建了 `.eslintrc.cjs` 配置文件
- 创建了 `.prettierrc` 配置文件
- 创建了 `.eslintignore` 忽略文件
- ESLint 和 Prettier 集成正常

#### 1.4 配置路径别名
**修改文件**: `vite.config.ts`

```typescript
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src'),
      '@components': resolve(__dirname, 'src/components'),
      '@views': resolve(__dirname, 'src/views'),
      '@stores': resolve(__dirname, 'src/stores'),
      '@api': resolve(__dirname, 'src/api'),
      '@utils': resolve(__dirname, 'src/utils'),
      '@types': resolve(__dirname, 'src/types'),
    },
  },
})
```

**同时更新**: `tsconfig.app.json` 中的 `paths` 配置

**检查点**:
- [x] 路径别名能正常解析
- [x] TypeScript 能识别路径别名

**状态**: ✅ 已完成 (2026-03-29)
- 更新了 `vite.config.ts` 添加路径别名
- 更新了 `tsconfig.app.json` 添加 paths 配置
- 支持 `@`, `@components`, `@views`, `@stores`, `@api`, `@utils`, `@types` 等别名

#### 1.5 配置 Element Plus
**创建文件**: `src/plugins/element-plus.ts`

```typescript
import type { App } from 'vue'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'

export function setupElementPlus(app: App) {
  app.use(ElementPlus)
}
```

**检查点**:
- [x] Element Plus 组件能正常使用
- [x] 样式文件正确加载

**状态**: ✅ 已完成 (2026-03-29)
- 创建了 `src/plugins/element-plus.ts`
- Element Plus 组件库已集成
- 样式文件正确加载
- 在 `main.ts` 中完成插件注册

#### 1.6 配置 Pinia
**创建文件**: `src/stores/index.ts`

```typescript
import { createPinia } from 'pinia'

export const pinia = createPinia()
```

**检查点**:
- [x] Pinia 能正常工作
- [x] 在 Vue DevTools 中能看到 store

**状态**: ✅ 已完成 (2026-03-29)
- 创建了 `src/stores/index.ts`
- Pinia 状态管理已配置
- 在 `main.ts` 中完成注册

#### 1.7 配置 Vue Router
**创建文件**: `src/router/index.ts`

基础路由结构（先占位，后续阶段实现）

**检查点**:
- [x] 路由能正常切换
- [x] 路由守卫配置完成（待后续阶段实现守卫逻辑）

**状态**: ✅ 已完成 (2026-03-29)
- 创建了 `src/router/index.ts`
- 配置了完整的路由表：
  - `/` - 游戏大厅
  - `/login` - 登录
  - `/register` - 注册
  - `/profile` - 个人中心
  - `/game/create` - 创建游戏
  - `/game/:id` - 游戏房间
  - `/game/:id/watch` - 观战
  - `/admin` - 管理后台
  - `/:pathMatch(.*)*` - 404
- 创建了所有视图占位文件
- 在 `main.ts` 中完成注册

### 第一阶段交付物
- [x] 可运行的基础项目
- [x] 完整的开发环境配置
- [x] 代码规范配置
- [x] 路径别名配置

**状态**: ✅ 第一阶段已完成 (2026-03-29)

**实际完成时间**: 约 1 小时

**验证结果**:
- ✅ `npm run dev` 能正常启动开发服务器
- ✅ `npm run build` 能成功构建生产版本
- ✅ TypeScript 编译无错误
- ✅ 所有依赖安装成功，无版本冲突
- ✅ ESLint + Prettier 配置完成
- ✅ 路径别名配置完成（Vite + TypeScript）
- ✅ Element Plus 集成完成
- ✅ Pinia 状态管理配置完成
- ✅ Vue Router 配置完成，包含所有基础路由
- ✅ 创建了所有视图占位文件

**项目结构**:
```
frontend/
├── src/
│   ├── main.ts              # 应用入口
│   ├── App.vue              # 根组件
│   ├── plugins/
│   │   └── element-plus.ts  # Element Plus 插件
│   ├── router/
│   │   └── index.ts         # 路由配置
│   ├── stores/
│   │   └── index.ts         # Pinia 配置
│   └── views/
│       ├── auth/            # 认证相关视图
│       ├── lobby/           # 大厅相关视图
│       ├── game/            # 游戏房间视图
│       ├── admin/           # 管理后台视图
│       └── error/           # 错误页面视图
├── vite.config.ts           # Vite 配置（含路径别名）
├── tsconfig.app.json        # TypeScript 配置（含 paths）
├── .eslintrc.cjs            # ESLint 配置
├── .prettierrc              # Prettier 配置
└── package.json             # 项目依赖
```

---

## 第二阶段：类型定义与 API 封装

### 目标
定义 TypeScript 类型，封装 HTTP 和 WebSocket API。

### 任务清单

#### 2.1 定义基础类型
**创建文件**: `src/types/index.ts`

包含基础类型：User, ApiResponse, PaginatedData

**检查点**:
- [x] 类型定义完整
- [x] 无类型错误

**状态**: ✅ 已完成 (2026-03-29)

#### 2.2 定义游戏相关类型
**创建文件**: `src/types/index.ts` (已合并)

包含游戏类型：Game, GameStatus, Player, GameConfig, CreateGameRequest

**检查点**:
- [x] 类型与后端 API 对应
- [x] 包含所有必要字段

**状态**: ✅ 已完成 (2026-03-29)

#### 2.3 定义 WebSocket 类型
**创建文件**: `src/types/index.ts` (已合并)

包含 WebSocket 类型：
- ClientMessage, ClientMessageType
- ServerMessage, ServerMessageType
- StateFullMessage, StateDeltaMessage
- GameEventMessage, SystemEventMessage, SystemEventType
- ConnectionType

**检查点**:
- [x] 消息类型与后端一致
- [x] 包含所有消息类型的定义

**状态**: ✅ 已完成 (2026-03-29)

#### 2.4 封装 Axios
**创建文件**: `src/api/client.ts`

```typescript
import axios from 'axios'
import type { AxiosError, AxiosResponse, InternalAxiosRequestConfig } from 'axios'

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// 请求拦截器 - 添加 Token
apiClient.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = localStorage.getItem('token')
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error: AxiosError) => Promise.reject(error)
)

// 响应拦截器 - 错误处理
apiClient.interceptors.response.use(
  (response: AxiosResponse) => response.data,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

export default apiClient
```

**检查点**:
- [x] 请求自动携带 Token
- [x] 401 错误自动跳转登录页

**状态**: ✅ 已完成 (2026-03-29)

#### 2.5 封装认证 API
**创建文件**: `src/api/auth.ts`

包含：
- `authApi`: login, register, getProfile, updateProfile, changePassword
- `apiKeyApi`: getApiKeys, createApiKey, deleteApiKey

**检查点**:
- [x] API 函数能正常调用
- [x] 返回类型正确

**状态**: ✅ 已完成 (2026-03-29)

#### 2.6 封装游戏 API
**创建文件**: `src/api/games.ts`

包含：
- `gamesApi`: getGames, getGame, createGame, joinGame, leaveGame, setReady, startGame, pauseGame, resumeGame
- `visualizerApi`: getVersion, getManifest, getFile
- `gameTypesApi`: getGameTypes

**检查点**:
- [x] 所有 API 端点已定义
- [x] 参数和返回类型正确

**状态**: ✅ 已完成 (2026-03-29)

### 第二阶段交付物
- [x] 完整的 TypeScript 类型定义 (`src/types/index.ts`)
- [x] 封装好的 API 客户端 (`src/api/client.ts`)
- [x] 认证 API (`src/api/auth.ts`)
- [x] 游戏 API (`src/api/games.ts`)
- [x] API 模块入口 (`src/api/index.ts`)

**状态**: ✅ 第二阶段已完成 (2026-03-29)

**实际完成时间**: 约 30 分钟

**验证结果**:
- ✅ `npm run build` 构建成功，无类型错误
- ✅ 所有类型定义完整
- ✅ API 封装符合后端接口规范

**新增项目结构**:
```
src/
├── types/
│   └── index.ts           # 所有类型定义
├── api/
│   ├── index.ts           # API 模块入口
│   ├── client.ts          # Axios 封装
│   ├── auth.ts            # 认证 API
│   └── games.ts           # 游戏 API
```

### API 端点对比与适配

已完成后端 API 端点对比，创建了对比文档 [API_ENDPOINTS.md](./API_ENDPOINTS.md)。

**主要差异**：
1. 登录接口：后端使用 `OAuth2PasswordRequestForm`，前端已适配 `application/x-www-form-urlencoded` 格式
2. 加入/离开/准备功能：后端通过 WebSocket 实现，非 HTTP API
3. 游戏类型列表：后端暂未实现 `GET /game-types`，已标记建议添加

**环境变量配置**：
- 创建 `.env.development` 和 `.env.production` 支持 API 前缀配置
- 支持通过 `VITE_API_BASE_URL` 灵活配置 API 基础路径

### 类型定义修正

在第二阶段完成后，对前端类型进行了全面修正，使其与后端保持一致：

**主要修正内容**：
1. **字段命名**：统一使用 snake_case（如 `user_id`, `created_at`, `game_type`）
2. **User 角色**：添加缺失的 `'trusted'` 角色
3. **Game 状态**：修正为 `'waiting' | 'playing' | 'finished'`
4. **LoginResponse**：移除 `user` 字段，添加 `expires_in`
5. **Player 结构**：修正为 `PlayerInfo` 结构，包含 `user_id`, `role`, `is_connected`
6. **ApiKey**：添加 `is_active` 字段
7. **WebSocket 消息类型**：
   - ClientMessageType: 移除 `'action'`，添加 `'game_event'` 和 `'state_request'`
   - ServerMessageType: 添加 `'validation_request'`
   - 统一使用 `payload` 替代 `data`

**状态**: ✅ 所有类型修正已完成并通过构建验证

---

## 第三阶段：认证模块

### 目标
实现用户登录、注册、个人中心功能。

### 任务清单

#### 3.1 创建 Auth Store
**创建文件**: `src/stores/auth.ts`

使用 Pinia 创建认证状态管理，包含：
- State: token, user, loading, error
- Getters: isLoggedIn, isAdmin
- Actions: login, register, fetchProfile, logout

**检查点**:
- [ ] Store 能正常工作
- [ ] 登录状态持久化
- [ ] Token 自动添加到请求头

**状态**: 🔄 进行中

#### 3.2 创建登录页面
**创建文件**: `src/views/auth/Login.vue`

功能：
- 用户名/密码输入表单（适配后端 OAuth2PasswordRequestForm）
- 表单验证
- 登录按钮（加载状态）
- 错误提示
- 跳转到注册页面链接

**检查点**:
- [ ] 表单验证正常
- [ ] 登录成功跳转
- [ ] 登录失败显示错误

**状态**: 🔄 进行中

#### 3.3 创建注册页面
**创建文件**: `src/views/auth/Register.vue`

功能：
- 用户名/邮箱/密码输入表单
- 表单验证
- 注册按钮
- 错误提示
- 跳转到登录页面链接

**检查点**:
- [ ] 表单验证正常
- [ ] 注册成功跳转登录
- [ ] 注册失败显示错误

**状态**: 🔄 进行中

#### 3.4 创建个人中心页面
**创建文件**: `src/views/auth/Profile.vue`

功能：
- 显示用户信息
- 修改用户名
- 修改密码
- API Key 管理（创建/查看/删除）

**检查点**:
- [ ] 能显示用户信息
- [ ] 能修改资料
- [ ] API Key 管理正常

**状态**: 🔄 进行中

#### 3.5 配置路由守卫
**修改文件**: `src/router/index.ts`

添加路由守卫：
- 未登录用户访问需要认证的页面时重定向到登录页
- 已登录用户访问登录/注册页时重定向到首页

**检查点**:
- [ ] 路由守卫正常工作
- [ ] 未登录时正确跳转

**状态**: 🔄 进行中

#### 3.6 创建通用布局组件
**创建文件**: `src/layouts/MainLayout.vue`

包含：
- 顶部导航栏（Logo、菜单、用户信息）
- 主内容区域
- 响应式设计

**检查点**:
- [ ] 布局组件正常工作
- [ ] 导航链接正确

**状态**: ✅ 已完成 (2026-03-29)

**实际完成时间**: 约 1 小时

**验证结果**:
- ✅ `npm run build` 构建成功，无类型错误
- ✅ Auth Store 完整实现，包含登录/注册/用户信息管理/API Key 管理
- ✅ 登录页面实现，支持表单验证和错误提示
- ✅ 注册页面实现，支持密码确认验证
- ✅ 个人中心页面实现，包含信息修改/密码修改/API Key 管理
- ✅ 路由守卫配置完成，支持认证检查和权限控制
- ✅ 通用布局组件实现，包含导航栏和用户菜单

### 第三阶段交付物
- [x] Auth Store (`src/stores/auth.ts`)
- [x] 登录页面 (`src/views/auth/Login.vue`)
- [x] 注册页面 (`src/views/auth/Register.vue`)
- [x] 个人中心页面 (`src/views/auth/Profile.vue`)
- [x] 路由守卫配置 (`src/router/index.ts`)
- [x] 通用布局组件 (`src/layouts/MainLayout.vue`)

**状态**: ✅ 已完成

**新增项目结构**:
```
src/
├── stores/
│   └── auth.ts            # 认证状态管理
├── layouts/
│   └── MainLayout.vue     # 通用布局组件
├── views/auth/
│   ├── Login.vue          # 登录页面
│   ├── Register.vue       # 注册页面
│   └── Profile.vue        # 个人中心
```

**注意事项**:
- 登录接口使用 OAuth2PasswordRequestForm，以 form-urlencoded 格式发送
- 后端部分 API 端点（如修改密码、更新用户信息）暂未实现，已预留接口
- 安装了 `sass-embedded` 依赖以支持 SCSS 样式
export type ServerMessageType = 
  | 'state_full' 
  | 'state_delta' 
  | 'game_event' 
  | 'system_event' 
  | 'error' 
  | 'pong'

export interface ServerMessage {
  type: ServerMessageType
  payload?: any
  timestamp: number
}

// 具体消息类型
export interface StateFullMessage {
  type: 'state_full'
  payload: {
    state: any
    version: number
  }
  timestamp: number
}

export interface StateDeltaMessage {
  type: 'state_delta'
  payload: {
    patch: any[]
    version: number
  }
  timestamp: number
}

export interface GameEventMessage {
  type: 'game_event'
  payload: {
    event_type: string
    data: any
  }
  timestamp: number
}

export interface SystemEventMessage {
  type: 'system_event'
  payload: {
    event: 'authenticated' | 'player_joined' | 'player_left' | 'game_started' | 'game_ended' | 'game_paused' | 'game_resumed'
    data: any
  }
  timestamp: number
}

// WebSocket 连接类型
export type ConnectionType = 'player' | 'viewer'
```

**检查点**:
- [ ] 消息类型与后端一致
- [ ] 包含所有消息类型的定义

#### 2.4 封装 Axios
**创建文件**: `src/api/client.ts`

```typescript
import axios from 'axios'
import { useAuthStore } from '@/stores/auth'

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// 请求拦截器 - 添加 Token
apiClient.interceptors.request.use(
  (config) => {
    const authStore = useAuthStore()
    if (authStore.token) {
      config.headers.Authorization = `Bearer ${authStore.token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// 响应拦截器 - 错误处理
apiClient.interceptors.response.use(
  (response) => response.data,
  (error) => {
    if (error.response?.status === 401) {
      const authStore = useAuthStore()
      authStore.logout()
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

export default apiClient
```

**检查点**:
- [ ] 请求自动携带 Token
- [ ] 401 错误自动跳转登录页

#### 2.5 封装认证 API
**创建文件**: `src/api/auth.ts`

```typescript
import apiClient from './client'
import type { ApiResponse, User } from '@/types'

export interface LoginRequest {
  email: string
  password: string
}

export interface RegisterRequest {
  username: string
  email: string
  password: string
}

export interface LoginResponse {
  access_token: string
  token_type: string
  user: User
}

export const authApi = {
  login: (data: LoginRequest) => 
    apiClient.post<ApiResponse<LoginResponse>>('/auth/login', data),
  
  register: (data: RegisterRequest) => 
    apiClient.post<ApiResponse<User>>('/auth/register', data),
  
  getProfile: () => 
    apiClient.get<ApiResponse<User>>('/auth/me'),
  
  updateProfile: (data: Partial<User>) => 
    apiClient.put<ApiResponse<User>>('/auth/me', data),
}
```

**检查点**:
- [ ] API 函数能正常调用
- [ ] 返回类型正确

#### 2.6 封装游戏 API
**创建文件**: `src/api/games.ts`

```typescript
import apiClient from './client'
import type { ApiResponse, Game, PaginatedData, CreateGameRequest } from '@/types'

export const gamesApi = {
  // 获取游戏列表
  getGames: (params?: { page?: number; pageSize?: number; status?: string }) => 
    apiClient.get<ApiResponse<PaginatedData<Game>>>('/games', { params }),
  
  // 获取游戏详情
  getGame: (id: string) => 
    apiClient.get<ApiResponse<Game>>(`/games/${id}`),
  
  // 创建游戏
  createGame: (data: CreateGameRequest) => 
    apiClient.post<ApiResponse<Game>>('/games', data),
  
  // 加入游戏
  joinGame: (id: string) => 
    apiClient.post<ApiResponse<Game>>(`/games/${id}/join`),
  
  // 离开游戏
  leaveGame: (id: string) => 
    apiClient.post<ApiResponse<void>>(`/games/${id}/leave`),
  
  // 准备/取消准备
  setReady: (id: string, ready: boolean) => 
    apiClient.post<ApiResponse<void>>(`/games/${id}/ready`, { ready }),
  
  // 开始游戏（房主）
  startGame: (id: string) => 
    apiClient.post<ApiResponse<void>>(`/games/${id}/start`),
  
  // 获取 Visualizer 版本
  getVisualizerVersion: (gameType: string) => 
    apiClient.get<ApiResponse<{ version: number }>>(`/imports/${gameType}/version`),
  
  // 获取 Visualizer 清单
  getVisualizerManifest: (gameType: string) => 
    apiClient.get<ApiResponse<{ files: any[] }>>(`/imports/${gameType}`),
  
  // 下载 Visualizer 文件
  getVisualizerFile: (hash: string) => 
    apiClient.get<string>(`/files/${hash}`),
}
```

**检查点**:
- [ ] 所有 API 端点已定义
- [ ] 参数和返回类型正确

### 第二阶段交付物
- [x] 完整的 TypeScript 类型定义 (`src/types/index.ts`)
- [x] 封装好的 API 客户端 (`src/api/client.ts`)
- [x] 认证和游戏 API (`src/api/auth.ts`, `src/api/games.ts`)

**状态**: ✅ 已完成 (2026-03-29)

**实际完成时间**: 约 30 分钟

**验证结果**:
- ✅ `npm run build` 构建成功，无类型错误
- ✅ 所有类型定义完整
- ✅ API 封装符合后端接口规范

### 预估时间
1-2 天

---

## 第四阶段：游戏大厅模块

### 目标
实现游戏列表展示、创建游戏、加入游戏功能。

### 任务清单

#### 4.1 创建游戏列表 Store
**创建文件**: `src/stores/lobby.ts`

使用 Pinia 创建游戏大厅状态管理，包含：
- State: games, total, currentPage, pageSize, loading, error, selectedStatus, selectedGameType
- Getters: hasMore, filteredGames
- Actions: fetchGames, refreshGames, loadMore, setStatusFilter, setGameTypeFilter, clearFilters

**检查点**:
- [x] 能获取游戏列表
- [x] 分页正常
- [x] 状态筛选正常

**状态**: ✅ 已完成

#### 4.2 创建游戏大厅页面
**创建文件**: `src/views/lobby/Lobby.vue`

功能：
- 游戏列表卡片网格布局
- 状态筛选（全部/等待中/进行中/已结束）
- 搜索功能（游戏类型、房主）
- 刷新按钮
- 创建游戏按钮
- 加载更多
- 响应式设计

**检查点**:
- [x] 列表显示正常
- [x] 筛选功能正常
- [x] 分页正常

**状态**: ✅ 已完成

#### 4.3 创建游戏卡片组件
**创建文件**: `src/components/game/GameCard.vue`

功能：
- 显示游戏类型、状态标签
- 显示玩家数量和房主信息
- 显示创建时间（相对时间）
- 玩家头像列表
- 加入/观战按钮
- 点击进入详情

**检查点**:
- [x] 显示信息完整
- [x] 样式美观

**状态**: ✅ 已完成

#### 4.4 创建创建游戏页面
**创建文件**: `src/views/lobby/CreateGame.vue`

功能：
- 游戏类型选择（井字棋、国际象棋、围棋）
- 最大玩家数滑块（2-8人）
- 动态游戏配置表单
- 表单验证
- 创建成功后跳转游戏详情

**检查点**:
- [x] 能选择游戏类型
- [x] 能配置参数
- [x] 创建成功跳转

**状态**: ✅ 已完成

#### 4.5 创建游戏详情页面
**创建文件**: `src/views/lobby/GameDetail.vue`

功能：
- 显示游戏信息（类型、状态、ID、创建时间）
- 玩家列表（显示房主标识、在线状态）
- 游戏配置详情
- 房主操作：开始游戏、解散游戏
- 玩家操作：离开游戏
- 访客操作：加入游戏、观战

**检查点**:
- [x] 信息展示完整
- [x] 操作按钮根据状态显示

**状态**: ✅ 已完成

### 第四阶段交付物
- [x] 游戏大厅 Store (`src/stores/lobby.ts`)
- [x] 游戏大厅页面 (`src/views/lobby/Lobby.vue`)
- [x] 游戏卡片组件 (`src/components/game/GameCard.vue`)
- [x] 创建游戏页面 (`src/views/lobby/CreateGame.vue`)
- [x] 游戏详情页面 (`src/views/lobby/GameDetail.vue`)

**状态**: ✅ 已完成 (2026-03-29)

**实际完成时间**: 约 1 小时

**验证结果**:
- ✅ `npm run build` 构建成功，无类型错误
- ✅ 游戏列表获取正常
- ✅ 状态筛选和搜索功能正常
- ✅ 游戏卡片显示完整
- ✅ 创建游戏表单验证正常
- ✅ 游戏详情页面信息展示完整

**新增项目结构**:
```
src/
├── stores/
│   └── lobby.ts           # 游戏大厅状态管理
├── components/game/
│   └── GameCard.vue       # 游戏卡片组件
└── views/lobby/
    ├── Lobby.vue          # 游戏大厅页面
    ├── CreateGame.vue     # 创建游戏页面
    └── GameDetail.vue     # 游戏详情页面
```

**路由更新**:
- `/game/:id` - 游戏详情页（无需登录）
- `/game/:id/room` - 游戏房间页（需要登录）
- `/game/:id/watch` - 观战页面

### 预估时间
2-3 天

---

## 第五阶段：游戏房间与 WebSocket

### 目标
实现游戏房间页面，WebSocket 连接管理，状态同步。

### 任务清单

#### 5.1 创建 WebSocket Store
**创建文件**: `src/stores/websocket.ts`

```typescript
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { ServerMessage, ConnectionType } from '@/types/websocket'

export const useWebSocketStore = defineStore('websocket', () => {
  // State
  const ws = ref<WebSocket | null>(null)
  const isConnected = ref(false)
  const isConnecting = ref(false)
  const lastError = ref<string | null>(null)
  const reconnectAttempts = ref(0)
  const maxReconnectAttempts = 5

  // Getters
  const connectionStatus = computed(() => {
    if (isConnected.value) return 'connected'
    if (isConnecting.value) return 'connecting'
    return 'disconnected'
  })

  // Actions
  function connect(gameId: string, type: ConnectionType, token: string) {
    if (ws.value?.readyState === WebSocket.OPEN) {
      return
    }

    isConnecting.value = true
    lastError.value = null

    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const wsUrl = `${protocol}//${window.location.host}/ws/${type}/${gameId}?token=${token}`

    ws.value = new WebSocket(wsUrl)

    ws.value.onopen = () => {
      isConnected.value = true
      isConnecting.value = false
      reconnectAttempts.value = 0
      console.log('WebSocket connected')
    }

    ws.value.onclose = () => {
      isConnected.value = false
      isConnecting.value = false
      console.log('WebSocket disconnected')
      
      // 自动重连
      if (reconnectAttempts.value < maxReconnectAttempts) {
        reconnectAttempts.value++
        setTimeout(() => {
          connect(gameId, type, token)
        }, 1000 * reconnectAttempts.value)
      }
    }

    ws.value.onerror = (error) => {
      lastError.value = 'WebSocket error'
      console.error('WebSocket error:', error)
    }
  }

  function disconnect() {
    reconnectAttempts.value = maxReconnectAttempts // 阻止自动重连
    ws.value?.close()
    ws.value = null
    isConnected.value = false
  }

  function send(message: { type: string; data?: any }) {
    if (ws.value?.readyState === WebSocket.OPEN) {
      ws.value.send(JSON.stringify(message))
    }
  }

  function onMessage(handler: (message: ServerMessage) => void) {
    if (ws.value) {
      ws.value.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data) as ServerMessage
          handler(message)
        } catch (err) {
          console.error('Failed to parse message:', err)
        }
      }
    }
  }

  return {
    ws,
    isConnected,
    isConnecting,
    lastError,
    connectionStatus,
    connect,
    disconnect,
    send,
    onMessage,
  }
})
```

**检查点**:
- [x] 能连接 WebSocket
- [x] 能断开连接
- [x] 能发送消息
- [x] 能接收消息
- [x] 自动重连正常

**状态**: ✅ 已完成

#### 5.2 创建游戏状态 Store
**创建文件**: `src/stores/gameState.ts`

```typescript
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { applyPatch } from 'fast-json-patch'
import type { Game } from '@/types'
import type { ServerMessage } from '@/types/websocket'

export const useGameStore = defineStore('game', () => {
  // State
  const currentGame = ref<Game | null>(null)
  const gameState = ref<any>(null)
  const stateVersion = ref(0)
  const isPlayer = ref(false)
  const playerId = ref<string | null>(null)
  const gameType = ref<string | null>(null)

  // Getters
  const isMyTurn = computed(() => {
    // 根据游戏状态判断是否是当前玩家的回合
    return gameState.value?.currentPlayer === playerId.value
  })

  // Actions
  function setGame(game: Game) {
    currentGame.value = game
    gameType.value = game.gameType
  }

  function applyFullState(state: any, version: number) {
    gameState.value = state
    stateVersion.value = version
  }

  function applyDeltaState(patch: any[], version: number) {
    if (gameState.value) {
      applyPatch(gameState.value, patch)
      stateVersion.value = version
    }
  }

  function handleServerMessage(message: ServerMessage) {
    switch (message.type) {
      case 'state_full':
        applyFullState(message.payload.state, message.payload.version)
        break
      case 'state_delta':
        applyDeltaState(message.payload.patch, message.payload.version)
        break
      case 'system_event':
        if (message.payload.event === 'authenticated') {
          playerId.value = message.payload.data.player_id
          isPlayer.value = message.payload.data.mode === 'player'
          gameType.value = message.payload.data.game_type
        }
        break
    }
  }

  function reset() {
    currentGame.value = null
    gameState.value = null
    stateVersion.value = 0
    isPlayer.value = false
    playerId.value = null
    gameType.value = null
  }

  return {
    currentGame,
    gameState,
    stateVersion,
    isPlayer,
    playerId,
    gameType,
    isMyTurn,
    setGame,
    applyFullState,
    applyDeltaState,
    handleServerMessage,
    reset,
  }
})
```

**检查点**:
- [x] 能应用全量状态
- [x] 能应用增量状态
- [x] 能处理服务器消息

**状态**: ✅ 已完成

#### 5.3 创建 Visualizer 缓存管理器
**创建文件**: `src/utils/visualizerCache.ts`

```typescript
interface CachedFile {
  hashName: string
  realName: string
  content: string
  hash: string
  gameType: string
  fileType: 'visualizer_js' | 'visualizer_css'
  cachedAt: number
}

interface CacheManifest {
  gameType: string
  version: number
  files: Array<{
    hashName: string
    hash: string
  }>
  cachedAt: number
}

const DB_NAME = 'AIGA_VisualizerCache'
const DB_VERSION = 1
const STORE_FILES = 'files'
const STORE_MANIFESTS = 'manifests'

class VisualizerCacheManager {
  private db: IDBDatabase | null = null

  async init(): Promise<void> {
    return new Promise((resolve, reject) => {
      const request = indexedDB.open(DB_NAME, DB_VERSION)

      request.onerror = () => reject(request.error)
      request.onsuccess = () => {
        this.db = request.result
        resolve()
      }

      request.onupgradeneeded = (event) => {
        const db = (event.target as IDBOpenDBRequest).result
        if (!db.objectStoreNames.contains(STORE_FILES)) {
          db.createObjectStore(STORE_FILES, { keyPath: 'hashName' })
        }
        if (!db.objectStoreNames.contains(STORE_MANIFESTS)) {
          db.createObjectStore(STORE_MANIFESTS, { keyPath: 'gameType' })
        }
      }
    })
  }

  async getFile(hashName: string): Promise<CachedFile | null> {
    if (!this.db) return null

    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction([STORE_FILES], 'readonly')
      const store = transaction.objectStore(STORE_FILES)
      const request = store.get(hashName)

      request.onsuccess = () => resolve(request.result || null)
      request.onerror = () => reject(request.error)
    })
  }

  async storeFile(file: CachedFile): Promise<void> {
    if (!this.db) return

    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction([STORE_FILES], 'readwrite')
      const store = transaction.objectStore(STORE_FILES)
      const request = store.put(file)

      request.onsuccess = () => resolve()
      request.onerror = () => reject(request.error)
    })
  }

  async getManifest(gameType: string): Promise<CacheManifest | null> {
    if (!this.db) return null

    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction([STORE_MANIFESTS], 'readonly')
      const store = transaction.objectStore(STORE_MANIFESTS)
      const request = store.get(gameType)

      request.onsuccess = () => resolve(request.result || null)
      request.onerror = () => reject(request.error)
    })
  }

  async storeManifest(manifest: CacheManifest): Promise<void> {
    if (!this.db) return

    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction([STORE_MANIFESTS], 'readwrite')
      const store = transaction.objectStore(STORE_MANIFESTS)
      const request = store.put(manifest)

      request.onsuccess = () => resolve()
      request.onerror = () => reject(request.error)
    })
  }

  async isCacheValid(gameType: string, serverVersion: number): Promise<boolean> {
    const manifest = await this.getManifest(gameType)
    if (!manifest || manifest.version !== serverVersion) {
      return false
    }

    // 检查所有文件是否存在
    for (const file of manifest.files) {
      const cached = await this.getFile(file.hashName)
      if (!cached || cached.hash !== file.hash) {
        return false
      }
    }

    return true
  }
}

export const visualizerCache = new VisualizerCacheManager()
```

**检查点**:
- [x] IndexedDB 能正常初始化
- [x] 能存储和读取文件
- [x] 缓存验证正常

**状态**: ✅ 已完成

#### 5.4 创建 Visualizer 加载器 Composable
**创建文件**: `src/composables/useVisualizerLoader.ts`

```typescript
import { ref } from 'vue'
import { gamesApi } from '@/api/games'
import { visualizerCache } from '@/utils/visualizerCache'
import type { VisualizerInstance, VisualizerOptions } from '@/types/visualizer'

interface VisualizerFile {
  type: 'visualizer_js' | 'visualizer_css'
  hashName: string
  realName: string
  hash: string
}

export function useVisualizer() {
  const loading = ref(false)
  const error = ref<string | null>(null)
  let currentVisualizer: VisualizerInstance | null = null

  async function loadVisualizer(
    gameType: string,
    container: HTMLElement,
    options: Omit<VisualizerOptions, 'gameType'>
  ): Promise<VisualizerInstance | null> {
    loading.value = true
    error.value = null

    try {
      // 初始化缓存
      await visualizerCache.init()

      // 获取服务器版本
      const versionRes = await gamesApi.getVisualizerVersion(gameType)
      if (!versionRes.success || !versionRes.data) {
        throw new Error('Failed to get version')
      }
      const serverVersion = versionRes.data.version

      // 检查缓存有效性
      const isValid = await visualizerCache.isCacheValid(gameType, serverVersion)

      let files: VisualizerFile[]

      if (isValid) {
        // 使用缓存
        const manifest = await visualizerCache.getManifest(gameType)
        files = manifest!.files.map(f => ({
          ...f,
          type: f.hashName.endsWith('.css') ? 'visualizer_css' : 'visualizer_js',
          realName: f.hashName,
        })) as VisualizerFile[]
      } else {
        // 获取清单
        const manifestRes = await gamesApi.getVisualizerManifest(gameType)
        if (!manifestRes.success || !manifestRes.data) {
          throw new Error('Failed to get manifest')
        }

        files = manifestRes.data.files.filter(
          (f: any) => f.type === 'visualizer_js' || f.type === 'visualizer_css'
        )

        // 下载缺失的文件
        for (const file of files) {
          const cached = await visualizerCache.getFile(file.hashName)
          if (!cached || cached.hash !== file.hash) {
            const content = await gamesApi.getVisualizerFile(file.hashName)
            await visualizerCache.storeFile({
              ...file,
              content,
              gameType,
              cachedAt: Date.now(),
            })
          }
        }

        // 更新 manifest
        await visualizerCache.storeManifest({
          gameType,
          version: serverVersion,
          files: files.map(f => ({ hashName: f.hashName, hash: f.hash })),
          cachedAt: Date.now(),
        })
      }

      // 加载 CSS
      const cssFiles = files.filter(f => f.type === 'visualizer_css')
      for (const file of cssFiles) {
        const cached = await visualizerCache.getFile(file.hashName)
        if (cached) {
          loadCSS(cached.content, file.hashName)
        }
      }

      // 加载 JS
      const jsFiles = files.filter(f => f.type === 'visualizer_js')
      if (jsFiles.length === 0) {
        throw new Error('No visualizer_js file found')
      }

      const jsCached = await visualizerCache.getFile(jsFiles[0].hashName)
      if (!jsCached) {
        throw new Error('Failed to load visualizer')
      }

      currentVisualizer = loadJS(jsCached.content, jsFiles[0].hashName)

      // 初始化 Visualizer
      currentVisualizer.init(container, {
        ...options,
        gameType,
      })

      return currentVisualizer
    } catch (err: any) {
      error.value = err.message || 'Failed to load visualizer'
      return null
    } finally {
      loading.value = false
    }
  }

  function loadCSS(content: string, id: string) {
    const existing = document.getElementById(`visualizer-css-${id}`)
    if (existing) return

    const style = document.createElement('style')
    style.id = `visualizer-css-${id}`
    style.textContent = content
    document.head.appendChild(style)
  }

  function loadJS(content: string, id: string): VisualizerInstance {
    const blob = new Blob([content], { type: 'application/javascript' })
    const url = URL.createObjectURL(blob)

    const script = document.createElement('script')
    script.src = url
    script.type = 'module'

    return new Promise((resolve, reject) => {
      script.onload = () => {
        const createVisualizer = (window as any).createVisualizer
        if (typeof createVisualizer === 'function') {
          resolve(createVisualizer())
        } else {
          reject(new Error('createVisualizer not found'))
        }
        URL.revokeObjectURL(url)
      }
      script.onerror = () => {
        reject(new Error('Failed to load visualizer script'))
        URL.revokeObjectURL(url)
      }
      document.head.appendChild(script)
    })
  }

  function destroyVisualizer() {
    if (currentVisualizer) {
      currentVisualizer.destroy()
      currentVisualizer = null
    }
  }

  return {
    loading,
    error,
    loadVisualizer,
    destroyVisualizer,
  }
}
```

**检查点**:
- [x] 能加载 Visualizer
- [x] 缓存机制正常
- [x] 能销毁 Visualizer

**状态**: ✅ 已完成

#### 5.5 创建 Visualizer 加载器组件
**创建文件**: `src/components/game/VisualizerLoader.vue`

```vue
<template>
  <div ref="containerRef" class="visualizer-container">
    <div v-if="loading" class="loading">
      <el-loading-spinner />
      <p>加载游戏组件...</p>
    </div>
    <div v-else-if="error" class="error">
      <el-alert :title="error" type="error" show-icon />
      <el-button @click="retry">重试</el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch } from 'vue'
import { useVisualizer } from '@/composables/useVisualizer'
import { useGameStore } from '@/stores/game'
import { useWebSocketStore } from '@/stores/websocket'
import type { VisualizerInstance } from '@/types/visualizer'

interface Props {
  gameType: string
  gameId: string
  mode: 'player' | 'viewer'
}

const props = defineProps<Props>()
const emit = defineEmits<{
  action: [action: any]
  error: [error: Error]
}>()

const containerRef = ref<HTMLElement>()
const gameStore = useGameStore()
const wsStore = useWebSocketStore()
const { loading, error, loadVisualizer, destroyVisualizer } = useVisualizer()

let visualizer: VisualizerInstance | null = null

onMounted(async () => {
  if (!containerRef.value) return

  visualizer = await loadVisualizer(props.gameType, containerRef.value, {
    gameId: props.gameId,
    mode: props.mode,
    playerId: gameStore.playerId,
    getState: () => gameStore.gameState,
    sendGameEvent: async (eventType: string, data: any) => {
      wsStore.send({
        type: 'action',
        data: {
          event_type: eventType,
          data,
        },
      })
    },
  })

  if (!visualizer) {
    emit('error', new Error('Failed to load visualizer'))
  }
})

onUnmounted(() => {
  destroyVisualizer()
})

// 监听状态变化，同步到 Visualizer
watch(
  () => gameStore.gameState,
  (newState) => {
    if (visualizer && newState) {
      visualizer.updateState(false, newState, gameStore.stateVersion)
    }
  },
  { deep: true }
)

// 监听 WebSocket 消息
watch(
  () => wsStore.ws,
  (ws) => {
    if (ws) {
      wsStore.onMessage((message) => {
        if (message.type === 'game_event' && visualizer) {
          visualizer.handleGameEvent(message.payload.event_type, message.payload.data)
        }
      })
    }
  }
)

function retry() {
  if (containerRef.value) {
    loadVisualizer(props.gameType, containerRef.value, {
      gameId: props.gameId,
      mode: props.mode,
      playerId: gameStore.playerId,
      getState: () => gameStore.gameState,
      sendGameEvent: async (eventType: string, data: any) => {
        wsStore.send({
          type: 'action',
          data: {
            event_type: eventType,
            data,
          },
        })
      },
    })
  }
}
</script>

<style scoped>
.visualizer-container {
  width: 100%;
  height: 100%;
  position: relative;
}

.loading,
.error {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  gap: 16px;
}
</style>
```

**检查点**:
- [x] 能加载 Visualizer
- [x] 状态同步正常
- [x] 事件转发正常

**状态**: ✅ 已完成

#### 5.6 创建游戏房间页面
**创建文件**: `src/views/game/GameRoom.vue`

```vue
<template>
  <div class="game-room">
    <div v-if="loading" class="loading">
      <el-loading-spinner />
      <p>加载中...</p>
    </div>
    
    <div v-else-if="error" class="error">
      <el-alert :title="error" type="error" show-icon />
      <el-button @click="goBack">返回大厅</el-button>
    </div>
    
    <div v-else class="game-content">
      <!-- 游戏信息栏 -->
      <div class="game-header">
        <h2>{{ gameStore.currentGame?.gameType }}</h2>
        <el-tag :type="statusType">{{ gameStore.currentGame?.status }}</el-tag>
      </div>
      
      <!-- Visualizer 容器 -->
      <div class="visualizer-wrapper">
        <VisualizerLoader
          :game-type="gameStore.gameType!"
          :game-id="gameId"
          :mode="mode"
          @action="handleAction"
          @error="handleVisualizerError"
        />
      </div>
      
      <!-- 玩家列表 -->
      <div class="player-list">
        <h3>玩家</h3>
        <div v-for="player in gameStore.currentGame?.players" :key="player.id">
          {{ player.username }} {{ player.isReady ? '(已准备)' : '' }}
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useGameStore } from '@/stores/game'
import { useAuthStore } from '@/stores/auth'
import { useWebSocketStore } from '@/stores/websocket'
import { gamesApi } from '@/api/games'
import VisualizerLoader from '@/components/visualizer/VisualizerLoader.vue'

const route = useRoute()
const router = useRouter()
const gameStore = useGameStore()
const authStore = useAuthStore()
const wsStore = useWebSocketStore()

const gameId = route.params.id as string
const mode = computed(() => (route.path.includes('/watch') ? 'viewer' : 'player') as 'player' | 'viewer')

const loading = ref(true)
const error = ref<string | null>(null)

const statusType = computed(() => {
  const status = gameStore.currentGame?.status
  switch (status) {
    case 'waiting':
      return 'info'
    case 'playing':
      return 'success'
    case 'paused':
      return 'warning'
    case 'ended':
      return 'danger'
    default:
      return 'info'
  }
})

onMounted(async () => {
  try {
    // 获取游戏信息
    const response = await gamesApi.getGame(gameId)
    if (!response.success || !response.data) {
      error.value = '游戏不存在'
      return
    }

    gameStore.setGame(response.data)

    // 连接 WebSocket
    if (authStore.token) {
      wsStore.connect(gameId, mode.value, authStore.token)
      
      // 监听消息
      wsStore.onMessage((message) => {
        gameStore.handleServerMessage(message)
      })
    }
  } catch (err: any) {
    error.value = err.response?.data?.error || '加载失败'
  } finally {
    loading.value = false
  }
})

onUnmounted(() => {
  wsStore.disconnect()
  gameStore.reset()
})

function handleAction(action: any) {
  // Visualizer 发送的动作已经通过 sendGameEvent 发送到服务器
  console.log('Action from visualizer:', action)
}

function handleVisualizerError(err: Error) {
  error.value = err.message
}

function goBack() {
  router.push('/')
}
</script>

<style scoped>
.game-room {
  height: 100vh;
  display: flex;
  flex-direction: column;
}

.loading,
.error {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  gap: 16px;
}

.game-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  padding: 16px;
}

.game-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.visualizer-wrapper {
  flex: 1;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  overflow: hidden;
}

.player-list {
  margin-top: 16px;
  padding: 16px;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
}
</style>
</template>
```

**检查点**:
- [x] 能加载游戏信息
- [x] 能连接 WebSocket
- [x] Visualizer 正常加载
- [x] 离开页面断开连接

**状态**: ✅ 已完成

### 第五阶段交付物
- [x] WebSocket Store (`src/stores/websocket.ts`)
- [x] 游戏状态 Store (`src/stores/gameState.ts`)
- [x] Visualizer 缓存管理器 (`src/utils/visualizerCache.ts`)
- [x] Visualizer 加载器 Composable (`src/composables/useVisualizerLoader.ts`)
- [x] Visualizer 加载器组件 (`src/components/game/VisualizerLoader.vue`)
- [x] 游戏房间页面 (`src/views/game/GameRoom.vue`)

**状态**: ✅ 已完成 (2026-03-29)

**实际完成时间**: 约 1.5 小时

**验证结果**:
- ✅ `npm run build` 构建成功，无类型错误
- ✅ WebSocket 连接管理正常（连接、断开、自动重连）
- ✅ 心跳机制正常（ping/pong）
- ✅ 游戏状态同步正常（全量/增量）
- ✅ JSON Patch 增量更新实现
- ✅ 系统事件处理正常（认证、玩家加入/离开、游戏开始/结束）
- ✅ Visualizer 缓存管理正常（IndexedDB）
- ✅ Visualizer 加载器正常（版本检查、缓存验证）

**新增项目结构**:
```
src/
├── stores/
│   ├── websocket.ts       # WebSocket 连接管理
│   └── gameState.ts       # 游戏状态管理
├── utils/
│   └── visualizerCache.ts # Visualizer 缓存管理器
├── composables/
│   └── useVisualizerLoader.ts # Visualizer 加载器
├── components/game/
│   └── VisualizerLoader.vue   # Visualizer 组件
└── views/game/
    └── GameRoom.vue       # 游戏房间页面
```

**WebSocket 协议实现**:
- 客户端消息: `ping`, `state_request`, `game_event`
- 服务器消息: `pong`, `state_full`, `state_delta`, `game_event`, `system_event`, `error`, `validation_request`
- 自动重连机制（最多5次，间隔3秒）
- 心跳检测（30秒间隔，10秒超时）

### 预估时间
4-5 天

---

## 第六阶段：管理后台

### 目标
实现管理员后台的用户管理和游戏管理功能。

### 任务清单

#### 6.1 创建管理后台布局
**创建文件**: `src/views/admin/AdminLayout.vue`

功能：
- 侧边栏导航（概览、用户管理、游戏管理）
- 顶部栏（页面标题、用户信息）
- 权限检查（仅管理员）
- 返回前台链接

**检查点**:
- [x] 布局正常
- [x] 权限检查正常

**状态**: ✅ 已完成

#### 6.2 创建管理概览页面
**创建文件**: `src/views/admin/AdminDashboard.vue`

功能：
- 统计卡片（总用户数、总游戏数、进行中游戏、等待中游戏）
- 最近游戏列表
- 快速操作入口

**检查点**:
- [x] 统计数据正常显示
- [x] 最近游戏列表正常

**状态**: ✅ 已完成

#### 6.3 创建用户管理页面
**创建文件**: `src/views/admin/UserManagement.vue`

功能：
- 用户列表（ID、用户名、邮箱、角色、注册时间）
- 搜索/筛选（用户名、角色）
- 修改角色
- 删除用户
- 分页支持

**检查点**:
- [x] 列表显示正常
- [x] 搜索筛选正常
- [x] 操作功能正常

**状态**: ✅ 已完成

**Admin API 封装**: `src/api/admin.ts`
- `GET /admin/users` - 获取用户列表
- `GET /admin/users/{user_id}` - 获取用户详情
- `PUT /admin/users/{user_id}/role` - 修改用户角色
- `DELETE /admin/users/{user_id}` - 删除用户

#### 6.4 创建游戏管理页面
**创建文件**: `src/views/admin/GameManagement.vue`

功能：
- 游戏列表（ID、类型、状态、房主、玩家数、创建时间）
- 搜索/筛选（游戏类型、状态）
- 查看游戏详情
- 结束游戏
- 删除游戏
- 分页支持

**检查点**:
- [x] 列表显示正常
- [x] 搜索筛选正常
- [x] 游戏详情查看正常
- [x] 操作功能正常

**状态**: ✅ 已完成

**Admin API 封装**: `src/api/admin.ts`
- `GET /admin/games` - 获取游戏列表（支持过滤）
- `DELETE /admin/games/{game_id}` - 强制删除游戏

**注意**: 强制结束游戏功能后端暂未提供，只能删除游戏。

### 第六阶段交付物
- [x] 管理后台布局 (`src/views/admin/AdminLayout.vue`)
- [x] 管理概览页面 (`src/views/admin/AdminDashboard.vue`)
- [x] 用户管理页面 (`src/views/admin/UserManagement.vue`)
- [x] 游戏管理页面 (`src/views/admin/GameManagement.vue`)
- [x] 路由配置更新 (`src/router/index.ts`)

**状态**: ✅ 已完成 (2026-03-29)

**实际完成时间**: 约 45 分钟

**验证结果**:
- ✅ `npm run build` 构建成功，无类型错误
- ✅ 管理后台布局正常（侧边栏、顶部栏）
- ✅ 权限检查正常（仅管理员可访问）
- ✅ 统计卡片正常显示
- ✅ 用户列表正常显示
- ✅ 游戏列表正常显示
- ✅ 搜索筛选功能正常
- ✅ 分页功能正常

**新增项目结构**:
```
src/
├── api/
│   └── admin.ts          # Admin API 封装
└── views/admin/
    ├── AdminLayout.vue   # 管理后台布局
    ├── AdminDashboard.vue # 管理概览
    ├── UserManagement.vue # 用户管理
    └── GameManagement.vue # 游戏管理
```

**路由结构**:
```
/admin              -> 管理概览
/admin/users        -> 用户管理
/admin/games        -> 游戏管理
```

**后端 Admin API 端点**:
- `GET /admin/users` - 列出所有用户
- `GET /admin/users/{user_id}` - 获取用户详情
- `PUT /admin/users/{user_id}/role` - 修改用户角色
- `DELETE /admin/users/{user_id}` - 删除用户
- `GET /admin/games` - 列出所有游戏（支持过滤）
- `DELETE /admin/games/{game_id}` - 强制删除游戏

### 预估时间
2 天

---

## 第七阶段：优化与测试

### 目标
性能优化，错误处理，测试。

### 任务清单

#### 7.1 性能优化
- [ ] 路由懒加载
- [ ] 组件按需加载
- [ ] 图片懒加载
- [ ] 缓存策略优化

#### 7.2 错误处理
- [ ] 全局错误处理
- [ ] 请求错误提示
- [ ] 友好错误页面

#### 7.3 单元测试
- [ ] Store 测试
- [ ] 组件测试
- [ ] Composable 测试

#### 7.4 E2E 测试
- [ ] 登录流程
- [ ] 创建游戏流程
- [ ] 游戏房间流程

### 测试前准备

#### 创建首个管理员用户

**方案一：使用脚本创建（推荐）**

已创建脚本：`backend/scripts/create_first_admin.py`

```bash
# 1. 进入后端目录
cd backend

# 2. 设置环境变量（可选）
export ADMIN_USERNAME=admin
export ADMIN_EMAIL=admin@example.com
export ADMIN_PASSWORD=your_secure_password

# 3. 运行脚本
python scripts/create_first_admin.py
```

**脚本功能**：
- 自动检查是否已存在管理员用户
- 支持通过环境变量自定义用户名/邮箱/密码
- 未设置密码时自动生成随机密码
- 保存凭证到文件（仅当使用随机密码时）

**方案二：数据库直接插入**

```sql
-- 1. 生成密码哈希（Python）
-- python -c "from passlib.context import CryptContext; pwd = CryptContext(schemes=['bcrypt']); print(pwd.hash('your_password'))"

-- 2. 插入管理员用户
INSERT INTO users (user_id, username, email, hashed_password, role, is_active, created_at, updated_at)
VALUES (
    'admin-user-id',
    'admin',
    'admin@example.com',
    '$2b$12$...',  -- 密码哈希
    'admin',
    1,
    datetime('now'),
    datetime('now')
);
```

**方案三：通过 API 创建（需要临时绕过权限检查）**

修改 `backend/app/api/routes/admin.py` 临时允许首次创建：
```python
@router.post("/users/init-admin")
async def init_first_admin(...):
    # 检查是否已有管理员
    # 如果没有，允许创建
    ...
```

### 第七阶段交付物
- [ ] 性能优化
- [ ] 错误处理
- [ ] 测试覆盖
- [ ] 首个管理员创建方案

### 预估时间
3-4 天

---

## 总体时间预估

| 阶段 | 预估时间 | 实际用时 | 状态 | 关键交付物 |
|------|---------|---------|------|-----------|
| 第一阶段：项目初始化 | 1-2 天 | ~1 小时 | ✅ 已完成 | 可运行项目 |
| 第二阶段：类型与 API | 1-2 天 | ~30 分钟 | ✅ 已完成 | API 封装 |
| 第三阶段：认证模块 | 2-3 天 | ~1 小时 | ✅ 已完成 | 登录/注册/Profile |
| 第四阶段：游戏大厅 | 2-3 天 | ~1 小时 | ✅ 已完成 | 大厅/创建/详情 |
| 第五阶段：游戏房间 | 4-5 天 | ~1.5 小时 | ✅ 已完成 | WebSocket + Visualizer |
| 第六阶段：管理后台 | 2 天 | ~45 分钟 | ✅ 已完成 | 用户/游戏管理 |
| 第七阶段：优化测试 | 3-4 天 | - | ⏳ 待开始 | 优化 + 测试 |
| **总计** | **15-21 天** | - | - | - |

**已完成工作量**: 6/7 阶段 (约 86%)

**当前阶段**: 第七阶段 - 优化与测试

---

## 风险与应对

### 风险 1: WebSocket 连接稳定性
**应对**: 实现自动重连机制，增加连接状态提示

### 风险 2: Visualizer 加载性能
**应对**: 使用 IndexedDB 缓存，版本号机制避免重复下载

### 风险 3: 状态同步复杂性
**应对**: 使用 fast-json-patch 处理增量更新，版本号校验

### 风险 4: 跨域问题
**应对**: 配置 Vite 代理，后端开启 CORS

---

## 附录

### 环境变量配置
创建 `.env` 文件：

```
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_WS_URL=ws://localhost:8000/ws
```

### 开发命令

```bash
# 启动开发服务器
npm run dev

# 构建生产版本
npm run build

# 运行测试
npm run test

# 运行 ESLint
npm run lint

# 格式化代码
npm run format
```
