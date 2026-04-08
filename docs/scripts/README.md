# 后端脚本文档

> 后端管理工具和实用脚本集合

---

## 概述

`backend/scripts/` 目录包含用于系统管理、游戏模块安装和维护的实用脚本。这些脚本通常在命令行中直接运行，用于执行特定的管理任务。

## 脚本列表

| 脚本 | 功能 | 使用场景 |
|------|------|---------|
| [`aiga.py`](./aiga.md) | 游戏模块安装工具 | 安装游戏模块到后端系统 |
| [`create_first_admin.py`](./create-first-admin.md) | 创建首个管理员 | 系统首次部署时创建管理员账号 |

## 使用方式

所有脚本都位于 `backend/scripts/` 目录下，使用方法如下：

```bash
cd backend
python scripts/<script_name>.py [参数]
```

## 环境要求

- Python 3.8+
- 后端依赖已安装 (`pip install -r requirements.txt`)
- 部分脚本需要数据库连接

---

*文档版本: 2026-04-06*
