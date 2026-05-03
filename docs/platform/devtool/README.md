# DevTool 开发调试工具

> 游戏模块开发调试工具 — 在一个界面中同时调试 Visualizer、Renderer、Server Logic。

---

## 概述

DevTool 是 `aiga-bricks` 内置的开发调试系统，由两部分组成：

| 组件 | 位置 | 技术 |
|------|------|------|
| **DevServer** | `aiga_bricks/devtools/server.py` | FastAPI + WebSocket |
| **DevTool 前端** | `frontend-devtool/` | Vue 3 + Pinia + CodeMirror |

通过 `aiga run` 一键启动，无需完整部署 AIGA 后端即可调试游戏模块。

---

## 架构

```mermaid
flowchart TD
    CLI["aiga run <game_path>"] --> DevServer

    subgraph DevServer["DevServer (FastAPI)"]
        Static["/files/*<br/>静态文件服务"]
        WS["/ws/<br/>WebSocket 端点"]
        Loader["Game Module Loader<br/>动态加载 server.py + renderer/"]
    end

    subgraph Frontend["DevTool 前端 (Vue 3)"]
        State["State Inspector<br/>状态查看器"]
        Events["Event Inspector<br/>事件追踪"]
        Log["Log Viewer<br/>日志输出"]
        Vis["Visualizer View<br/>Visualizer 预览"]
        Render["Renderer View<br/>自然语言输出"]
    end

    CLI --> DevServer
    DevServer --> Loader
    WS <-->|"WebSocket"| Frontend
    Frontend --> State
    Frontend --> Events
    Frontend --> Log
```

---

## 快速使用

```bash
# 在游戏模块目录下启动
cd build-module/guess-number
aiga run .

# 打开浏览器访问调试界面
# http://localhost:8715
```

---

## 前端界面布局

DevTool 采用双面板布局：

```
┌────────────────────────────┬──────────────────────┐
│       左侧面板              │      右侧面板         │
│  (RendererView 或          │   (StateInspector    │
│   VisualizerView 切换)     │    + EventInspector  │
│                            │    + LogViewer)      │
│  主内容区域，占 2/3         │   辅助区域，占 1/3    │
└────────────────────────────┴──────────────────────┘
```

| 面板 | 功能 |
|------|------|
| **RendererView** | 显示 Renderer 输出的自然语言文本 |
| **VisualizerView** | 嵌入 Visualizer 可视化组件 |
| **StateInspector** | 实时查看完整/过滤后的游戏状态 JSON |
| **EventInspector** | 追踪所有 game_event 的收发记录 |
| **LogViewer** | 查看 Server / Renderer 的结构化日志 |

---

## WebSocket 协议

DevServer 与 DevTool 前端通过自定义协议通信：

| 消息类型 | 方向 | 说明 |
|---------|------|------|
| `state_update` | Server → Frontend | 全量/过滤后状态 |
| `game_event` | 双向 | 游戏事件追踪 |
| `log` | Server → Frontend | 结构化日志消息 |
| `client_event` | Frontend → Server | 模拟客户端发送事件 |
| `marker_update` | Server → Frontend | 调试标记更新 |

---

## 调试标记 (Markers)

通过 `aiga_bricks.utils.markers` 装饰器注册调试元数据：

```python
from aiga_bricks.utils.markers import (
    mark_event_descriptor,
    mark_server_descriptor,
    mark_renderer_descriptor,
)

# 注册事件描述模板
mark_event_descriptor({
    "round_started": ["Round", "$round_number", ":", "$first_player"],
    "guess_result":  ["Guess Result:", "$player_id", "$result"],
})

# 注册状态字段描述
mark_server_descriptor([
    ("round",        "当前回合"),
    ("status",       "游戏状态"),
])
```

DevTool 前端利用这些标记格式化显示状态和事件数据。

---

## 源文件索引

| 文件 | 说明 |
|------|------|
| `aiga_bricks/devtools/server.py` | FastAPI DevServer |
| `aiga_bricks/devtools/renderer_runner.py` | Renderer 进程管理 |
| `aiga_bricks/devtools/server_runner.py` | Server Logic 进程管理 |
| `aiga_bricks/devtools/websocket_handler.py` | WebSocket 协议处理 |
| `aiga_bricks/utils/markers.py` | 调试标记装饰器 |
| `frontend-devtool/src/` | DevTool 前端源码 |
