# 游戏与用户管理

> 日常运维操作：游戏安装/卸载、管理员创建、用户管理。

---

## 创建管理员

系统首次部署时创建第一个管理员：

```bash
cd /opt/aiga/backend
source .venv/bin/activate

# 交互式创建
aiga new-admin

# 或通过环境变量
ADMIN_USERNAME=admin \
ADMIN_EMAIL=admin@example.com \
ADMIN_PASSWORD=SecurePass123 \
aiga new-admin
```

| 环境变量 | 说明 | 默认值 |
|---------|------|--------|
| `ADMIN_USERNAME` | 管理员用户名 | `admin` |
| `ADMIN_EMAIL` | 管理员邮箱 | `admin@example.com` |
| `ADMIN_PASSWORD` | 管理员密码 | 随机生成 |
| `DATABASE_PATH` | 数据库路径 | `data/buckshot.db` |

---

## 安装游戏模块

```bash
# 进入游戏模块目录
cd /opt/aiga/build-module/guess-number

# 安装
aiga install .

# 详细输出
aiga install . -v
```

安装流程会自动完成：
1. 验证 `game.json` 配置
2. 复制后端代码到 `app/games/{module}/`
3. 计算客户端文件哈希并复制到 `static/files/`
4. 生成文件清单 `static/manifest/{game_type}.json`
5. 更新注册表 `games.json`

---

## 卸载游戏模块

```bash
aiga uninstall guess-number
```

注意：卸载会删除该游戏的所有进行中会话。执行前确认没有活跃房间。

---

## 列出已安装游戏

```bash
aiga list

# 输出示例:
# Type              Name              Version    Module
# -----------------------------------------------------------------
# guess-number      猜数字 Pro Plus    1.0.12     guess_number
```

---

## 更新游戏模块

```bash
# 1. 卸载旧版本
aiga uninstall my-game

# 2. 安装新版本
cd /opt/aiga/build-module/my-game
aiga install .
```

---

## 用户管理

用户管理通过前端管理后台 (`/admin/users`) 或后端 API：

```bash
# 列出用户（需管理员 JWT Token）
TOKEN="your-admin-jwt-token"
curl -H "Authorization: Bearer $TOKEN" \
    http://localhost:8000/api/v1/admin/users
```

API 端点详见 [平台开发 → 后端系统文档](../platform/backend/systems/rest-api.md)。

---

## 数据库备份

SQLite 数据库为单文件，直接复制即可：

```bash
cp /opt/aiga/backend/data/buckshot.db /backup/aiga-$(date +%Y%m%d).db
```

建议定时备份（crontab）：

```bash
# 每天凌晨 3 点备份
0 3 * * * cp /opt/aiga/backend/data/buckshot.db /backup/aiga-$(date +\%Y\%m\%d).db
```

---

## 日志查看

```bash
# systemd 服务日志
sudo journalctl -u aiga-backend -f

# 或直接查看 uvicorn 输出
# 配置 uvicorn --log-file /var/log/aiga/backend.log
```
