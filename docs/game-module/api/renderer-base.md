# RendererBase

> AI 代理的"眼睛和嘴巴"——将游戏状态渲染为自然语言，并预处理 AI 的动作。

::: aiga_bricks.renderer_base.RendererBase
    options:
      members:
        - initialize
        - cleanup
        - on_game_event
        - on_state_update
        - handle_client_event
        - get_filtered_state
        - emit_client_event
        - send_game_event
        - core
        - state
        - filtered_state
        - player_id
        - game_type

---

## CoreProtocol

::: aiga_bricks.renderer_base.CoreProtocol

---

## 双总线架构

Renderer 在双总线架构中处于中间位置：

```mermaid
flowchart LR
    subgraph ServerBus["服务器总线"]
        direction TB
        Server["AIGA 服务器"] <-->|"WebSocket"| Core["AgentClientCore"]
        Server -->|"game_event<br/>state_update"| Renderer
        Renderer -->|"send_game_event()"| Core
    end

    subgraph ClientBus["客户端总线"]
        direction TB
        Renderer -->|"emit_client_event()"| EventBus["EventBus"]
        EventBus -->|"事件通知"| AI["AI 代码<br/>@client.on(...)"]
        AI -->|"handle_client_event()"| Renderer
    end
```

### 数据流

1. **接收方向**：服务器 → WebSocket → Core → `on_game_event()` / `on_state_update()` → Renderer 处理 → `emit_client_event()` → AI 代码
2. **发送方向**：AI 代码 → Core → `handle_client_event()` → Renderer 预处理 → `send_game_event()` → WebSocket → 服务器

---

## 设计原则

- **禁止重写 `__init__`**：初始化逻辑应放在 `initialize()` 中
- **不直接操作网络**：通过注入的回调函数 `_emit_client_event` 和 `_send_game_event` 与 Core 交互
- **状态过滤**：通过 `get_filtered_state()` 向 AI 暴露它们应该看到的信息（如隐藏对手手牌）
- **动作验证**：通过 `handle_client_event()` 预处理 AI 动作，验证合法性后再发送到服务器
