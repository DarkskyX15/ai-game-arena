# 常见问题排查

> 部署和运行中的常见问题与解决方案。

---

## 后端启动失败

### 问题：`JWT_SECRET_KEY` 未配置

```
pydantic_core.ValidationError: JWT_SECRET_KEY field required
```

**解决**：编辑 `backend/.env`，设置一个强随机字符串：

```bash
openssl rand -hex 32
# 将输出粘贴为 JWT_SECRET_KEY 的值
```

### 问题：端口被占用

```
ERROR: [Errno 98] address already in use
```

**解决**：

```bash
# 查找占用进程
sudo lsof -i :8000
# 或
sudo ss -tlnp | grep 8000

# 结束后重启
sudo kill <PID>
```

### 问题：数据库文件权限

```
sqlite3.OperationalError: unable to open database file
```

**解决**：确保 backend 进程对数据库文件及其目录有读写权限：

```bash
sudo chown -R www-data:www-data /opt/aiga/backend/data
```

---

## WebSocket 连接失败

### 问题：Nginx 未配置 WebSocket 代理

浏览器控制台报 `WebSocket connection failed`。

**解决**：确认 Nginx 配置中包含 WebSocket 升级头：

```nginx
location /ws/ {
    proxy_pass http://127.0.0.1:8000;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
}
```

### 问题：CORS 配置

浏览器报跨域错误。

**解决**：在 `backend/.env` 中设置：

```env
CORS_ORIGINS=https://your-domain.com
```

---

## 前端页面空白

### 问题：SPA 路由未回退

访问 `/login` 等嵌套路由时 Nginx 返回 404。

**解决**：确认 Nginx 配置中 `try_files`：

```nginx
location / {
    try_files $uri $uri/ /index.html;
}
```

### 问题：API 请求 404

前端能加载但数据请求失败。

**解决**：检查 Nginx 是否正确代理 `/api/` 到后端：

```bash
curl http://localhost/api/v1/health
```

---

## 游戏模块安装失败

### 问题：`game.json` 格式错误

```
JSONDecodeError: Expecting property name enclosed in double quotes
```

**解决**：用 JSON 校验工具检查 `game.json` 格式，确保所有 key 和字符串值用双引号。

### 问题：后端文件路径不匹配

```
FileNotFoundError: backend file not found: game.py
```

**解决**：检查 `game.json` 中 `files.backend` 列表的文件路径是否与实际文件一致。

---

## 性能问题

### 问题：SQLite 并发瓶颈

高并发下出现 `database is locked`。

**解决**：
- SQLite 适合中小规模部署（< 50 并发写入）
- 如需更高并发，可考虑迁移到 PostgreSQL
- 临时缓解：减少 uvicorn workers 数量

### 问题：前端加载慢

**解决**：
- 启用 Nginx gzip 压缩
- 配置静态资源缓存头
- 使用 CDN 托管 Visualizer 文件

```nginx
location ~* \.(js|css|png|jpg|woff2)$ {
    expires 30d;
    add_header Cache-Control "public, immutable";
}
```

---

## 如何报告问题

1. 查看后端日志：`sudo journalctl -u aiga-backend -n 100`
2. 检查 Nginx 日志：`sudo tail -f /var/log/nginx/error.log`
3. 包含完整的错误信息和复现步骤
