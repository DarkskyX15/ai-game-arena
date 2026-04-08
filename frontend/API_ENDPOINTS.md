# API 端点对比文档

本文档对比前端期望的 API 端点与后端实际实现的端点，记录差异和需要补充的端点。

## 后端已实现端点

### 认证相关 (`/api/v1/auth`)

| 端点 | 方法 | 状态 | 说明 |
|------|------|------|------|
| `/auth/register` | POST | ✅ 已实现 | 用户注册 |
| `/auth/login` | POST | ✅ 已实现 | 用户登录（使用 OAuth2PasswordRequestForm） |
| `/auth/me` | GET | ✅ 已实现 | 获取当前用户信息 |
| `/auth/api-keys` | POST | ✅ 已实现 | 创建 API Key |
| `/auth/api-keys` | GET | ✅ 已实现 | 列出 API Keys |
| `/auth/api-keys/{id}` | DELETE | ✅ 已实现 | 删除 API Key |

**注意**: 后端登录接口使用 `OAuth2PasswordRequestForm`，前端需要以 `application/x-www-form-urlencoded` 格式发送请求。

### 游戏相关 (`/api/v1/games`)

| 端点 | 方法 | 状态 | 说明 |
|------|------|------|------|
| `/games` | GET | ✅ 已实现 | 列出游戏（支持分页和过滤） |
| `/games` | POST | ✅ 已实现 | 创建游戏 |
| `/games/{game_id}` | GET | ✅ 已实现 | 获取游戏详情 |
| `/games/{game_id}/start` | POST | ✅ 已实现 | 启动游戏（仅房主） |
| `/games/{game_id}` | DELETE | ✅ 已实现 | 销毁游戏（仅房主） |
| `/games/{game_id}/system-event` | POST | ✅ 已实现 | 发送系统事件 |
| `/games/{game_id}/pause` | POST | ✅ 已实现 | 暂停游戏（需管理员权限） |
| `/games/{game_id}/resume` | POST | ✅ 已实现 | 恢复游戏（需管理员权限） |

**注意**: 后端没有独立的 `join`, `leave`, `ready` 端点。这些功能通过 WebSocket 处理。

### 文件相关 (`/api/v1/files`)

| 端点 | 方法 | 状态 | 说明 |
|------|------|------|------|
| `/files/{hash_name}` | GET | ✅ 已实现 | 下载文件 |

### 导入相关 (`/api/v1/imports`)

| 端点 | 方法 | 状态 | 说明 |
|------|------|------|------|
| `/imports/{game_type}` | GET | ✅ 已实现 | 获取游戏文件清单 |
| `/imports/{game_type}/version` | GET | ✅ 已实现 | 获取游戏版本号 |

### 健康检查 (`/api/v1/health`)

| 端点 | 方法 | 状态 | 说明 |
|------|------|------|------|
| `/health` | GET | ✅ 已实现 | 健康检查 |
| `/health/ready` | GET | ✅ 已实现 | 就绪检查 |

### 管理员相关 (`/api/v1/admin`)

| 端点 | 方法 | 状态 | 说明 |
|------|------|------|------|
| `/admin/users` | GET | ✅ 已实现 | 列出所有用户（仅管理员） |
| `/admin/users/{user_id}` | GET | ✅ 已实现 | 获取用户详情（仅管理员） |
| `/admin/users/{user_id}/role` | PUT | ✅ 已实现 | 修改用户角色（仅管理员） |
| `/admin/users/{user_id}` | DELETE | ✅ 已实现 | 删除用户（仅管理员） |
| `/admin/games` | GET | ✅ 已实现 | 列出所有游戏（管理员版本） |
| `/admin/games/{game_id}` | DELETE | ✅ 已实现 | 强制销毁游戏（仅管理员） |

---

## 前端期望但后端未实现的端点

### 认证相关

| 端点 | 方法 | 期望功能 | 优先级 | 备注 |
|------|------|----------|--------|------|
| `/auth/me` | PUT | 更新用户信息 | 低 | 当前前端定义但未使用 |
| `/auth/change-password` | POST | 修改密码 | 低 | 当前前端定义但未使用 |

### 游戏相关

