# 认证授权系统

> 提供 JWT 用户认证和 API Key AI 代理认证，支持密码哈希、Token 生成和缓存验证

---

## 一、系统概述

### 1.1 认证方式

系统支持两种认证方式：

| 认证方式 | 适用场景 | 存储位置 | 有效期 |
|----------|----------|----------|--------|
| **JWT Token** | 人类用户（前端） | 客户端本地存储 | 24 小时 |
| **API Key** | AI 代理 | 客户端配置 | 永久（可撤销） |

### 1.2 架构设计

```
┌─────────────────────────────────────────────────────────────┐
│                      认证授权系统                            │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │                    人类用户认证                        │  │
│  │  ┌──────────────┐    ┌──────────────┐              │  │
│  │  │   注册/登录   │───►│  JWT Token   │              │  │
│  │  │  (bcrypt)    │    │  (24小时)    │              │  │
│  │  └──────────────┘    └──────────────┘              │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │                    AI 代理认证                        │  │
│  │  ┌──────────────┐    ┌──────────────┐              │  │
│  │  │  API Key     │───►│  缓存验证    │              │  │
│  │  │  (HMAC)      │    │  (内存/Redis)│              │  │
│  │  └──────────────┘    └──────────────┘              │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │                    核心组件                           │  │
│  │  - auth.py: 认证路由和工具函数                        │  │
│  │  - dependencies.py: 依赖注入和 Token 验证             │  │
│  │  - api_key_cache.py: API Key 缓存实现                 │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### 1.3 安全特性

- **密码哈希**：使用 bcrypt + SHA-256 预哈希（处理长密码）
- **API Key 哈希**：使用 HMAC-SHA256，支持缓存查找
- **Token 过期**：JWT 24 小时过期，API Key 可手动撤销

---

## 二、JWT 用户认证

### 2.1 用户注册

```python
@router.post("/register", response_model=UserResponse)
async def register(user_data: UserCreate, db: Database = Depends(get_db)):
    """用户注册"""
    # 检查用户名和邮箱是否已存在
    existing = await user_repo.get_by_username(user_data.username)
    if existing:
        raise HTTPException(status_code=409, detail="用户名已存在")
    
    # 创建用户（密码自动哈希）
    hashed_password = hash_password(user_data.password)
    user = await user_repo.create(
        username=user_data.username,
        email=user_data.email,
        hashed_password=hashed_password,
        role="user"
    )
    return UserResponse(...)
```

**请求示例**：

```json
POST /api/v1/auth/register
{
    "username": "player1",
    "email": "player1@example.com",
    "password": "secure_password"
}
```

### 2.2 用户登录

```python
@router.post("/login", response_model=TokenResponse)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """用户登录"""
    # 支持用户名或邮箱登录
    user = await user_repo.get_by_username(form_data.username)
    if not user:
        user = await user_repo.get_by_email(form_data.username)
    
    # 验证密码
    if not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    
    # 生成 JWT Token
    return create_access_token(user.user_id)
```

**响应示例**：

```json
{
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "token_type": "bearer",
    "expires_in": 86400
}
```

### 2.3 Token 验证

```python
async def get_current_user(
    token: Optional[str] = Depends(oauth2_scheme),
    db: Database = Depends(get_db)
) -> User:
    """通过 JWT Token 获取当前用户"""
    # 解码 Token
    payload = jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[AuthConstants.JWT_ALGORITHM]
    )
    user_id = payload.get("sub")
    
    # 查询用户
    user = await user_repo.get_by_user_id(user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="用户不存在或已禁用")
    
    return user
```

---

## 三、API Key 认证

### 3.1 API Key 生成

```python
def generate_api_key() -> str:
    """生成 API Key"""
    random_part = ''.join(
        secrets.choice(string.ascii_lowercase + string.digits)
        for _ in range(32)
    )
    return f"ak_live_{random_part}"

