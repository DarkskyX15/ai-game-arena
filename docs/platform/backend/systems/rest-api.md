# REST API 端点

> 提供 HTTP REST API 接口，用于游戏管理、用户认证、文件下载等操作

---

## 一、API 概述

### 1.1 设计原则

- **RESTful 设计**：使用标准 HTTP 方法和状态码
- **统一响应格式**：所有响应使用 JSON 格式
- **认证分离**：WebSocket 连接自动处理加入/离开，无需手动调用 API
- **权限控制**：基于角色的访问控制（user/trusted/admin）

### 1.2 基础信息

| 项目 | 说明 |
|------|------|
| **基础 URL** | `/api/v1` |
| **认证方式** | JWT Token (Bearer) 或 Cookie |
| **内容类型** | `application/json` |
| **API 文档** | 自动生成的 OpenAPI/Swagger 文档 |

### 1.3 响应格式

**成功响应**：直接返回 Pydantic 序列化后的 JSON 对象。

**错误响应**：

```json
{
    "detail": {
        "code": "ERROR_CODE",
        "message": "错误描述",
        "details": { ... }
    }
}
```

### 1.4 HTTP 状态码

| 状态码 | 含义 | 使用场景 |
|--------|------|----------|
| 200 | OK | 请求成功 |
| 201 | Created | 资源创建成功 |
| 204 | No Content | 删除成功，无返回内容 |
| 400 | Bad Request | 请求参数错误 |
| 401 | Unauthorized | 未认证或 Token 无效 |
| 403 | Forbidden | 无权限访问 |
| 404 | Not Found | 资源不存在 |
| 409 | Conflict | 资源冲突（如用户名已存在） |
| 500 | Internal Server Error | 服务器内部错误 |

---

## 二、认证模块 (/auth)

### 2.1 用户注册

```http
POST /api/v1/auth/register
```

**请求体**：

```json
{
    "username": "alice",
    "email": "alice@example.com",
    "password": "secure_password"
}
```

**响应**：

```json
{
    "user_id": "u_abc123",
    "username": "alice",
    "email": "alice@example.com",
    "role": "user",
    "created_at": "2026-04-05T12:00:00Z"
}
```

**错误码**：

| 错误码 | 说明 |
|--------|------|
| `USERNAME_EXISTS` | 用户名已存在 |
| `EMAIL_EXISTS` | 邮箱已存在 |

---

### 2.2 用户登录

```http
POST /api/v1/auth/login
Content-Type: application/x-www-form-urlencoded
```

**请求体** (OAuth2 格式)：

```
username=alice&password=secure_password
```

**响应**：

```json
{
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "token_type": "bearer",
    "expires_in": 86400
}
```

**Token 有效期**：24 小时（由 `JWT_EXPIRE_HOURS` 配置）

---

### 2.3 获取当前用户

```http
GET /api/v1/auth/me
Authorization: Bearer <token>
```

**响应**：

```json
{
    "user_id": "u_abc123",
    "username": "alice",
    "email": "alice@example.com",
    "role": "user",
    "created_at": "2026-04-05T12:00:00Z"
}
```

---

### 2.4 创建 API Key

```http
POST /api/v1/auth/api-keys
Authorization: Bearer <token>
```

**请求体**：

```json
{
    "name": "My Bot"
}
```

**响应**：

```json
{
    "api_key_id": "key_abc123",
    "name": "My Bot",
    "api_key": "ak_live_xxxxxxxxxxxxxxxxxxxxxxxx",
    "created_at": "2026-04-05T12:00:00Z"
}
```

**⚠️ 注意**：API Key 只在创建时返回一次，请妥善保存！

---

### 2.5 列出 API Keys

```http
GET /api/v1/auth/api-keys
Authorization: Bearer <token>
```

**响应**：

```json
[
    {
        "api_key_id": "key_abc123",
        "name": "My Bot",
        "created_at": "2026-04-05T12:00:00Z"
    }
]
```

---

### 2.6 删除 API Key

```http
DELETE /api/v1/auth/api-keys/{api_key_id}
Authorization: Bearer <token>
```

