# Go PlatformAPI 方案

## 零、前提与定位

本文档以**学习新语言技术栈**为目的，梳理将已拆分的 PlatformAPI 模块用 Go 重新实现的完整方案。GameRunner 保持 Python 实现不变（因为需要 `importlib` 动态加载游戏模块，这是 Python 的生态优势）。

### 保持不变的部分

- **GameRunner (Python)**: 完整保留，`GameManager`、`GameSession`、`StateSync`、`RoomManager`、`SendQueue`、`GameLoader`、`GameInterface` 全部不动
- **数据库表结构**: PostgreSQL 的 `users`、`api_keys` 表结构不变
- **JWT / HMAC 算法**: 签名算法、Secret Key、过期时间不变，保证两边的 Token 可以互认
- **Redis 路由表**: `aiga:game_routing`、`aiga:node_info` 不变

### 变化的部分

| 原来 (Python) | 改为 (Go) |
|---------------|-----------|
| FastAPI + uvicorn | Gin / Echo / Chi + net/http |
| Pydantic 数据验证 | Go struct + go-playground/validator |
| aiosqlite / asyncpg | pgx (Go 原生 PostgreSQL 驱动) |
| python-jose (JWT) | golang-jwt |
| bcrypt (Python) | golang.org/x/crypto/bcrypt |
| python-dotenv | viper 或 os.Getenv |

---

## 一、PlatformAPI 职责清单

Go PlatformAPI 需要实现以下全部 REST 端点（对照现有 Python 代码）：

### 1.1 认证模块 (`/api/v1/auth`)