| 端点 | 方法 | 期望功能 | 优先级 | 备注 |
|------|------|----------|--------|------|
| `/games/{id}/join` | POST | 加入游戏 | 中 | 后端通过 WebSocket 自动处理 |
| `/games/{id}/leave` | POST | 离开游戏 | 中 | 后端通过 WebSocket 自动处理 |
| `/games/{id}/ready` | POST | 准备/取消准备 | 中 | 后端通过 WebSocket 处理 |

### 游戏类型相关

| 端点 | 方法 | 期望功能 | 优先级 | 备注 |
|------|------|----------|--------|------|
| `/game-types` | GET | 获取支持的游戏类型列表 | 中 | 前端创建游戏时需要 |

---

## 差异处理方案

### 1. 登录接口适配

后端使用 `OAuth2PasswordRequestForm`，前端需要调整：

```typescript
// 修改前
login: (data: { email: string; password: string }) =>
  apiClient.post('/auth/login', data)

// 修改后 - 使用 form-urlencoded 格式
login: (data: { username: string; password: string }) =>
  apiClient.post('/auth/login', new URLSearchParams({
    username: data.username,
    password: data.password
  }), {
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
  })
```

### 2. 加入/离开/准备功能

这些功能通过 WebSocket 实现，前端需要：
- 建立 WebSocket 连接时自动加入游戏
- 断开连接时自动离开游戏
- 通过 WebSocket 发送 ready/unready 消息

### 3. 暂停/恢复游戏

后端已实现独立的 `/pause` 和 `/resume` 端点，需要管理员权限：

```typescript
// 暂停游戏
pauseGame: (id: string) =>
  apiClient.post(`/games/${id}/pause`, { reason: 'admin' })

// 恢复游戏
resumeGame: (id: string) =>
  apiClient.post(`/games/${id}/resume`)
```

---

## 建议后端补充的端点

### 高优先级

1. **`GET /api/v1/game-types`**
   - 功能：返回支持的游戏类型列表
   - 用途：前端创建游戏时显示可选游戏类型
   - 响应示例：
     ```json
     {
       "success": true,
       "data": [
         {
           "gameType": "test-game",
           "name": "测试游戏",
           "description": "用于测试的游戏",
           "minPlayers": 2,
           "maxPlayers": 4
         }
       ]
     }
     ```

### 中优先级

2. **WebSocket 消息文档**
   - 需要明确 WebSocket 消息格式
   - 包括：加入、离开、准备、游戏动作等消息

### 低优先级

3. **`PUT /api/v1/auth/me`** - 更新用户信息
4. **`POST /api/v1/auth/change-password`** - 修改密码

---

## 前端 API 配置调整

### 环境变量支持

创建 `.env` 文件支持 API 前缀配置：

```bash
# .env.development
VITE_API_BASE_URL=/api/v1

# .env.production
VITE_API_BASE_URL=https://api.example.com/api/v1
```

### API 客户端更新

```typescript
// src/api/client.ts
const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
})
```

---

## API 消息格式对比检查

### 认证相关

#### 用户注册 `POST /auth/register`

**后端请求模型 (UserCreate)**:
```python
{
  "username": str,  # min=3, max=32
  "email": EmailStr,
  "password": str   # min=8, max=128
}
```

**前端类型 (RegisterRequest)**:
```typescript
{
  username: string
  email: string
  password: string
}
```

**状态**: ✅ 一致

#### 用户登录 `POST /auth/login`

**后端**: 使用 `OAuth2PasswordRequestForm` (form-urlencoded)
- `username`: str (可以是用户名或邮箱)
- `password`: str

**前端类型 (LoginRequest)**:
```typescript
{
  username: string
  password: string
}
```

**状态**: ⚠️ 前端已适配 form-urlencoded 格式，但字段名从 `email` 改为 `username`

#### 用户信息响应 `UserResponse`

**后端响应**:
```python
{
  "user_id": str,
  "username": str,
  "email": str,
  "role": "user" | "trusted" | "admin",
  "created_at": datetime
}
```

**前端类型 (User)**:
```typescript
{
  id: string        // ❌ 字段名不一致：后端用 user_id
  username: string
  email: string
  role: "user" | "admin"  // ❌ 缺少 "trusted"
  createdAt: string  // ❌ 字段名不一致：后端用 created_at
}
```

