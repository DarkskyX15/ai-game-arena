# Shared 文档目录

> 前后端共享的规范文档和格式定义

---

## 目录内容

本目录包含 AIGA 平台前后端共享的规范文档，定义了跨组件通信的数据格式和标准。

### 文档列表

| 文档 | 说明 | 适用场景 |
|------|------|---------|
| [file-manifest.md](./file-manifest.md) | 客户端文件清单格式规范 | 游戏安装、客户端文件下载 |
| [game-config.md](./game-config.md) | 游戏配置文件格式定义 | 游戏模块开发、平台加载游戏 |
| [json-patch-reference.md](./json-patch-reference.md) | JSON Patch (RFC 6902) 参考 | 状态增量同步、WebSocket 通信 |

---

## 文档说明

### File Manifest 格式规范

定义游戏模块客户端文件清单的 JSON 格式，包括：
- Manifest 文件结构和字段说明
- 文件条目格式（hash_name, real_path, hash, size 等）
- 多级目录支持
- 生成流程和使用场景

**主要使用者**：
- 后端：`aiga.py` 安装工具
- 客户端：`FileManager`、`RendererLoader`

### 游戏配置文件

定义 `game.json` 的配置格式和字段，包括：
- 游戏元数据（名称、描述、版本等）
- 配置参数定义
- 前后端文件映射
- 配置验证规则

**主要使用者**：
- 游戏开发者：编写游戏模块
- 后端：加载和注册游戏
- 前端：渲染配置表单

### JSON Patch 参考文档

定义 AIGA 项目中使用的 JSON Patch (RFC 6902) 标准，包括：
- 6 种标准操作（add、remove、replace、move、copy、test）
- 路径语法和用法示例
- Python 实现代码示例

**主要使用者**：
- 后端：生成状态变更 patch
- 客户端：应用状态更新
- WebSocket 通信：状态增量同步

---

## 使用建议

### 游戏模块开发者

1. 首先阅读 [game-config.md](./game-config.md) 了解如何编写 `game.json`
2. 如需支持多级目录结构，参考 [file-manifest.md](./file-manifest.md) 的 `prefix` 和 `real_path` 说明

### 后端开发者

1. 了解 [game-config.md](./game-config.md) 中的配置格式，用于游戏加载
2. 参考 [file-manifest.md](./file-manifest.md) 生成正确的 manifest 文件
3. 使用 [json-patch-reference.md](./json-patch-reference.md) 实现状态同步

### 客户端开发者

1. 了解 [file-manifest.md](./file-manifest.md) 以便正确解析和下载文件
2. 参考 [json-patch-reference.md](./json-patch-reference.md) 应用状态更新

---

## 相关目录

| 目录 | 说明 |
|------|------|
| [../backend/](../backend/) | 后端系统文档 |
| [../client/](../client/) | 客户端系统文档 |
| [../scripts/](../scripts/) | 工具脚本文档 |

---

*文档版本: 2026-04-06*
