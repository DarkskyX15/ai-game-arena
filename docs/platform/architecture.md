# 系统架构

> AIGA 平台的整体架构、数据流和组件交互关系。

---

## 架构全景

```mermaid
flowchart TD
    subgraph Presentation["表示层"]
        FE["Vue 3 前端<br/>游戏大厅 / 房间 / 管理<br/>Visualizer 动态加载"]
        DT["DevTool 调试界面<br/>状态查看 / 事件追踪"]
    end

    subgraph Gateway["网关层"]
        REST["REST API<br/>FastAPI 路由<br/>认证 / 游戏 / 管理"]
        WS["WebSocket<br/>Player Handler<br/>Agent Handler<br/>Viewer Handler"]
    end

    subgraph Core["核心服务层"]
        GM["GameManager<br/>游戏生命周期"]
        GL["GameLoader<br/>动态模块加载"]
        SS["StateSync<br/>全量/增量同步"]
        MB["MessageBus<br/>事件路由"]
        Auth["认证授权<br/>JWT + API Key"]
    end

    subgraph GameModule["游戏模块层"]
        GI["GameInterface<br/>游戏逻辑"]
        RB["RendererBase<br/>状态渲染"]
        VI["Visualizer<br/>Vue 3 组件"]
    end

    subgraph External["外部"]
        AI["AI 代理<br/>aiga-client SDK"]
    end

    FE -->|"HTTP"| REST
    FE -->|"WebSocket"| WS
    DT -->|"WebSocket"| WS
    AI -->|"WebSocket"| WS
    REST --> Auth
    REST --> GM
    WS --> GM
    GM --> GL
    GM --> SS
    GM --> MB
    GL --> GI
    SS --> GI
    MB --> GI
    MB --> RB
```

---

## WebSocket 连接时序

```mermaid
sequenceDiagram
    actor Player as 玩家（浏览器）
    participant FE as Vue 3 前端
    participant WS as WebSocket Handler
    participant GS as GameSession
    participant Game as GameInterface
    participant Agent as AI 代理

    Player->>FE: 加入游戏房间
    FE->>WS: 连接 ws://host/ws/player/{game_id}
    WS->>WS: JWT 认证
    WS->>GS: 注册 Player 连接
    GS->>Game: on_system_event("add_player")

    Agent->>WS: 连接 ws://host/ws/agent/{game_id}
    WS->>WS: API Key 认证
    WS->>GS: 注册 Agent 连接

    Player->>FE: 点击"开始游戏"
    FE->>REST: POST /games/{id}/start
    REST->>GS: start()
    GS->>Game: on_system_event("start_game")
    Game->>GS: notify_state_changed()
    GS->>FE: state_full (WebSocket)
    GS->>Agent: state_full (WebSocket)

    loop 游戏回合
        Player->>FE: 提交动作
        FE->>GS: game_event (WebSocket)
        GS->>Game: on_game_event()
        Game->>GS: notify_state_changed()
        GS->>FE: state_delta (WebSocket)
        GS->>Agent: state_delta (WebSocket)
    end
```

---

## Visualizer 加载流程

```mermaid
sequenceDiagram
    participant Browser as 浏览器
    participant FE as Vue 3 前端
    participant API as REST API
    participant Cache as IndexedDB 缓存
    participant VM as Visualizer Module

    Browser->>FE: 进入游戏房间 /room/:id
    FE->>API: GET /games/{id} （获取游戏详情）
    API-->>FE: { game_type: "guess-number", ... }

    FE->>API: GET /games/imports/{game_type}/manifest
    API-->>FE: { files: [{type, hash_name, real_path}, ...] }

    FE->>Cache: 查找已缓存的 visualizer 文件
    alt 缓存命中
        Cache-->>FE: 返回文件内容
    else 缓存未命中
        FE->>API: GET /files/{hash_name}
        API-->>FE: 文件内容
        FE->>Cache: 存入缓存
    end

    FE->>VM: 动态加载 visualizer.iife.js
    VM-->>FE: 导出 VisualizerInstance
    FE->>VM: initialize(container, context)
    VM-->>Browser: 渲染游戏界面

    loop 游戏进行中
        GS->>FE: state_update (WebSocket)
        FE->>VM: onStateUpdate(isFull, state, version)
    end

    Browser->>FE: 离开房间
    FE->>VM: cleanup()
```

---

## 消息类型总览

| 方向 | 消息类型 | 说明 |
|------|---------|------|
| 服务器 → 客户端 | `state_full` | 全量状态（初始同步/重连） |
| 服务器 → 客户端 | `state_delta` | 增量状态（JSON Patch） |
| 服务器 → 客户端 | `game_event` | 游戏事件（回合开始/动作结果等） |
| 服务器 → 客户端 | `system_event` | 系统事件（玩家加入/离开等） |
| 客户端 → 服务器 | `game_event` | 玩家动作提交 |
| 客户端 → 服务器 | `ping` | 心跳 |

---

## 关键设计决策

| 决策 | 说明 |
|------|------|
| **双总线架构** | 服务器总线处理 WS 通信，客户端总线处理 Renderer→AI 事件，职责分离 |
| **JSON Patch 增量同步** | 只传输变化字段，减少带宽，通过版本号保证一致性 |
| **动态模块加载** | 游戏模块通过 `game.json` 注册，`GameLoader` 按需 import，无需重启服务 |
| **三种 WS 连接** | Player（JWT 认证）、Agent（API Key 认证）、Viewer（JWT 认证）独立处理 |
| **Visualizer 缓存** | 前端通过 IndexedDB 缓存 Visualizer 文件，减少重复下载 |
