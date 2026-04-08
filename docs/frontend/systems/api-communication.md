# API 通信系统

> 与后端 REST API 的 HTTP 通信

---

## 系统概述

API 通信系统基于 Axios 实现，负责与后端 REST API 进行 HTTP 通信。它提供了统一的 HTTP 客户端配置、请求/响应拦截器和按功能分组的 API 模块。

### 核心功能

1. **HTTP 客户端**: 创建 axios 实例，配置 baseURL 和超时
2. **请求拦截**: 自动添加 JWT Token 到请求头
3. **响应拦截**: 统一处理错误响应（如 401 跳转登录）
4. **API 模块**: 按功能分组封装 API 调用

---

## HTTP 客户端

### 客户端配置

```typescript
// api/client.ts
import axios from 'axios'

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
})
```

### 配置说明

| 配置项 | 值 | 说明 |
|--------|-----|------|
| `baseURL` | `/api/v1` | API 基础路径 |
| `timeout` | `10000` | 请求超时时间（10秒） |
| `headers` | `application/json` | 默认 Content-Type |

---

## 拦截器

### 请求拦截器

自动从 localStorage 获取 Token 并添加到请求头：

```typescript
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
```

### 响应拦截器

处理 401 错误，清除 Token 并跳转登录页：

```typescript
apiClient.interceptors.response.use(
  (response: AxiosResponse) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)
```

---

## API 模块

### 模块划分

| 模块 | 文件 | 功能 |
|------|------|------|
| **认证 API** | `api/auth.ts` | 登录、注册、用户信息 |
| **游戏 API** | `api/games.ts` | 游戏管理、可视化 |
| **管理 API** | `api/admin.ts` | 用户管理、游戏管理 |

---

## 认证 API

### 接口列表

| 方法 | 接口 | 说明 |
|------|------|------|
| `POST` | `/auth/login` | 用户登录 |
| `POST` | `/auth/register` | 用户注册 |
| `GET` | `/auth/me` | 获取当前用户信息 |
| `PUT` | `/auth/me` | 更新用户信息 |
| `PUT` | `/auth/password` | 修改密码 |
| `GET` | `/auth/api-keys` | 获取 API Key 列表 |
| `POST` | `/auth/api-keys` | 创建 API Key |
| `DELETE` | `/auth/api-keys/{id}` | 删除 API Key |

### 使用示例

```typescript
import { authApi } from '@/api'

// 登录
const response = await authApi.login({ username, password })
const token = response.data.access_token

// 获取用户信息
const userResponse = await authApi.getProfile()
const user = userResponse.data
```

### 特殊说明

登录接口使用 `application/x-www-form-urlencoded` 格式：

```typescript
login: (data: LoginRequest) =>
  apiClient.post<LoginResponse>(
    '/auth/login',
    new URLSearchParams({
      username: data.username,
      password: data.password,
    }),
    {
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
    }
  )
```

---

## 游戏 API

### 接口列表

| 方法 | 接口 | 说明 |
|------|------|------|
| `GET` | `/games` | 获取游戏列表 |
| `GET` | `/games/{id}` | 获取游戏详情 |
| `POST` | `/games` | 创建游戏 |
| `POST` | `/games/{id}/start` | 启动游戏 |
| `DELETE` | `/games/{id}` | 销毁游戏 |
| `GET` | `/visualizer/{type}/version` | 获取可视化版本 |
| `GET` | `/visualizer/{type}/manifest` | 获取文件清单 |
| `GET` | `/visualizer/{type}/file/{path}` | 下载文件 |
| `GET` | `/game-types` | 获取游戏类型列表 |

### 使用示例

```typescript
import { gamesApi, visualizerApi } from '@/api'

// 获取游戏列表
const games = await gamesApi.getGames({
  skip: 0,
  limit: 20,
  status: 'waiting'
})

// 创建游戏
const newGame = await gamesApi.createGame({
  game_type: 'guess_number',
  config: { max_players: 2 },
  session_name: 'My Game'
})

// 获取可视化版本
const version = await visualizerApi.getVersion('guess_number')
```

---

## 管理 API

### 接口列表

| 方法 | 接口 | 说明 |
|------|------|------|
| `GET` | `/admin/users/count` | 获取用户数量 |
| `GET` | `/admin/users` | 获取用户列表 |
| `GET` | `/admin/users/{id}` | 获取用户详情 |
| `PUT` | `/admin/users/{id}/role` | 更新用户角色 |
| `DELETE` | `/admin/users/{id}` | 删除用户 |
| `GET` | `/admin/games/count` | 获取游戏数量 |
| `GET` | `/admin/games` | 获取游戏列表 |
| `GET` | `/admin/games/{id}` | 获取游戏详情 |
| `PUT` | `/admin/games/{id}/status` | 更新游戏状态 |
| `DELETE` | `/admin/games/{id}` | 删除游戏 |

### 使用示例

```typescript
import { adminApi } from '@/api'

// 获取用户列表
const users = await adminApi.getUsers({ skip: 0, limit: 20 })

// 更新用户角色
await adminApi.updateUserRole(userId, 'trusted')

// 删除游戏
await adminApi.deleteGame(gameId)
```

---

## 错误处理

### 错误格式

后端返回的错误格式：

```json
{
  "detail": "错误信息"
}
```

### 错误处理策略

1. **401 未授权**: 自动清除 Token 并跳转登录页
2. **其他错误**: 在组件中捕获并显示错误信息

```typescript
try {
  await api.someAction()
} catch (err: any) {
  const message = err.response?.data?.detail || err.message || '操作失败'
  // 显示错误提示
}
```

---

## 类型定义

### 请求/响应类型

```typescript
// 登录请求
interface LoginRequest {
  username: string
  password: string
}

// 登录响应
interface LoginResponse {
  access_token: string
  token_type: string
}

// 创建游戏请求
interface CreateGameRequest {
  game_type: string
  config: Record<string, any>
  session_name?: string
}

// 游戏信息
interface Game {
  game_id: string
  session_name: string
  game_type: string
  host_user_id: string
  host_user: string
  status: GameStatus
  players: PlayerInfo[]
  config: Record<string, any>
  created_at: string
}
```

完整类型定义见 [types/index.ts](../../../frontend/src/types/index.ts)

---

## 使用示例

### 在组件中使用

```vue
<script setup lang="ts">
import { gamesApi } from '@/api'
import { ref, onMounted } from 'vue'

const games = ref<Game[]>([])
const loading = ref(false)
const error = ref('')

const fetchGames = async () => {
  loading.value = true
  error.value = ''
  
  try {
    const response = await gamesApi.getGames({ skip: 0, limit: 20 })
    games.value = response.data
  } catch (err: any) {
    error.value = err.response?.data?.detail || '获取失败'
  } finally {
    loading.value = false
  }
}

onMounted(fetchGames)
</script>
```

### 在 Store 中使用

```typescript
// stores/lobby.ts
import { gamesApi } from '@/api'

async function fetchGames() {
  try {
    const response = await gamesApi.getGames({
      skip: skip.value,
      limit: limit.value
    })
    games.value = response.data
  } catch (err: any) {
    error.value = err.response?.data?.error || '获取失败'
  }
}
```

---

## 相关文档

| 文档 | 说明 |
|------|------|
| [../README.md](../README.md) | 前端模块概览 |
| [../important-systems.md](../important-systems.md) | 重要系统说明 |

---

*文档版本: 2026-04-06*
