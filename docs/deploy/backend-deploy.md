# 后端部署

> uvicorn 生产部署 + systemd 服务 + Nginx 反向代理。

---

## uvicorn 启动

```bash
cd /opt/aiga/backend
source .venv/bin/activate

# 基本启动
uvicorn main:app --host 0.0.0.0 --port 8000

# 生产参数（推荐）
uvicorn main:app \
    --host 0.0.0.0 \
    --port 8000 \
    --workers 4 \
    --log-level info
```

| 参数 | 说明 | 推荐值 |
|------|------|--------|
| `--host` | 监听地址 | `0.0.0.0` |
| `--port` | 监听端口 | `8000` |
| `--workers` | 工作进程数 | CPU 核数 × 2 |
| `--log-level` | 日志级别 | `info` |

---

## systemd 服务

创建 `/etc/systemd/system/aiga-backend.service`：

```ini
[Unit]
Description=AIGA Backend Service
After=network.target

[Service]
Type=simple
User=www-data
Group=www-data
WorkingDirectory=/opt/aiga/backend
Environment=PATH=/opt/aiga/backend/.venv/bin
ExecStart=/opt/aiga/backend/.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000 --workers 4
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

### 启用服务

```bash
sudo systemctl daemon-reload
sudo systemctl enable aiga-backend
sudo systemctl start aiga-backend

# 查看状态
sudo systemctl status aiga-backend

# 查看日志
sudo journalctl -u aiga-backend -f
```

---

## Nginx 反向代理

创建 `/etc/nginx/sites-available/aiga`：

```nginx
server {
    listen 80;
    server_name your-domain.com;

    # 上传大小限制
    client_max_body_size 10M;

    # 前端静态文件
    root /opt/aiga/frontend/dist;
    index index.html;

    # SPA 路由回退
    location / {
        try_files $uri $uri/ /index.html;
    }

    # 后端 API
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # WebSocket 代理
    location /ws/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_read_timeout 86400;
    }

    # 游戏文件服务
    location /files/ {
        proxy_pass http://127.0.0.1:8000;
    }
}
```

启用站点：

```bash
sudo ln -s /etc/nginx/sites-available/aiga /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

---

## HTTPS（Let's Encrypt）

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

---

## Docker 部署（可选）

```dockerfile
FROM python:3.12-slim

WORKDIR /app

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ .
COPY python-package/aiga-bricks /tmp/aiga-bricks
RUN pip install /tmp/aiga-bricks && rm -rf /tmp/aiga-bricks

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

构建和运行：

```bash
docker build -t aiga-backend .
docker run -d -p 8000:8000 \
    -v /opt/aiga/backend/data:/app/data \
    -e JWT_SECRET_KEY=your-secret \
    aiga-backend
```