# 示例：ak_live_a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6
```

### 3.2 API Key 创建

```python
@router.post("/api-keys", response_model=APIKeyResponse)
async def create_api_key(
    key_data: APIKeyCreate,
    current_user: User = Depends(get_current_user)
):
    """创建 API Key（每个用户最多 settings.API_KEY_MAX_PER_USER 个）"""
    # 检查数量限制
    count = await api_key_repo.count_by_user_id(current_user.user_id)
    if count >= settings.API_KEY_MAX_PER_USER:
        raise HTTPException(status_code=403, detail=f"API Key 数量已达上限（最多 {settings.API_KEY_MAX_PER_USER} 个）")
    
    # 生成并存储（仅返回一次明文）
    raw_key = generate_api_key()
    key_hash = hash_api_key(raw_key)
    
    api_key = await api_key_repo.create(
        user_id=current_user.user_id,
        key_hash=key_hash,
        name=key_data.name
    )
    
    return APIKeyResponse(key=raw_key, ...)  # 仅此处返回明文
```

### 3.3 API Key 验证流程

```
客户端请求
    │
    ├─── WebSocket: Sec-WebSocket-Protocol: apikey-<key>
    │    或查询参数: ?api_key=<key>
    │
    ▼
┌─────────────────┐
│ 提取 API Key    │
│ _extract_api_key│
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ 查询缓存        │
│ _do_get(hash)   │
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌────────┐ ┌────────┐
│命中    │ │未命中  │
└────┬───┘ └────┬───┘
     │          │
     ▼          ▼
┌────────┐ ┌────────┐
│返回用户│ │刷新缓存│
│信息    │ │重新查询│
└────────┘ └────────┘
```

---

## 四、密码哈希

### 4.1 bcrypt + SHA-256

由于 bcrypt 有 72 字节的输入限制，系统使用 SHA-256 预哈希处理长密码：

```python
def hash_password(password: str) -> str:
    """使用 bcrypt 哈希密码"""
    password_bytes = password.encode('utf-8')
    
    # 超过 72 字节时使用 SHA-256 预哈希
    if len(password_bytes) > 72:
        password_bytes = hashlib.sha256(password_bytes).digest()
    
    salt = bcrypt.gensalt(rounds=12)
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode('utf-8')
```

### 4.2 密码验证

```python
def verify_password(password: str, hashed: str) -> bool:
    """验证密码"""
    password_bytes = password.encode('utf-8')
    
    # 同样使用 SHA-256 预哈希
    if len(password_bytes) > 72:
        password_bytes = hashlib.sha256(password_bytes).digest()
    
    return bcrypt.checkpw(password_bytes, hashed.encode('utf-8'))
```

---

## 五、API Key 缓存

### 5.1 缓存架构

```
┌─────────────────────────────────────────┐
│           APIKeyCache (抽象基类)         │
│                                         │
│  - validate(api_key) -> Result          │
│  - refresh() -> int                     │
│  - invalidate(key_hash)                 │
│                                         │
│  抽象方法：                              │
│  - _do_refresh(entries)                 │
│  - _do_get(key_hash)                    │
│  - _do_set(key_hash, entry)             │
│  - _do_clear()                          │
└─────────────────────────────────────────┘
                    │
        ┌───────────┴───────────┐
        ▼                       ▼
┌─────────────────┐    ┌─────────────────┐
│ InMemoryCache   │    │ RedisCache      │
│ (当前实现)       │    │ (未来扩展)      │
│                 │    │                 │
│ Dict[str, Entry]│    │ Redis Hash      │
└─────────────────┘    └─────────────────┘
```

### 5.2 缓存策略

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `cache_ttl` | 300 秒 | 单个条目的缓存有效期 |
| `refresh_interval` | 60 秒 | 全量刷新间隔 |

### 5.3 内存缓存实现

```python
class InMemoryAPIKeyCache(APIKeyCache):
    """内存中的 API Key 缓存"""
    
    def __init__(self):
        super().__init__(cache_ttl=300, refresh_interval=60)
        self._cache: Dict[str, APIKeyCacheEntry] = {}
    
    async def _do_refresh(self, entries: Dict[str, APIKeyCacheEntry]):
        """刷新内存缓存"""
        self._cache.clear()
        self._cache.update(entries)
    
    async def _do_get(self, key_hash: str) -> Optional[APIKeyCacheEntry]:
        """从内存获取"""
        return self._cache.get(key_hash)
