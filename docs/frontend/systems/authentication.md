# 认证系统

> 用户登录、注册与权限管理

---

## 系统概述

认证系统负责用户认证流程，包括登录、注册、Token 管理和权限控制。它是保障系统安全的基础组件。

### 核心功能

1. **用户登录**: 用户名/密码登录，获取 JWT Token
2. **用户注册**: 新用户注册
3. **Token 管理**: 存储、使用和清除 JWT Token
4. **用户信息**: 获取和更新用户信息
5. **权限控制**: 基于角色的权限检查

---

## 认证流程

### 登录流程

```
用户输入
用户名/密码
    │
    ▼
┌─────────────┐
│  调用登录API  │
│ /auth/login │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  验证成功    │
│ 返回Token   │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ 保存Token   │
│ localStorage│
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ 获取用户信息 │
│ /auth/me    │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  登录完成    │
│ 跳转首页    │
└─────────────┘
```

### 注册流程

```
用户输入
注册信息
    │
    ▼
┌─────────────┐
│  调用注册API  │
│/auth/register│
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  注册成功    │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  跳转登录页  │
└─────────────┘
```

---

## Token 管理

### Token 存储

使用 localStorage 持久化存储：

```typescript
// 登录成功保存 Token
localStorage.setItem('token', access_token)

// 应用启动时读取
const token = localStorage.getItem('token')
```

### Token 使用

通过 Axios 请求拦截器自动添加：

```typescript
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})
```

### Token 失效处理

响应拦截器处理 401 错误：

```typescript
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)
```

---

## 权限控制

### 角色定义

```typescript
type UserRole = 'user' | 'trusted' | 'admin'
```

| 角色 | 权限 |
|------|------|
| `user` | 基础用户权限，可以创建/加入游戏 |
| `trusted` | 受信任用户，拥有更多配额 |
| `admin` | 管理员，可以管理用户和游戏 |

### 权限检查

#### Store 中的 Getters

```typescript
// 是否已登录
const isLoggedIn = computed(() => !!token.value)

// 是否管理员
const isAdmin = computed(() => user.value?.role === 'admin')

// 是否受信任用户
const isTrusted = computed(() => 
  user.value?.role === 'trusted' || user.value?.role === 'admin'
)
```

#### 路由守卫

```typescript
// 需要登录
if (to.meta.requiresAuth && !authStore.isLoggedIn) {
  next('/login')
  return
}

// 需要管理员权限
if (to.meta.requiresAdmin && !authStore.isAdmin) {
  next('/')
  return
}
```

---

## Auth Store

### State

| 状态 | 类型 | 说明 |
|------|------|------|
| `token` | `string \| null` | JWT Token |
| `user` | `User \| null` | 用户信息 |
| `apiKeys` | `ApiKey[]` | API Key 列表 |
| `loading` | `boolean` | 加载状态 |
| `error` | `string \| null` | 错误信息 |

### Actions

#### login

```typescript
async function login(username: string, password: string): Promise<boolean>
```

登录用户，成功后保存 Token 并获取用户信息。

#### register

```typescript
async function register(
  username: string, 
  email: string, 
  password: string
): Promise<boolean>
```

注册新用户。

#### fetchProfile

```typescript
async function fetchProfile(): Promise<boolean>
```

获取当前用户信息。

#### updateProfile

```typescript
async function updateProfile(
  data: { username?: string; email?: string }
): Promise<boolean>
```

更新用户信息。

#### changePassword

```typescript
async function changePassword(
  currentPassword: string, 
  newPassword: string
): Promise<boolean>
```

修改密码。

#### logout

```typescript
function logout(): void
```

登出用户，清除 Token 和用户信息。

---

## 页面组件

### Login.vue

登录页面，提供用户名/密码登录表单。

**功能**:
- 表单验证
- 登录请求
- 错误提示
- 登录成功跳转

### Register.vue

注册页面，提供用户注册表单。

**功能**:
- 表单验证
- 注册请求
- 错误提示
- 注册成功跳转登录页

### Profile.vue

个人资料页面，管理用户信息和 API Key。

**功能**:
- 显示用户信息
- 修改用户名/邮箱
- 修改密码
- API Key 管理（创建、删除、查看）

---

## API 接口

### 认证相关

| 方法 | 接口 | 说明 |
|------|------|------|
| `POST` | `/auth/login` | 用户登录 |
| `POST` | `/auth/register` | 用户注册 |
| `GET` | `/auth/me` | 获取当前用户信息 |
| `PUT` | `/auth/me` | 更新用户信息 |
| `PUT` | `/auth/password` | 修改密码 |

### API Key 相关

| 方法 | 接口 | 说明 |
|------|------|------|
| `GET` | `/auth/api-keys` | 获取 API Key 列表 |
| `POST` | `/auth/api-keys` | 创建 API Key |
| `DELETE` | `/auth/api-keys/{id}` | 删除 API Key |

---

## 使用示例

### 在组件中使用

```vue
<script setup lang="ts">
import { useAuthStore } from '@/stores/auth'
import { storeToRefs } from 'pinia'

const authStore = useAuthStore()
const { user, isLoggedIn, isAdmin } = storeToRefs(authStore)

// 登录
const handleLogin = async (username: string, password: string) => {
  const success = await authStore.login(username, password)
  if (success) {
    // 登录成功
  }
}

// 登出
const handleLogout = () => {
  authStore.logout()
}
</script>
```

### 条件渲染

```vue
<template>
  <div>
    <!-- 登录后显示 -->
    <div v-if="isLoggedIn">
      欢迎, {{ user?.username }}
      <button @click="handleLogout">登出</button>
    </div>
    
    <!-- 未登录显示 -->
    <div v-else>
      <router-link to="/login">登录</router-link>
      <router-link to="/register">注册</router-link>
    </div>
    
    <!-- 管理员显示 -->
    <div v-if="isAdmin">
      <router-link to="/admin">管理后台</router-link>
    </div>
  </div>
</template>
```

---

## 安全考虑

1. **Token 存储**: 使用 localStorage，注意 XSS 防护
2. **Token 传输**: 使用 HTTPS，通过 Authorization Header 发送
3. **Token 失效**: 后端设置过期时间，前端处理 401 错误
4. **密码传输**: 使用 HTTPS，后端加密存储

---

## 相关文档

| 文档 | 说明 |
|------|------|
| [../README.md](../README.md) | 前端模块概览 |
| [../important-systems.md](../important-systems.md) | 重要系统说明 |
| [state-management.md](./state-management.md) | Auth Store 详细说明 |

---

*文档版本: 2026-04-06*