| 端点 | 方法 | 来源 | 说明 |
|------|------|------|------|
| `/auth/register` | POST | [auth.py#L153](file:///c:/Users/Darksky/Desktop/Ds_Projects/FullStack/ai-game-arena/backend/app/api/routes/auth.py#L153) | 用户注册 |
| `/auth/login` | POST | auth.py#L210 | 用户登录 (OAuth2 password flow) |
| `/auth/me` | GET | auth.py#L260 | 获取当前用户信息 |
| `/auth/me/api-keys` | GET | auth.py#L280 | 列出当前用户的 API Keys |
| `/auth/me/api-keys` | POST | auth.py#L310 | 创建 API Key |
| `/auth/me/api-keys/{id}` | DELETE | auth.py#L360 | 删除 API Key |

业务逻辑要点：
- 注册：检查用户名/邮箱唯一性 → bcrypt 哈希密码 (cost=12，长密码 SHA-256 预哈希) → 插入 users 表
- 登录：查 users 表 → bcrypt 验证 → 生成 JWT (HS256，exp=1h)
- 创建 API Key：HMAC-SHA256 预计算 key_hash，插入 api_keys 表

### 1.2 游戏模块 (`/api/v1/games`)

| 端点 | 方法 | 来源 | 说明 |
|------|------|------|------|
| `/games` | GET | [games.py#L87](file:///c:/Users/Darksky/Desktop/Ds_Projects/FullStack/ai-game-arena/backend/app/api/routes/games.py#L87) | 列出游戏（支持分页、状态/类型过滤） |
| `/games` | POST | games.py#L112 | 创建游戏 → 转发到 GameRunner |
| `/games/{id}` | GET | games.py#L170 | 获取游戏详情 |
| `/games/{id}/start` | POST | games.py#L195 | 启动游戏 → 转发到 GameRunner |
| `/games/{id}` | DELETE | games.py#L282 | 销毁游戏 → 转发到 GameRunner |
| `/games/{id}/system-event` | POST | games.py#L335 | 系统事件 → 转发到 GameRunner |

**关键点**：`/games` GET 需要查询多个 GameRunner 节点——因为游戏分布在不同的 GameRunner Pod 上。有两种做法：

- **方案 A（推荐）**: PlatformAPI 维护一个所有节点的列表，并发 HTTP GET 每个 `/internal/games`，合并排序分页
- **方案 B**: 把游戏摘要信息同步到 Redis，PlatformAPI 直接查 Redis（但需要 GameRunner 主动写 Redis）

### 1.3 管理模块 (`/api/v1/admin`)

| 端点 | 方法 | 来源 | 说明 |
|------|------|------|------|
| `/admin/users/count` | GET | [admin.py#L27](file:///c:/Users/Darksky/Desktop/Ds_Projects/FullStack/ai-game-arena/backend/app/api/routes/admin.py#L27) | 用户总数统计 |
| `/admin/users` | GET | admin.py#L50 | 分页列出所有用户 |
| `/admin/users/{id}` | GET | admin.py#L82 | 获取用户详情 |
| `/admin/users/{id}/role` | PUT | admin.py#L122 | 修改用户角色 |
| `/admin/users/{id}` | DELETE | admin.py#L180 | 删除用户 |
| `/admin/games/count` | GET | admin.py#L220 | 游戏总数统计 |

### 1.4 游戏类型模块 (`/api/v1/types`)

| 端点 | 方法 | 来源 | 说明 |
|------|------|------|------|
| `/types` | GET | [types.py](file:///c:/Users/Darksky/Desktop/Ds_Projects/FullStack/ai-game-arena/backend/app/api/routes/types.py) | 列出所有游戏类型 |
| `/types/{type}/config` | GET | types.py | 获取游戏配置格式 |

这两个端点数据来源是 GameRunner 的 `list_game_types()` 和 `get_game_info()`，需要通过 HTTP 转发。

### 1.5 共享/辅助模块

| 文件 | 说明 |
|------|------|
| 依赖注入中间件 | JWT 解析 → `get_current_user` / `require_admin` / `require_trusted` |
| CORS 中间件 | 等价于 Python `CORSMiddleware` |
| 日志 | 结构化日志（Go 用 `zerolog` 或 `slog`） |
| 统一错误格式 | `{"detail": {"code": "...", "message": "...", "details": ...}}` |

---

## 二、边界契约：PlatformAPI ↔ GameRunner

### 2.1 通信协议

选择 **HTTP + JSON**（而非 gRPC）——理由是当前已在用 HTTP，GameRunner 用 Python 的 FastAPI 本身就提供 HTTP 接口，改造成本最低。

GameRunner 需要暴露一组**内部 API**（不对 Ingress 开放，仅集群内访问）：

```
GameRunner 内部端点 (由 PlatformAPI 调用):

POST   /internal/create_game       请求: {game_id, game_type, config, host_user_id, host_username, session_name}
                                   响应: {success, game?: {...}, error?: {code, message, details}}

POST   /internal/start_game       请求: {game_id}
                                   响应: {success, error?: {code, message}}

DELETE /internal/destroy_game     请求: {game_id, host_user_id}
          ?game_id=xxx             响应: {success}

GET    /internal/list_games       请求: ?status=&type=&skip=&limit=
                                   响应: {games: [...], total: int}

GET    /internal/get_game         请求: ?game_id=xxx
                                   响应: {game: {...} | null}

GET    /internal/list_game_types  响应: {types: ["buckshot", ...]}

GET    /internal/get_game_info    请求: ?game_type=xxx
                                   响应: {name, description, version, config: {...}}

POST   /internal/system_event     请求: {game_id, event_type, data}
                                   响应: {success, data?, error_code?, error_message?}
```

这些内部端点部署在 `GameRunner Pod` 的独立端口（如 `8080`）上，通过 K8s Service 集群内 DNS 访问。

### 2.2 共享数据 = Schema 契约

以下是 PlatformAPI 和 GameRunner 之间传递的数据结构。Go 中需要定义等价的 struct：

```go
// shared/schema.go ── Import no projeto Go

type UserResponse struct {
    UserID    string `json:"user_id"`
    Username  string `json:"username"`
    Email     string `json:"email"`
    Role      string `json:"role"`
    CreatedAt string `json:"created_at"`  // RFC3339
}

type TokenResponse struct {
    AccessToken string `json:"access_token"`
    TokenType   string `json:"token_type"`
    ExpiresIn   int    `json:"expires_in"`
}

type PlayerInfo struct {
    UserID      string `json:"user_id"`
    Username    string `json:"username"`
    IsConnected bool   `json:"is_connected"`
}

type GameResponse struct {
    GameID      string       `json:"game_id"`
    SessionName string       `json:"session_name"`
    GameType    string       `json:"game_type"`
    HostUserID  string       `json:"host_user_id"`
    HostUser    string       `json:"host_user"`
    Status      string       `json:"status"`
    Players     []PlayerInfo `json:"players"`
    Config      interface{}  `json:"config"`       // 游戏特定，保持动态
    CreatedAt   string       `json:"created_at"`
    StartedAt   *string      `json:"started_at"`   // nullable
}

type GameTypeInfo struct {
    GameType     string      `json:"game_type"`
    Name         string      `json:"name"`
    Description  string      `json:"description"`
    Version      string      `json:"version"`
    ConfigFormat interface{} `json:"config_format"`
}

type ErrorDetail struct {
    Code    string      `json:"code"`
    Message string      `json:"message"`
    Details interface{} `json:"details,omitempty"`
}

type ErrorResponse struct {
    Detail ErrorDetail `json:"detail"`
}

// ── 请求体 ──

type UserCreateRequest struct {
    Username string `json:"username" validate:"required,min=3,max=32"`
    Email    string `json:"email"    validate:"required,email"`
    Password string `json:"password" validate:"required,min=8,max=128"`
}

type LoginRequest struct {
    Username string `json:"username"` // OAuth2 form: username + password
    Password string `json:"password"`
}

type GameCreateRequest struct {
    GameType    string                 `json:"game_type" validate:"required"`
    Config      map[string]interface{} `json:"config"`
    SessionName *string                `json:"session_name"`
}

type APIKeyCreateRequest struct {
    Name string `json:"name" validate:"required,min=1,max=64"`
}

type SystemEventRequest struct {
    EventType string                 `json:"event_type" validate:"required"`
    Data      map[string]interface{} `json:"data"`
}

// ── GameRunner 内部 RPC ──

type CreateGameRPCRequest struct {
    GameID       string                 `json:"game_id"`
    GameType     string                 `json:"game_type"`
    Config       map[string]interface{} `json:"config"`
    HostUserID   string                 `json:"host_user_id"`
    HostUsername string                 `json:"host_username"`
    SessionName  *string                `json:"session_name"`
}
```

---

## 三、Go 项目结构

```
go-platform-api/
├── cmd/
│   └── server/
│       └── main.go                  # 入口：初始化 DB、注册路由、启动 HTTP
├── internal/
│   ├── config/
│   │   └── config.go                # 配置加载 (viper)
│   ├── database/
│   │   ├── postgres.go              # pgx 连接池
│   │   └── migrations/
│   │       └── 001_init.sql         # 建表语句（与现有 SQLite schema 对应）
│   ├── domain/                      # 领域模型
│   │   ├── user.go                  # User struct
│   │   └── apikey.go                # APIKey struct
│   ├── repository/                  # 数据访问层
│   │   ├── user_repo.go
│   │   └── apikey_repo.go
│   ├── service/                     # 业务逻辑层
│   │   ├── auth_service.go          # 注册、登录、JWT 生成
│   │   ├── user_service.go          # 用户 CRUD
│   │   ├── apikey_service.go        # API Key 管理
│   │   └── game_service.go          # 游戏代理 → 调 GameRunner HTTP
│   ├── transport/                   # HTTP 传输层
│   │   ├── router.go                # Gin/Echo 路由注册
│   │   ├── middleware/
│   │   │   ├── auth.go              # JWT 中间件
│   │   │   ├── cors.go              # CORS 中间件
│   │   │   └── logging.go           # 请求日志
│   │   └── handler/
│   │       ├── auth_handler.go
│   │       ├── user_handler.go
│   │       ├── apikey_handler.go
│   │       ├── game_handler.go
│   │       └── admin_handler.go
│   └── grpc_client/                 # GameRunner HTTP 客户端
│       └── runner_client.go         # 封装对 GameRunner 的 HTTP 调用
├── pkg/
│   ├── jwt/
│   │   └── jwt.go                   # JWT 生成/验证工具
│   ├── password/
│   │   └── bcrypt.go                # 密码哈希/验证
│   └── response/
│       └── error.go                 # 统一错误响应
├── go.mod
├── go.sum
├── Dockerfile
└── .env.example
```

### Go 框架选择

推荐使用 **Echo**（轻量、高性能、与 Python FastAPI 心智模型接近）。

| FastAPI | Echo |
|---------|------|
| `@router.get("/games")` | `e.GET("/games", handler)` |
| `Depends(get_current_user)` | 中间件 `authMiddleware()` |
| `response_model=GameResponse` | 无内置，手动序列化或代码生成 |
| `HTTPException(400, detail={...})` | `echo.NewHTTPError(400, msg)` 或自定义 |
| `Field(min_length=3, ...)` | `go-playground/validator` tag |
| Pydantic BaseModel | Go struct + json tag |

---

## 四、关键代码示例

### 4.1 JWT 工具

```go
// pkg/jwt/jwt.go
package jwt

import (
    "time"
    "github.com/golang-jwt/jwt/v5"
)

type Claims struct {
    UserID string `json:"sub"`
    jwt.RegisteredClaims
}

func GenerateToken(userID string, secret []byte, expireHours int) (string, time.Time, error) {
    now := time.Now()
    expires := now.Add(time.Duration(expireHours) * time.Hour)

    claims := Claims{
        UserID: userID,
        RegisteredClaims: jwt.RegisteredClaims{
            ExpiresAt: jwt.NewNumericDate(expires),
            IssuedAt:  jwt.NewNumericDate(now),
        },
    }
    token := jwt.NewWithClaims(jwt.SigningMethodHS256, claims)
    signed, err := token.SignedString(secret)
    return signed, expires, err
}

func ValidateToken(tokenStr string, secret []byte) (*Claims, error) {
    token, err := jwt.ParseWithClaims(tokenStr, &Claims{},
        func(t *jwt.Token) (interface{}, error) {
            return secret, nil
        })
    if err != nil {
        return nil, err
    }
    claims, ok := token.Claims.(*Claims)
    if !ok || !token.Valid {
        return nil, jwt.ErrSignatureInvalid
    }
    return claims, nil
}
```

### 4.2 密码哈希

```go
// pkg/password/bcrypt.go
package password

import (
    "crypto/sha256"
    "golang.org/x/crypto/bcrypt"
)

func Hash(pwd string) (string, error) {
    bytes := []byte(pwd)
    if len(bytes) > 72 {
        digest := sha256.Sum256(bytes)
        bytes = digest[:]
    }
    hashed, err := bcrypt.GenerateFromPassword(bytes, 12)
    return string(hashed), err
}

func Verify(pwd, hashed string) error {
    bytes := []byte(pwd)
    if len(bytes) > 72 {
        digest := sha256.Sum256(bytes)
        bytes = digest[:]
    }
    return bcrypt.CompareHashAndPassword([]byte(hashed), bytes)
}
```

### 4.3 JWT 认证中间件

```go
// internal/transport/middleware/auth.go
package middleware

import (
    "net/http"
    "strings"
    "github.com/labstack/echo/v4"
    "go-platform-api/pkg/jwt"
)

func AuthMiddleware(secret []byte) echo.MiddlewareFunc {
    return func(next echo.HandlerFunc) echo.HandlerFunc {
        return func(c echo.Context) error {
            auth := c.Request().Header.Get("Authorization")
            if auth == "" {
                return echo.NewHTTPError(http.StatusUnauthorized, map[string]interface{}{
                    "detail": map[string]interface{}{
                        "code":    "INVALID_CREDENTIALS",
                        "message": "未提供认证信息",
                    },
                })
            }

            tokenStr := strings.TrimPrefix(auth, "Bearer ")
            claims, err := jwt.ValidateToken(tokenStr, secret)
            if err != nil {
                return echo.NewHTTPError(http.StatusUnauthorized, map[string]interface{}{
                    "detail": map[string]interface{}{
                        "code":    "INVALID_TOKEN",
                        "message": "Token 无效或已过期",
                    },
                })
            }

            // 存入上下文，后续 handler 通过 c.Get("user_id") 取出
            c.Set("user_id", claims.UserID)
            return next(c)
        }
    }
}
```

### 4.4 GameRunner HTTP 客户端

```go
// internal/grpc_client/runner_client.go
package grpc_client

import (
    "bytes"
    "context"
    "encoding/json"
    "fmt"
    "net/http"
    "time"
)

type RunnerClient struct {
    baseURL    string
    httpClient *http.Client
}

func NewRunnerClient(baseURL string) *RunnerClient {
    return &RunnerClient{
        baseURL: baseURL,
        httpClient: &http.Client{
            Timeout: 10 * time.Second,
        },
    }
}

// CreateGame 调用 GameRunner 创建游戏
func (c *RunnerClient) CreateGame(ctx context.Context, req CreateGameRPCRequest) (*GameResponse, *ErrorDetail, error) {
    body, _ := json.Marshal(req)
    resp, err := c.httpClient.Post(
        c.baseURL+"/internal/create_game",
        "application/json",
        bytes.NewReader(body),
    )
    if err != nil {
        return nil, nil, fmt.Errorf("runner call failed: %w", err)
    }
    defer resp.Body.Close()

    var result struct {
        Success bool          `json:"success"`
        Game    *GameResponse `json:"game"`
        Error   *ErrorDetail  `json:"error"`
    }
    json.NewDecoder(resp.Body).Decode(&result)

    return result.Game, result.Error, nil
}

// ListGames 聚合查询所有 Runner 节点的游戏列表
func (c *RunnerClient) ListGames(ctx context.Context, status, gameType string, skip, limit int) ([]GameResponse, int, error) {
    // 如果有多个 Runner 节点，需要并发查询再合并
    // 此处简化为单节点示例
    url := fmt.Sprintf("%s/internal/list_games?status=%s&type=%s&skip=%d&limit=%d",
        c.baseURL, status, gameType, skip, limit)

    resp, err := c.httpClient.Get(url)
    if err != nil {
        return nil, 0, err
    }
    defer resp.Body.Close()

    var result struct {
        Games []GameResponse `json:"games"`
        Total int            `json:"total"`
    }
    json.NewDecoder(resp.Body).Decode(&result)

    return result.Games, result.Total, nil
}
```

### 4.5 Handler 示例（注册）

```go
// internal/transport/handler/auth_handler.go
package handler

import (
    "net/http"
    "github.com/labstack/echo/v4"
    "go-platform-api/internal/service"
)

type AuthHandler struct {
    authSvc *service.AuthService
}

func (h *AuthHandler) Register(c echo.Context) error {
    var req UserCreateRequest
    if err := c.Bind(&req); err != nil {
        return echo.NewHTTPError(http.StatusBadRequest, map[string]interface{}{
            "detail": map[string]interface{}{
                "code":    "INVALID_REQUEST",
                "message": "请求格式无效",
            },
        })
    }

    user, err := h.authSvc.Register(c.Request().Context(), req)
    if err != nil {
        // err 中包含业务错误码，统一映射为 HTTP 状态码
        return translateAuthError(err)
    }

    return c.JSON(http.StatusCreated, user)
}
```

### 4.6 统一错误响应

```go
// pkg/response/error.go
package response

import "net/http"

type AppError struct {
    Code       string
    Message    string
    HTTPStatus int
}

// 预定义业务错误
var (
    ErrUsernameExists   = &AppError{"USERNAME_EXISTS", "用户名已存在", http.StatusConflict}
    ErrEmailExists      = &AppError{"EMAIL_EXISTS", "邮箱已存在", http.StatusConflict}
    ErrInvalidCreds     = &AppError{"INVALID_CREDENTIALS", "用户名或密码错误", http.StatusUnauthorized}
    ErrUserNotFound     = &AppError{"USER_NOT_FOUND", "用户不存在", http.StatusNotFound}
    ErrGameNotFound     = &AppError{"GAME_NOT_FOUND", "游戏不存在", http.StatusNotFound}
    ErrNotHost          = &AppError{"NOT_HOST", "只有房主可以执行此操作", http.StatusForbidden}
    ErrInsufficientPerm = &AppError{"INSUFFICIENT_PERMISSION", "权限不足", http.StatusForbidden}
)

func ErrorResponse(err *AppError) map[string]interface{} {
    return map[string]interface{}{
        "detail": map[string]interface{}{
            "code":    err.Code,
            "message": err.Message,
        },
    }
}
```

---

## 五、Go 独有收益点

切换到 Go 后，PlatformAPI 可以获得 Python 没有的几个能力：

### 5.1 编译期类型安全

Python 的 Pydantic 是**运行时**验证。Go 的 struct 是**编译期**检查。如果字段名拼错或类型不匹配，编译直接报错，不需要等到单元测试或线上。

```go
// Go: 编译期就发现问题
var resp GameResponse
resp.GameID = 42       // 编译错误：cannot use 42 (int) as string
resp.HostUserID = "u1" // 正确
// vs
// Python: 运行到此处才报错
// resp = GameResponse(game_id=42)  # Pydantic 抛 ValidationError 于运行时
```

### 5.2 单二进制部署

Go 编译产出是一个静态链接的二进制文件，不需要 Python 运行时、不需要 `pip install`、不需要管理虚拟环境。Dockerfile 极简：

```dockerfile
FROM scratch  # 或 alpine:3.19
COPY platform-api /platform-api
COPY .env / .env
ENTRYPOINT ["/platform-api"]
```

### 5.3 更优的并发模型

Go 的 goroutine 比 Python asyncio task 内存开销更低（2KB vs 数KB），且天然多核并行——不需要 GIL 限制。不过 PlatformAPI 是 I/O 密集型，实际收益有限，但如果未来需要大量并发调用 GameRunner（如聚合多节点游戏列表），Go 的并发模型代码更简洁：

```go
// 并发请求多个 GameRunner 节点
func (c *RunnerClient) ListGamesFromAllNodes(ctx context.Context, ...) ([]GameResponse, error) {
    var wg sync.WaitGroup
    mu := sync.Mutex{}
    var allGames []GameResponse

    for _, node := range c.nodes {
        wg.Add(1)
        go func(nodeURL string) {
            defer wg.Done()
            games, err := c.listGamesFromNode(ctx, nodeURL, ...)
            if err != nil { return }
            mu.Lock()
            allGames = append(allGames, games...)
            mu.Unlock()
        }(node)
    }
    wg.Wait()
    return allGames, nil
}
```

---

## 六、K8s 部署变化

### 6.1 新的 Deployment 拓扑

```
之前（纯 Python）                     之后（Go + Python）

┌──────────────────────┐          ┌──────────────────────┐  ┌──────────────────────┐
│ Deployment:           │          │ Deployment:           │  │ Deployment:           │
│   backend-app         │          │   platform-api (Go)   │  │   game-runner (Python)│
│                       │          │                       │  │                       │
│ Pod:                  │          │ Pod:                  │  │ Pod:                  │
│  FastAPI (Python)     │          │  Echo/Go              │  │  uvicorn/FastAPI      │
│   REST + WS 全包       │          │  REST only            │  │  WS + internal REST    │
│                       │          │  端口: 8000            │  │  端口: 8000(WS)       │
│                       │          │                       │  │        8080(internal)  │
└──────────────────────┘          └──────────────────────┘  └──────────────────────┘

  Service: 不变                    Service: platform-api     Service: game-runner
  Ingress: /api/* → platform-api   Service: game-runner      (和之前一样)
           /ws/*  → game-runner
```

### 6.2 Dockerfile

```dockerfile
# go-platform-api/Dockerfile
FROM golang:1.23-alpine AS builder
WORKDIR /app
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 go build -o platform-api ./cmd/server

FROM alpine:3.20
RUN apk add --no-cache ca-certificates
COPY --from=builder /app/platform-api /platform-api
COPY --from=builder /app/.env.example / .env    # 实际部署由 ConfigMap 覆盖
EXPOSE 8000
ENTRYPOINT ["/platform-api"]
```

---

## 七、迁移策略

### 渐进式切换（推荐）

| 阶段 | 操作 | 风险 |
|------|------|:--:|
| **Phase 1** | 把 Python PlatformAPI 后端拆出独立模块（内部重构） | 低 |
| **Phase 2** | Go PlatformAPI 开发，单元测试 + 本地 Docker Compose 验证 | 低 |
| **Phase 3** | 双部署：Ingress 按权重分流（10% Go + 90% Python） | 中 |
| **Phase 4** | 逐步增加 Go 流量至 100%，下线 Python PlatformAPI Pod | 中 |
| **Phase 5** | 移除 Python 后端中的 PlatformAPI 代码 | 低 |

每个阶段都可回滚——因为 Go 和 Python 暴露相同的 REST API，Ingress 层面换一下 upstream 即可。

### 兼容性检查清单

| 检查项 | 说明 |
|--------|------|
| JWT 密钥一致 | Go 和 Python 用同一个 `JWT_SECRET_KEY` |
| bcrypt cost 一致 | 两边都是 cost=12 |
| API Key HMAC 一致 | 都用 HMAC-SHA256，同一个 `API_KEY_HMAC_SECRET` |
| 错误格式一致 | `{"detail": {"code":"...","message":"...","details":...}}` |
| CORS 一致 | 同样的 allowed origins |
| 分页参数一致 | `skip` / `limit` 参数名和上限相同 |

---

## 八、学习路线建议

如果这是学习 Go 的项目，建议按以下顺序逐步掌握：

| 阶段 | 学什么 | 实现什么 |
|------|--------|----------|
| 1 | Go 基础语法 + struct | `domain/user.go`、`schema.go` |
| 2 | Go module + 依赖管理 | `go.mod` + `go get` 拉库 |
| 3 | PostgreSQL + pgx | `repository/user_repo.go` 实现 SQL 查询 |
| 4 | bcrypt + JWT | `pkg/jwt`、`pkg/password` |
| 5 | Echo 框架 + 中间件 | `/auth/register`、`/auth/login` 先打通 |
| 6 | HTTP 客户端 | 调 GameRunner HTTP 的 `runner_client.go` |
| 7 | 错误处理模式 | `pkg/response/error.go` 统一错误 |
| 8 | 分层架构 | handler → service → repository 三层 |
| 9 | Docker + K8s 部署 | Dockerfile、Deployment YAML |
| 10 | 并发编程 | 多节点聚合游戏列表时用 goroutine + WaitGroup |

---

## 九、当前 Python 端点 → Go 映射速查表

```
Python 端点                              Go Handler 函数               Service 方法
───────────────────────────────────────────────────────────────────────────────────────
POST   /api/v1/auth/register             Auth.Register()               AuthService.Register()
POST   /api/v1/auth/login                Auth.Login()                  AuthService.Login()
GET    /api/v1/auth/me                   Auth.Me()                     AuthService.GetMe()
GET    /api/v1/auth/me/api-keys          Auth.ListAPIKeys()            APIKeyService.ListByUser()
POST   /api/v1/auth/me/api-keys          Auth.CreateAPIKey()           APIKeyService.Create()
DELETE /api/v1/auth/me/api-keys/{id}     Auth.DeleteAPIKey()           APIKeyService.Delete()
                                                                  
GET    /api/v1/games                     Game.List()                   GameService.List()
POST   /api/v1/games                     Game.Create()                 GameService.Create()
GET    /api/v1/games/{id}                Game.Get()                    GameService.Get()
POST   /api/v1/games/{id}/start          Game.Start()                  GameService.Start()
DELETE /api/v1/games/{id}                Game.Destroy()                GameService.Destroy()
POST   /api/v1/games/{id}/system-event   Game.SystemEvent()            GameService.SendSystemEvent()
                                                                  
GET    /api/v1/admin/users/count         Admin.CountUsers()            UserService.Count()
GET    /api/v1/admin/users               Admin.ListUsers()             UserService.List()
GET    /api/v1/admin/users/{id}          Admin.GetUser()               UserService.Get()
PUT    /api/v1/admin/users/{id}/role     Admin.UpdateRole()            UserService.UpdateRole()
DELETE /api/v1/admin/users/{id}          Admin.DeleteUser()            UserService.Delete()
GET    /api/v1/admin/games/count         Admin.CountGames()            GameService.Count()
                                                                  
GET    /api/v1/types                     Types.List()                  GameService.ListTypes()
GET    /api/v1/types/{type}/config       Types.Config()                GameService.GetGameInfo()

总计: 19 个端点
```

PlatformAPI 的 GameService 本质上是"GameRunner 的 HTTP 代理层"——不包含任何游戏逻辑，只是转换请求格式 + 转发 + 转换响应格式。
