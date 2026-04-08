# create_first_admin.py - 创建首个管理员脚本

> 用于系统首次部署时创建第一个管理员账号

---

## 概述

`create_first_admin.py` 是 AIGA 平台的初始化脚本，用于在系统首次部署时创建第一个管理员用户。该脚本通过环境变量配置管理员信息，支持自动数据库初始化和随机密码生成。

## 功能特性

- **自动数据库初始化** - 数据库不存在时自动创建
- **环境变量配置** - 通过环境变量自定义管理员信息
- **随机密码生成** - 未设置密码时自动生成安全随机密码
- **重复执行保护** - 检测到已有管理员时自动退出
- **凭证保存** - 随机生成的密码自动保存到文件

---

## 使用方法

### 基本用法

```bash
cd backend
python scripts/create_first_admin.py
```

### 使用环境变量

```bash
cd backend
export ADMIN_USERNAME=myadmin
export ADMIN_EMAIL=admin@mydomain.com
export ADMIN_PASSWORD=SecurePass123
python scripts/create_first_admin.py
```

---

## 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `ADMIN_USERNAME` | 管理员用户名 | `admin` |
| `ADMIN_EMAIL` | 管理员邮箱 | `admin@example.com` |
| `ADMIN_PASSWORD` | 管理员密码 | 随机生成（22字符） |
| `DATABASE_PATH` | 数据库文件路径 | `data/buckshot.db` |

### 环境变量示例

```bash
# 自定义管理员信息
export ADMIN_USERNAME=superadmin
export ADMIN_EMAIL=admin@company.com
export ADMIN_PASSWORD=MySecurePassword123

# 自定义数据库路径
export DATABASE_PATH=/var/lib/aiga/database.db

python scripts/create_first_admin.py
```

---

## 执行流程

```
┌─────────────────┐
│   脚本启动      │
└────────┬────────┘
         ▼
┌─────────────────┐
│ 读取环境变量    │ ← 获取用户名/邮箱/密码/数据库路径
└────────┬────────┘
         ▼
┌─────────────────┐
│ 检查数据库存在  │
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌───────┐  ┌──────────┐
│不存在 │  │ 存在     │
└───┬───┘  └────┬─────┘
    ▼           │
┌──────────┐    │
│初始化数据库│   │
└────┬─────┘    │
     └─────────┘
         ▼
┌─────────────────┐
│ 检查已有管理员  │ ← 查询 users 表 role='admin'
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌───────┐  ┌──────────┐
│ 存在  │  │ 不存在   │
└───┬───┘  └────┬─────┘
    ▼           ▼
┌──────────┐  ┌──────────────┐
│ 退出提示 │  │ 检查用户名   │ ← 检查 username/email 是否已存在
└──────────┘  └──────┬───────┘
                     │
                ┌────┴────┐
                ▼         ▼
           ┌───────┐  ┌──────────┐
           │ 存在  │  │ 不存在   │
           └───┬───┘  └────┬─────┘
               ▼           ▼
          ┌────────┐  ┌──────────────┐
          │报错退出│  │ 生成密码哈希 │ ← bcrypt + SHA-256 预哈希
          └────────┘  └──────┬───────┘
                             ▼
                      ┌──────────────┐
                      │ 创建管理员   │ ← 插入 users 表
                      └──────┬───────┘
                             ▼
                      ┌──────────────┐
                      │ 输出凭证信息 │
                      └──────┬───────┘
                             ▼
                      ┌──────────────┐
                      │ 保存到文件   │ ← 仅随机密码时
                      └──────────────┘
```

---

## 密码处理

### 哈希算法

脚本使用 **bcrypt** 进行密码哈希，并采用 **SHA-256 预哈希** 处理长密码：

```python
def hash_password(password: str) -> str:
    password_bytes = password.encode('utf-8')
    
    # 如果密码超过72字节，使用 SHA-256 预哈希
    if len(password_bytes) > 72:
        password_bytes = hashlib.sha256(password_bytes).digest()
    
    salt = bcrypt.gensalt(rounds=12)
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode('utf-8')
```

### 预哈希原因

