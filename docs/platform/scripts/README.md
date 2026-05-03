# 后端管理工具文档

> AIGA 管理工具和实用脚本集合，集成于 `aiga_bricks` 包中

---

## 概述

AIGA 的管理工具已整合到 `aiga_bricks` 包中，通过统一的 CLI 入口 `aiga` 命令提供所有管理功能。旧版 `backend/scripts/` 目录下的独立脚本已迁移至此。

## CLI 工具

所有管理命令通过 `aiga_bricks` 包提供的 `aiga` 命令执行：

```bash
# 通过 aiga_bricks 包直接运行
python -m aiga_bricks.cli <command> [options]

# 或通过已安装的 aiga 命令
aiga <command> [options]
```

## 命令列表

| 命令 | 功能 | 使用场景 |
|------|------|---------|
| `aiga install` | 安装游戏模块 | 安装游戏模块到后端系统 |
| `aiga uninstall` | 卸载游戏模块 | 从系统移除已安装游戏 |
| `aiga list` | 列出已安装游戏 | 查看所有已安装游戏 |
| `aiga run` | 启动 DevServer | 开发环境运行游戏调试服务器 |
| `aiga create-module` | 创建游戏模块模板 | 快速生成游戏模块脚手架 |
| `aiga create-vue` | 创建 Vue 前端模板 | 快速生成 Visualizer 项目 |
| `aiga new-admin` | 创建管理员账号 | 系统首次部署创建管理员 |

## 详细说明

| 脚本 | 功能 | 使用场景 |
|------|------|---------|
| [CLI 工具详情](../../game-module/cli/README.md) | 游戏模块管理工具 | 安装/卸载/列出游戏模块 |
| [`create-first-admin.md`](./create-first-admin.md) | 创建首个管理员 | 系统首次部署时创建管理员账号 |

## 环境要求

- Python 3.9+
- `aiga-bricks` 包已安装 (`pip install aiga-bricks`)

---

*文档版本: 2026-04-25*