**响应**：204 No Content

---

## 三、游戏模块 (/games)

### 3.1 列出游戏

```http
GET /api/v1/games
```

**查询参数**：

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `status` | string | 按状态过滤 (waiting/playing/finished) | - |
| `game_type` | string | 按游戏类型过滤 | - |
| `skip` | int | 跳过数量 | 0 |
| `limit` | int | 返回数量 (最大 100) | 20 |

**响应**：

```json
[
    {
        "game_id": "g_abc123",
        "session_name": "Alice's Game",
        "game_type": "guess_number",
        "host_user_id": "u_xxx",
        "host_user": "alice",
        "status": "waiting",
        "players": [
            {
                "user_id": "u_xxx",
                "username": "alice",
                "is_connected": true
            }
        ],
        "config": {
            "max_players": 4
        },
        "created_at": "2026-04-05T12:00:00Z",
        "started_at": null
    }
]
```

**权限**：无需认证

---

### 3.2 创建游戏

```http
POST /api/v1/games
Authorization: Bearer <token>
```

**请求体**：

```json
{
    "session_name": "My Game Room",
    "game_type": "guess_number",
    "config": {
        "max_players": 4,
        "min_number": 1,
        "max_number": 100
    }
}
```

**响应**：

```json
{
    "game_id": "g_abc123",
    "session_name": "My Game Room",
    "game_type": "guess_number",
    "host_user_id": "u_xxx",
    "host_user": "alice",
    "status": "waiting",
    "players": [...],
    "config": {...},
    "created_at": "2026-04-05T12:00:00Z",
    "started_at": null
}
```

**权限**：需要 `trusted` 角色

**错误码**：

| 错误码 | 说明 |
|--------|------|
| `INVALID_GAME_TYPE` | 游戏类型无效 |

---

### 3.3 获取游戏详情

```http
GET /api/v1/games/{game_id}
```

**响应**：游戏详情（同创建响应）

**权限**：无需认证

**错误码**：

| 错误码 | 说明 |
|--------|------|
| `GAME_NOT_FOUND` | 游戏不存在 |

---

### 3.4 启动游戏

```http
POST /api/v1/games/{game_id}/start
Authorization: Bearer <token>
```

**响应**：更新后的游戏信息

**权限**：需要房主身份

**错误码**：

| 错误码 | 说明 |
|--------|------|
| `GAME_NOT_FOUND` | 游戏不存在 |
| `NOT_HOST` | 不是房主 |
| `GAME_NOT_WAITING` | 游戏状态不是 waiting |

---

### 3.5 销毁游戏

```http
DELETE /api/v1/games/{game_id}
Authorization: Bearer <token>
```

**响应**：204 No Content

**权限**：需要房主身份

**错误码**：

| 错误码 | 说明 |
|--------|------|
| `GAME_NOT_FOUND` | 游戏不存在 |
| `NOT_HOST` | 不是房主 |

---

### 3.6 发送系统事件

```http
POST /api/v1/games/{game_id}/system-event
Authorization: Bearer <token>
```

**请求体**：

```json
{
    "event_type": "force_pause",
    "data": {
        "reason": "Maintenance"
    }
}
```

**响应**：

```json
{
    "success": true,
    "message": "System event sent"
}
```

**权限**：需要 `trusted` 角色

**说明**：用于管理员对游戏进行控制操作，如强制暂停、踢出玩家等。

### 3.7 暂停游戏

```http
POST /api/v1/games/{game_id}/pause
Authorization: Bearer <token>
```

**响应**：
```json
{
    "success": true,
    "message": "游戏已暂停"
}
```

**权限**：需要 `trusted` 角色

### 3.8 恢复游戏

```http
POST /api/v1/games/{game_id}/resume
Authorization: Bearer <token>
```

**权限**：需要 `trusted` 角色

### 3.9 踢出玩家

```http
POST /api/v1/games/{game_id}/kick-player
Authorization: Bearer <token>

{
    "player_id": "user_abc"
}
```

