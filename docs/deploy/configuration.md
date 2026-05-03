# 配置参考

> AIGA 全部环境变量与配置项说明。

---

## 后端配置（.env）

位置：`backend/.env`，由 `pydantic-settings` 按环境变量加载。

### 认证安全

| 变量 | 必填 | 默认值 | 说明 |
|------|------|--------|------|
| `JWT_SECRET_KEY` | **是** | 无 | JWT Token 签名密钥。生产环境使用 `openssl rand -hex 32` 生成 |
| `API_KEY_HMAC_SECRET` | 否 | `""` | API Key 高性能验证密钥，32 字节随机值 |

### 数据库

| 变量 | 必填 | 默认值 | 说明 |
|------|------|--------|------|
| `DATABASE_PATH` | 否 | `data/buckshot.db` | SQLite 数据库文件路径。绝对路径或相对于 backend 目录 |

### 网络

| 变量 | 必填 | 默认值 | 说明 |
|------|------|--------|------|
| `CORS_ORIGINS` | 否 | `*` | 允许的跨域来源，多个用逗号分隔。生产环境建议设为前端域名 |
| `DEBUG` | 否 | `True` | 调试模式。**生产环境必须设为 `False`** |

### 文件存储

| 变量 | 必填 | 默认值 | 说明 |
|------|------|--------|------|
| `STATIC_FILES_DIR` | 否 | `static/files` | 游戏模块客户端文件存储目录 |
| `STATIC_MANIFEST_DIR` | 否 | `static/manifest` | 游戏模块文件清单存储目录 |

### 游戏模块

| 变量 | 必填 | 默认值 | 说明 |
|------|------|--------|------|
| `GAMES_REGISTRY_PATH` | 否 | `games.json` | 游戏注册表文件路径 |
| `GAMES_BACKEND_DIR` | 否 | `app/games` | 游戏后端代码目录 |

### API Key 限制

| 变量 | 必填 | 默认值 | 说明 |
|------|------|--------|------|
| `API_KEY_MAX_PER_USER` | 否 | `6` | 每用户最多 API Key 数量 |

---

## 生产环境推荐配置

```env
# backend/.env
JWT_SECRET_KEY=a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4
DEBUG=False
CORS_ORIGINS=https://your-domain.com
API_KEY_HMAC_SECRET=f1e2d3c4b5a6f1e2d3c4b5a6f1e2d3c4
DATABASE_PATH=/var/lib/aiga/aiga.db
```

---

## 前端构建配置

前端通过 Vite 构建，生产环境需配置 API 代理或使用 Nginx。

### 环境变量（构建时）

前端 `VITE_API_BASE_URL` 通过 Vite 的 `env` 文件配置：

```env
# frontend/.env.production
VITE_API_BASE_URL=/api/v1
```

如果后端和前端部署在同一域名下，使用相对路径 `/api/v1` 即可。否则需设置为完整 URL。

### Nginx 反向代理

```nginx
server {
    listen 80;
    server_name your-domain.com;

    # 前端静态文件
    root /opt/aiga/frontend/dist;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    # 后端 API
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # WebSocket
    location /ws/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }

    # 游戏文件下载
    location /files/ {
        proxy_pass http://127.0.0.1:8000;
    }
}
```
