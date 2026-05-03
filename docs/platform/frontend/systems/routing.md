# 路由系统

> 前端页面路由与导航控制

---

## 系统概述

路由系统基于 Vue Router 实现，负责前端页面的路由管理和导航控制。它定义了所有页面的路由映射，实现了路由守卫进行认证检查和权限控制，支持动态路由参数区分不同的游戏模式。

### 核心功能

1. **路由定义**: 定义所有页面路由和组件映射
2. **路由守卫**: 实现认证检查和权限控制
3. **动态路由**: 支持带参数的路由（如 `/room/:id`）
4. **模式区分**: 区分 play 和 watch 两种游戏模式

---

## 路由配置

### 路由模式

使用 `createWebHistory` 创建 HTML5 History 模式的路由：

```typescript
const router = createRouter({
  history: createWebHistory(),
  routes: [...]
})
```

### 路由结构

```
┌─────────────────────────────────────────────────────────┐
│                      路由结构                            │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  /                         → Lobby (首页)               │
│  /login                    → Login (登录)               │
│  /register                 → Register (注册)            │
│  /profile                  → Profile (个人资料)          │
│  /game/create              → CreateGame (创建游戏)       │
│  /game/:id                 → GameDetail (游戏详情)       │
│  /room/:id                 → GameRoom (游戏房间-play)    │
│  /watch/:id                → GameRoom (游戏房间-watch)   │
│  /admin                    → AdminLayout (管理后台)      │
│    /admin                  → AdminDashboard (仪表盘)     │
│    /admin/users            → UserManagement (用户管理)   │
│    /admin/games            → GameManagement (游戏管理)   │
│  /*                        → 404 (404页面)               │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

---

## 路由列表

### 公共路由

| 路由 | 名称 | 组件 | 说明 |
|------|------|------|------|
| `/` | Home | Lobby.vue | 游戏大厅首页 |
| `/game/:id` | GameDetail | GameDetail.vue | 游戏详情页 |

### 认证相关路由

| 路由 | 名称 | 组件 | 说明 | Meta |
|------|------|------|------|------|
| `/login` | Login | Login.vue | 登录页面 | `public`, `guestOnly` |
| `/register` | Register | Register.vue | 注册页面 | `public`, `guestOnly` |
| `/profile` | Profile | Profile.vue | 个人资料 | `requiresAuth` |

### 游戏相关路由

| 路由 | 名称 | 组件 | 说明 | Meta |
|------|------|------|------|------|
| `/game/create` | CreateGame | CreateGame.vue | 创建游戏 | `requiresAuth` |
| `/room/:id` | GameRoom | GameRoom.vue | 游戏房间（参与） | `requiresAuth`, `mode: 'play'`, `fullscreen: true` |
| `/watch/:id` | GameWatch | GameRoom.vue | 游戏房间（观看） | `requiresAuth`, `mode: 'watch'`, `fullscreen: true` |

### 管理后台路由

| 路由 | 名称 | 组件 | 说明 | Meta |
|------|------|------|------|------|
| `/admin` | AdminDashboard | AdminDashboard.vue | 管理仪表盘 | `requiresAuth`, `requiresAdmin` |
| `/admin/users` | UserManagement | UserManagement.vue | 用户管理 | `requiresAuth`, `requiresAdmin` |
| `/admin/games` | GameManagement | GameManagement.vue | 游戏管理 | `requiresAuth`, `requiresAdmin` |

---

## 路由守卫

### 守卫逻辑

```typescript
router.beforeEach(async (to, _from, next) => {
  const authStore = useAuthStore()
  const isLoggedIn = authStore.isLoggedIn

  // 如果有 token 但没有用户信息，尝试获取用户信息
  if (isLoggedIn && !authStore.user) {
    await authStore.fetchProfile()
  }

  // 需要登录的页面
  if (to.meta.requiresAuth && !authStore.isLoggedIn) {
    next('/login')
    return
  }

  // 需要管理员权限的页面
  if (to.meta.requiresAdmin && !authStore.isAdmin) {
    next('/')
    return
  }

  // 仅限未登录用户访问的页面（登录、注册）
  if (to.meta.guestOnly && authStore.isLoggedIn) {
    next('/')
    return
  }

  next()
})
```

### Meta 字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `public` | boolean | 公开页面，不需要登录 |
| `guestOnly` | boolean | 仅限未登录用户访问 |
| `requiresAuth` | boolean | 需要登录才能访问 |
| `requiresAdmin` | boolean | 需要管理员权限 |
| `mode` | string | 游戏模式：`play` 或 `watch` |
| `fullscreen` | boolean | 全屏模式，不显示 Header/Footer |

---

## 路由参数

### 动态路由参数

#### 游戏详情页

```typescript
{
  path: '/game/:id',
  name: 'GameDetail',
  component: () => import('@/views/lobby/GameDetail.vue'),
}
```

在组件中获取参数：

```typescript
import { useRoute } from 'vue-router'

const route = useRoute()
const gameId = route.params.id as string
```

#### 游戏房间页

```typescript
{
  path: '/room/:id',
  name: 'GameRoom',
  component: () => import('@/views/game/GameRoom.vue'),
  meta: { requiresAuth: true, mode: 'play' },
}
```

---

## 游戏模式

### Play 模式

- **路由**: `/room/:id`
- **Meta**: `mode: 'play'`
- **功能**: 参与游戏，可以发送游戏事件
- **WebSocket 连接类型**: `player`

### Watch 模式

- **路由**: `/watch/:id`
- **Meta**: `mode: 'watch'`
- **功能**: 观看游戏，只接收状态更新
- **WebSocket 连接类型**: `viewer`

### 模式区分实现

在 GameRoom.vue 中通过路由 meta 区分模式：

```typescript
const route = useRoute()
const isPlayMode = route.meta.mode === 'play'
const isWatchMode = route.meta.mode === 'watch'
const connectionType = isPlayMode ? 'player' : 'viewer'
```

### 全屏模式实现

在 App.vue 中通过路由 `meta.fullscreen` 控制布局显示：

```typescript
const showLayout = computed(() => {
  // 登录/注册页面不使用布局
  if (noLayoutRoutes.includes(route.path)) return false
  // 管理后台使用自己的布局，不使用 MainLayout
  if (route.path.startsWith('/admin')) return false
  // 全屏模式（如游戏房间）不使用 MainLayout
  if (route.meta.fullscreen) return false
  return true
})
```

全屏模式下：
- 不显示 MainLayout（无 Header/Footer）
- VisualizerLoader 占满整个视口
- 侧边面板（SidePanel）悬浮覆盖在视口之上

---

## 代码示例

### 导航到游戏房间

```typescript
import { useRouter } from 'vue-router'

const router = useRouter()

// 参与游戏
router.push(`/room/${gameId}`)

// 观看游戏
router.push(`/watch/${gameId}`)
```

### 编程式导航

```typescript
// 使用路由名称
router.push({ name: 'GameDetail', params: { id: gameId } })

// 带查询参数
router.push({ name: 'Lobby', query: { status: 'waiting' } })
```

### 路由守卫中使用

```typescript
// 登录后重定向到之前访问的页面
const redirect = route.query.redirect as string
next(redirect || '/')
```

---

## 相关文档

| 文档 | 说明 |
|------|------|
| [../README.md](../README.md) | 前端模块概览 |
| [../important-systems.md](../important-systems.md) | 重要系统说明 |

---

*文档版本: 2026-04-06*