**权限**：需要 `trusted` 角色

### 3.10 强制结束游戏

```http
POST /api/v1/games/{game_id}/force-end
Authorization: Bearer <token>
```

**权限**：需要 `trusted` 角色

---

## 四、游戏类型 (/types)

### 4.1 列出游戏类型

获取所有可用的游戏类型及其元数据：

```http
GET /api/v1/types
```

**响应**：游戏类型列表，包含 type、name、description、module、version 等字段。

### 4.2 获取游戏类型配置

获取指定游戏类型的可配置项定义（用于前端渲染配置表单）：

```http
GET /api/v1/types/{game_type}/config
```

**响应**：该游戏类型的 config 字段。

---

## 五、管理模块 (/admin)

### 5.1 获取用户数量

```http
GET /api/v1/admin/users/count
Authorization: Bearer <token>
```

**响应**：

```json
{
    "total": 150
}
```

**权限**：需要 `admin` 角色

---

### 5.2 列出所有用户

```http
GET /api/v1/admin/users?skip=0&limit=20
Authorization: Bearer <token>
```

**响应**：用户列表

**权限**：需要 `admin` 角色

---

### 5.3 获取用户详情

```http
GET /api/v1/admin/users/{user_id}
Authorization: Bearer <token>
```

**响应**：用户详情

**权限**：需要 `admin` 角色

**错误码**：

| 错误码 | 说明 |
|--------|------|
| `USER_NOT_FOUND` | 用户不存在 |

---

### 5.4 修改用户角色

```http
PUT /api/v1/admin/users/{user_id}/role
Authorization: Bearer <token>
```

**请求体**：

```json
{
    "role": "trusted"
}
```

**角色选项**：`user`, `trusted`, `admin`

**响应**：更新后的用户信息

**权限**：需要 `admin` 角色

### 5.5 删除用户

```http
DELETE /api/v1/admin/users/{user_id}
Authorization: Bearer <token>
```

**权限**：需要 `admin` 角色

---

### 5.6 获取游戏数量

```http
GET /api/v1/admin/games/count
Authorization: Bearer <token>
```

**响应**：

```json
{
    "total": 50
}
```

**权限**：需要 `admin` 角色

---

### 5.7 列出所有游戏

```http
GET /api/v1/admin/games?skip=0&limit=20
Authorization: Bearer <token>
```

**响应**：游戏列表

**权限**：需要 `admin` 角色

---

### 5.8 强制销毁游戏

```http
DELETE /api/v1/admin/games/{game_id}
Authorization: Bearer <token>
```

**响应**：204 No Content

**权限**：需要 `admin` 角色

**说明**：管理员可以销毁任何游戏，不受房主限制。

---

## 六、健康检查模块 (/health)

### 5.1 健康检查

```http
GET /api/v1/health
```

**响应**：

```json
{
    "status": "healthy",
    "timestamp": "2026-04-05T12:00:00Z",
    "version": "1.0.0"
}
```

**权限**：无需认证

**用途**：检查服务是否正常运行

---

### 5.2 就绪检查

```http
GET /api/v1/health/ready
```

**响应**：

```json
{
    "ready": true,
    "checks": {
        "database": "ok",
        "game_manager": "ok"
    }
}
```

**权限**：无需认证

**用途**：检查服务是否就绪，可以处理请求。检查数据库连接和 GameManager 状态。

---

## 七、文件模块 (/files)

### 6.1 下载文件

```http
GET /api/v1/files/{hash_name}
```

**响应**：文件内容

**响应头**：

| 头字段 | 说明 |
|--------|------|
| `Content-Type` | 根据文件扩展名自动设置 |
| `ETag` | 文件内容哈希（前16位） |
| `Cache-Control` | `public, max-age=31536000, immutable` |
| `X-Real-Filename` | 原始文件名 |

**权限**：无需认证

**说明**：文件以哈希命名存储，支持长期缓存。用于游戏模块文件下载。

---

## 八、导入模块 (/imports)

### 7.1 获取游戏文件清单

```http
GET /api/v1/imports/{game_type}
```

