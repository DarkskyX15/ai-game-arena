# CLI 工具总览

> `aiga` 是 AIGA 平台的统一命令行工具，集成于 `aiga_bricks` 包中。

---

## 安装

```bash
pip install aiga-bricks
```

---

## 命令列表

| 命令 | 功能 | 使用场景 |
|------|------|---------|
| `aiga run` | 启动 DevServer 开发服务器 | 调试游戏模块 |
| `aiga install` | 安装游戏模块到后端 | 将完成的游戏部署到生产环境 |
| `aiga uninstall` | 卸载游戏模块 | 从后端移除游戏 |
| `aiga list` | 列出已安装游戏 | 查看后端有哪些游戏 |
| `aiga create-module` | 创建游戏模块脚手架 | 快速开始新游戏开发 |
| `aiga create-vue` | 创建 Visualizer 项目 | 快速开始前端开发 |
| `aiga new-admin` | 创建管理员账号 | 首次部署系统时使用 |

---

## 使用方式

```bash
# 通过已安装的命令
aiga <command> [options]

# 或通过 Python 模块
python -m aiga_bricks.cli <command> [options]
```

---

## 详细文档

| 命令 | 文档 |
|------|------|
| `aiga run` | [开发服务器](dev-server.md) |
| `aiga install` / `aiga uninstall` | [安装与卸载](install.md) |
| `aiga create-module` / `aiga create-vue` | [脚手架](scaffolding.md) |