**状态**: ❌ **需要修正前端类型**
- `id` → `user_id`
- `role` 需要添加 `"trusted"`
- `createdAt` → `created_at`

#### Token 响应 `TokenResponse`

**后端响应**:
```python
{
  "access_token": str,
  "token_type": str,   # default="bearer"
  "expires_in": int    # 过期时间（秒）
}
```

**前端类型 (LoginResponse)**:
```typescript
{
  access_token: string
  token_type: string
  user: User          // ❌ 后端不返回 user
}
```

**状态**: ❌ **需要修正前端类型** - 移除 `user` 字段，添加 `expires_in`

#### API Key 响应

**后端创建响应 (APIKeyResponse)**:
```python
{
  "api_key_id": str,
  "name": str,
  "key": str,              # 仅创建时返回
  "created_at": datetime,
  "last_used_at": Optional[datetime],
  "is_active": bool
}
```

**后端列表响应 (APIKeyResponseWithoutKey)**:
```python
{
  "api_key_id": str,
  "name": str,
  "created_at": datetime,
  "last_used_at": Optional[datetime],
  "is_active": bool
}
```

**前端类型 (ApiKey)**:
```typescript
{
  id: string           // ❌ 字段名不一致：后端用 api_key_id
  name: string
  key?: string
  createdAt: string    // ❌ 字段名不一致
  lastUsedAt?: string  // ❌ 字段名不一致
}
```

**状态**: ❌ **需要修正前端类型**
- `id` → `api_key_id`
- `createdAt` → `created_at`
- `lastUsedAt` → `last_used_at`
- 列表响应需要单独类型（不包含 key）

---

### 游戏相关

#### 创建游戏 `POST /games`

**后端请求模型 (GameCreate)**:
```python
{
  "game_type": str,
  "config": Dict[str, Any],      # default={}
  "max_players": int             # default=2, ge=1
}
```

**前端类型 (CreateGameRequest)**:
```typescript
{
  gameType: string     // ❌ 字段名不一致：后端用 game_type
  config?: GameConfig
}
```

**状态**: ❌ **需要修正前端类型**
- `gameType` → `game_type`
- 添加 `max_players` 字段

#### 游戏响应 `GameResponse`

**后端响应**:
```python
{
  "game_id": str,
  "game_type": str,
  "host_user_id": str,
  "status": "waiting" | "playing" | "finished",  // ❌ 前端用 "ended"
  "players": List[PlayerInfo],
  "config": Dict[str, Any],
  "created_at": datetime,
  "started_at": Optional[datetime]
}
```

**PlayerInfo 后端**:
```python
{
  "user_id": str,
  "username": str,
  "role": "host" | "player",      // ❌ 前端没有此字段
  "is_connected": bool            // ❌ 前端用 isReady/isBot
}
```

**前端类型 (Game)**:
```typescript
{
  id: string           // ❌ 后端用 game_id
  gameType: string     // ❌ 后端用 game_type
  status: "waiting" | "playing" | "paused" | "ended"  // ❌ 后端用 "finished"
  hostId: string       // ❌ 后端用 host_user_id
  players: Player[]
  maxPlayers: number   // ❌ 后端在 config 中
  createdAt: string    // ❌ 后端用 created_at
  startedAt?: string   // ❌ 后端用 started_at
  endedAt?: string     // ❌ 后端没有此字段
}
```

**前端 Player**:
```typescript
{
  id: string           // ❌ 后端用 user_id
  userId: string       // ❌ 冗余
  username: string
  isReady: boolean     // ❌ 后端用 role/is_connected
  isBot: boolean       // ❌ 后端没有
}
```

**状态**: ❌ **需要大幅修正前端类型**
- 字段命名风格不一致（驼峰 vs 下划线）
- 状态值不一致（"ended" vs "finished"）
- Player 结构完全不同

#### 系统事件 `POST /games/{game_id}/system-event`

**后端请求 (SystemEventRequest)**:
```python
{
  "event_type": str,
  "data": Dict[str, Any]  # default={}
}
```

**前端**: 未定义明确类型

**状态**: ⚠️ 需要添加前端类型定义

---

### 健康检查

#### 健康检查响应 `HealthCheckResponse`

**后端响应**:
```python
{
  "status": str,
  "timestamp": datetime,
  "version": str
}
```