**响应**：

```json
{
    "game_type": "guess-number",
    "version": "1.0.0",
    "files": [
        {
            "type": "renderer",
            "hash_name": "a1b2c3d4e5f67890.py",
            "real_path": "renderer.py",
            "hash": "sha256:abcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890",
            "size": 1024
        }
    ]
}
```

**字段说明**：

| 字段 | 类型 | 说明 |
|------|------|------|
| `game_type` | string | 游戏类型标识符 |
| `version` | string | 游戏版本号 |
| `files` | array | 文件列表 |
| `files[].type` | string | 文件类型（如 `renderer`、`visualizer`） |
| `files[].hash_name` | string | 哈希文件名，用于下载 |
| `files[].real_path` | string | 原始文件路径（支持多级目录） |
| `files[].hash` | string | 文件 SHA256 哈希值 |
| `files[].size` | integer | 文件大小（字节） |

**权限**：无需认证

**说明**：客户端应先调用此接口获取文件清单，然后根据 `hash_name` 下载文件。

---

### 7.2 获取游戏版本号

```http
GET /api/v1/imports/{game_type}/version
```

**响应**：

```json
{
    "game_type": "guess-number",
    "version": "1.0.0"
}
```

**字段说明**：

| 字段 | 类型 | 说明 |
|------|------|------|
| `game_type` | string | 游戏类型标识符 |
| `version` | string | 游戏版本号 |

**权限**：无需认证

**说明**：用于客户端快速检查是否需要更新。客户端应比较服务器版本与本地缓存版本，如不一致则重新下载文件。

---

## 八、认证方式

### 8.1 JWT Token（推荐）

在请求头中添加：

```http
Authorization: Bearer <access_token>
```

### 8.2 Cookie

登录后，服务器会设置 `access_token` Cookie，浏览器会自动携带。

### 8.3 API Key（WebSocket）

WebSocket 连接使用 API Key 认证：

```javascript
const ws = new WebSocket(
    'ws://localhost:8000/ws/agent/game_123',
    ['ak_live_xxxxxxxxxxxxxxxx']  // API Key 作为子协议
);
```

---

## 九、角色权限

| 角色 | 说明 | 权限 |
|------|------|------|
| `user` | 普通用户 | 创建/加入游戏（需要 trusted 才能创建） |
| `trusted` | 可信用户 | 创建游戏、发送系统事件 |
| `admin` | 管理员 | 所有权限，包括用户管理、强制销毁游戏 |

---

## 十、注意事项

### 10.1 WebSocket 自动处理

- **加入游戏**：WebSocket 连接建立即自动加入
- **离开游戏**：WebSocket 断开即自动离开
- 无需手动调用 join/leave API

### 10.2 分页参数

- `skip` 和 `limit` 用于分页
- 最大 `limit` 为 100
- 默认 `limit` 为 20

### 10.3 错误处理

- 所有错误响应都包含 `code` 和 `message`
- `code` 用于程序识别错误类型
- `message` 用于展示给用户

### 10.4 文件下载

- 使用哈希命名实现内容寻址
- 支持长期缓存（1年）
- 通过 manifest 文件维护哈希到文件名的映射

### 10.5 客户端文件更新流程

1. 调用 `GET /api/v1/imports/{game_type}/version` 获取服务器版本
2. 比较服务器版本与本地缓存版本
3. 如果版本不同，调用 `GET /api/v1/imports/{game_type}` 获取完整清单
4. 根据清单下载文件，使用 `hash` 字段验证完整性
5. 更新本地缓存版本

---

## 十一、相关文档

- [认证系统](authentication.md) - 认证机制详解
- [WebSocket 连接管理](websocket-management.md) - WebSocket API
- [file-manifest.md](../../shared/file-manifest.md) - Manifest 文件格式
- [games.py](../files-overview.md#gamespy) - 游戏路由实现
- [auth.py](../files-overview.md#authpy) - 认证路由实现
- [imports.py](../files-overview.md#importspy) - 导入路由实现

---

*文档版本: 2026-04-05*
