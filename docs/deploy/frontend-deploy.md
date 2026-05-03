# 前端部署

> Vue 3 前端生产构建与部署配置。

---

## 构建生产版本

```bash
cd /opt/aiga/frontend
npm install
npm run build
```

构建产物输出到 `dist/` 目录：

```
dist/
├── index.html
├── assets/
│   ├── index-abc123.js
│   └── index-def456.css
└── ...
```

---

## 部署方式

### 方式一：Nginx 静态托管（推荐）

配合后端 Nginx 配置（见 [backend-deploy.md](backend-deploy.md)），前端静态文件由 Nginx 直接服务：

```nginx
server {
    listen 80;
    server_name your-domain.com;

    root /opt/aiga/frontend/dist;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;  # SPA 路由回退
    }

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        # ... 详见 backend-deploy.md
    }
}
```

### 方式二：独立静态服务器

使用任何静态文件服务器：

```bash
# Python
cd /opt/aiga/frontend/dist
python3 -m http.server 8080

# Node.js (serve)
npx serve dist -l 8080
```

注意：独立部署时需在前端环境变量中配置后端 API 完整 URL。

---

## 前端环境变量

生产环境通过 `.env.production` 配置：

```env
# frontend/.env.production
VITE_API_BASE_URL=/api/v1
VITE_WS_BASE_URL=wss://your-domain.com
```

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `VITE_API_BASE_URL` | 后端 API 基础路径 | `/api/v1` |
| `VITE_WS_BASE_URL` | WebSocket 连接地址 | 无（需配置） |

---

## Docker 部署（可选）

```dockerfile
FROM node:20-alpine AS build
WORKDIR /app
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
```

---

## 验证部署

```bash
# 检查前端可访问
curl -I http://your-domain.com/
# 应返回 200 OK

# 检查 API 代理
curl http://your-domain.com/api/v1/health
# 应返回 {"status":"healthy",...}
```