**前端**: 未定义类型

**状态**: ⚠️ 可选：添加前端类型

#### 就绪检查响应 `ReadinessCheckResponse`

**后端响应**:
```python
{
  "ready": bool,
  "checks": Dict[str, str]
}
```

**前端**: 未定义类型

**状态**: ⚠️ 可选：添加前端类型

---

## 需要修正的类型清单

### 高优先级（影响功能）

1. **User 类型**
   - `id` → `user_id`
   - `role` 添加 `"trusted"`
   - `createdAt` → `created_at`

2. **LoginResponse 类型**
   - 移除 `user` 字段
   - 添加 `expires_in` 字段

3. **ApiKey 类型**
   - `id` → `api_key_id`
   - `createdAt` → `created_at`
   - `lastUsedAt` → `last_used_at`

4. **Game/Player 类型**
   - 统一字段命名风格（建议前端适配后端下划线命名）
   - 修正状态枚举值
   - 重新设计 Player 结构

### 中优先级（建议修正）

5. **CreateGameRequest 类型**
   - `gameType` → `game_type`
   - 添加 `max_players`

6. **添加系统事件类型**
   - `SystemEventRequest`

---

## WebSocket 消息格式对比检查

### 客户端 -> 服务端消息

#### 前端定义 (ClientMessageType)

**修正前**:
```typescript
type ClientMessageType = 'action' | 'ping'
```

**修正后**:
```typescript
type ClientMessageType = 'ping' | 'game_event' | 'state_request'
```

**后端支持的消息类型** (来自 `app/models/messages.py`):
- `ping` - 心跳请求 ✅
- `game_event` - 游戏事件（玩家动作）✅
- `state_request` - 状态请求（由 protocol.py 处理）✅

**状态**: ✅ 已修正，移除不存在的 `'action'`，添加 `'game_event'` 和 `'state_request'`

---

### 服务端 -> 客户端消息

#### 前端定义 (ServerMessageType)

**修正前**:
```typescript
type ServerMessageType =
  | 'state_full'
  | 'state_delta'
  | 'game_event'
  | 'system_event'
  | 'error'
  | 'pong'
```

**修正后**:
```typescript
type ServerMessageType =
  | 'state_full'
  | 'state_delta'
  | 'validation_request'  // 新增
  | 'game_event'
  | 'system_event'
  | 'pong'
  | 'error'
```

**后端支持的消息类型** (来自 `app/models/messages.py`):
- `state_full` - 全量状态 ✅
- `state_delta` - 增量状态 ✅
- `validation_request` - 状态校验请求 ✅（新增）
- `game_event` - 游戏事件 ✅
- `system_event` - 系统事件 ✅
- `pong` - 心跳响应 ✅
- `error` - 错误消息 ✅

**状态**: ✅ 已修正，添加缺失的 `'validation_request'`

---

### 消息结构差异

#### 客户端消息结构

**后端期望** (来自 `app/models/messages.py`):
```python
class PingMessage:
    type: "ping"
    payload: { timestamp: float }

class GameEventMessage:
    type: "game_event"
    payload: { game_id: str, event_type: str, data: Dict, target_player_id: Optional[str], timestamp: datetime }
```

**前端修正后**:
```typescript
interface PingMessage {
  type: 'ping'
  payload: { timestamp: number }
}

interface ClientGameEventMessage {
  type: 'game_event'
  payload: { event_type: string, data?: Record<string, any> }
}
```

**状态**: ✅ 前端已修正，使用 `payload` 替代 `data`，与后端一致

---

## 更新记录

| 日期 | 更新内容 |
|------|----------|
| 2026-03-29 | 初始对比文档创建 |
| 2026-03-29 | 校对更新：添加 `/games/{game_id}/pause` 和 `/games/{game_id}/resume` 端点；添加管理员相关端点；添加健康检查就绪端点 |
| 2026-03-29 | 添加 API 消息格式对比检查，发现多处字段命名和结构不一致 |
| 2026-03-29 | 修正 WebSocket 消息类型：ClientMessageType 移除 `'action'`，添加 `'game_event'` 和 `'state_request'`；ServerMessageType 添加 `'validation_request'`；统一消息结构使用 `payload` |