1. **bcrypt 72字节限制** - bcrypt 只处理前72字节，超长密码会被截断
2. **防止前缀碰撞** - 避免 `password123` 和 `password456` 产生相同哈希
3. **安全增强** - SHA-256 将任意长度密码压缩为固定长度

### 随机密码生成

未设置 `ADMIN_PASSWORD` 时，脚本生成 22 字符的 URL 安全随机字符串：

```python
password = secrets.token_urlsafe(16)[:22]
```

---

## 输出示例

### 首次执行（随机密码）

```
==================================================
AI Game Arena - 创建首个管理员用户
==================================================

📁 数据库路径: data/buckshot.db
⚠️  未设置 ADMIN_PASSWORD 环境变量，已生成随机密码
✅ 首个管理员用户创建成功！
   用户名: admin
   邮箱: admin@example.com
   密码: x9Kp2mNqRtUvWxYzAbCdE
   用户ID: 550e8400-e29b-41d4-a716-446655440000

⚠️  请立即登录并修改默认密码！

📝 凭证已保存到: admin_credentials.txt
   请妥善保管并删除该文件！
```

### 首次执行（指定密码）

```
==================================================
AI Game Arena - 创建首个管理员用户
==================================================

📁 数据库路径: data/buckshot.db
✅ 首个管理员用户创建成功！
   用户名: superadmin
   邮箱: admin@company.com
   密码: MySecurePassword123
   用户ID: 550e8400-e29b-41d4-a716-446655440000

⚠️  请立即登录并修改默认密码！
```

### 重复执行

```
==================================================
AI Game Arena - 创建首个管理员用户
==================================================

📁 数据库路径: data/buckshot.db
⚠️  系统中已存在 1 个管理员用户
   如需创建新的管理员，请使用前端管理后台或 API
```

### 用户名已存在

```
==================================================
AI Game Arena - 创建首个管理员用户
==================================================

📁 数据库路径: data/buckshot.db
❌ 用户名 'admin' 或邮箱 'admin@example.com' 已存在
   请修改 ADMIN_USERNAME 或 ADMIN_EMAIL 环境变量
```

---

## 凭证文件

随机生成密码时，脚本会创建 `admin_credentials.txt` 文件：

```
Username: admin
Email: admin@example.com
Password: x9Kp2mNqRtUvWxYzAbCdE
UserID: 550e8400-e29b-41d4-a716-446655440000
Created: 2026-04-06T10:30:00+00:00
```

⚠️ **安全提示**：
- 该文件包含明文密码，请妥善保管
- 登录系统后应立即删除该文件
- 建议首次登录后立即修改密码

---

## 数据库操作

### 检查管理员存在

```sql
SELECT COUNT(*) FROM users WHERE role = 'admin'
```

### 检查用户名/邮箱

```sql
SELECT user_id FROM users WHERE username = ? OR email = ?
```

### 创建管理员

```sql
INSERT INTO users (user_id, username, email, hashed_password, role, is_active, created_at, updated_at)
VALUES (?, ?, ?, ?, 'admin', 1, ?, ?)
```

---

## 安全考虑

1. **单管理员限制** - 脚本只创建首个管理员，后续管理员需通过管理后台创建
2. **密码复杂度** - 随机密码使用 URL-safe base64，包含大小写字母、数字和特殊字符
3. **重复保护** - 检查用户名和邮箱唯一性，防止重复创建
4. **凭证保存** - 仅在随机生成密码时保存凭证文件
5. **权限要求** - 需要对数据库文件和目录有写权限

---

## 故障排查

| 问题 | 原因 | 解决方案 |
|------|------|---------|
| 数据库初始化失败 | 权限不足或路径错误 | 检查 `DATABASE_PATH` 和目录权限 |
| 用户名已存在 | 之前执行过脚本 | 使用不同的 `ADMIN_USERNAME` |
| 无法创建用户 | 数据库连接问题 | 检查数据库文件是否被占用 |
| 密码未保存 | 手动设置了密码 | 只有随机密码才会保存到文件 |

---

## 相关文档

- [authentication.md](../backend/systems/authentication.md) - 认证授权系统
- [DATABASE_PLAN.md](../backend/DATABASE_PLAN.md) - 数据库设计文档

---

*文档版本: 2026-04-06*