```

---

## 六、核心函数

### 6.1 JWT 相关

```python
def create_access_token(user_id: str) -> TokenResponse:
    """创建 JWT 访问 Token"""
    now = time.time()
    expire = now + (AuthConstants.JWT_EXPIRE_HOURS * 3600)
    
    to_encode = {
        "sub": user_id,
        "exp": expire,
        "iat": now,
        "type": "access"
    }
    
    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=AuthConstants.JWT_ALGORITHM
    )
    
    return TokenResponse(access_token=encoded_jwt, expires_in=...)
```

### 6.2 API Key 相关

```python
def hash_api_key(api_key: str) -> str:
    """使用 HMAC-SHA256 哈希 API Key"""
    secret = settings.API_KEY_HMAC_SECRET or settings.JWT_SECRET_KEY
    return hmac.new(
        secret.encode(),
        api_key.encode(),
        hashlib.sha256
    ).hexdigest()

def verify_api_key(api_key: str, key_hash: str) -> bool:
    """验证 API Key"""
    computed_hash = hash_api_key(api_key)
    return hmac.compare_digest(computed_hash, key_hash)
```

---

## 七、API 端点

### 7.1 认证端点

| 方法 | 端点 | 说明 | 认证 |
|------|------|------|------|
| POST | `/auth/register` | 用户注册 | 否 |
| POST | `/auth/login` | 用户登录 | 否 |
| GET | `/auth/me` | 获取当前用户 | JWT |

### 7.2 API Key 管理端点

| 方法 | 端点 | 说明 | 认证 |
|------|------|------|------|
| POST | `/auth/api-keys` | 创建 API Key | JWT |
| GET | `/auth/api-keys` | 列出 API Keys | JWT |
| DELETE | `/auth/api-keys/{id}` | 删除 API Key | JWT |

---

## 八、使用示例

### 8.1 用户注册和登录

```python
import requests

# 注册
response = requests.post("/api/v1/auth/register", json={
    "username": "player1",
    "email": "player1@example.com",
    "password": "secure_password"
})

# 登录
response = requests.post("/api/v1/auth/login", data={
    "username": "player1",
    "password": "secure_password"
})
token = response.json()["access_token"]

# 使用 Token 访问受保护接口
headers = {"Authorization": f"Bearer {token}"}
response = requests.get("/api/v1/auth/me", headers=headers)
```

### 8.2 API Key 使用

```python
# AI 代理使用 API Key 连接 WebSocket
import websockets

api_key = "ak_live_a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6"

# 方式1: 通过 Sec-WebSocket-Protocol 头部
async with websockets.connect(
    "ws://localhost:8000/ws/agent/game-001",
    subprotocols=[f"apikey-{api_key}"]
) as websocket:
    # 连接已认证，可以发送动作
    await websocket.send(json.dumps({
        "type": "action",
        "payload": {"action": "guess", "number": 50}
    }))

# 方式2: 通过查询参数
async with websockets.connect(
    f"ws://localhost:8000/ws/agent/game-001?api_key={api_key}"
) as websocket:
    # 连接已认证
    ...
```

### 8.3 依赖注入使用

```python
from fastapi import Depends
from app.api.routes.dependencies import get_current_user

@router.get("/games")
async def list_games(current_user: User = Depends(get_current_user)):
    """获取当前用户的游戏列表"""
    # current_user 已通过 JWT 认证
    return await get_user_games(current_user.user_id)
```

---

## 九、安全建议

### 9.1 密码安全

- 最小长度 8 位，建议 12 位以上
- 包含大小写字母、数字、特殊字符
- 定期更换密码

### 9.2 API Key 安全

- 只在创建时显示一次，妥善保存
- 定期轮换 API Key
- 发现泄露立即撤销
- 每个服务使用独立的 API Key

### 9.3 Token 安全

- 使用 HTTPS 传输
- 不在客户端存储敏感信息
- Token 过期后重新登录

---

## 十、相关文档

- [rest-api.md](rest-api.md) - REST API 端点文档
- [auth.py](../files-overview.md#authpy) - 认证路由
- [dependencies.py](../files-overview.md#dependenciespy) - 依赖注入
- [api_key_cache.py](../files-overview.md#api_key_cachepy) - API Key 缓存

---

*文档版本: 2026-04-05*
