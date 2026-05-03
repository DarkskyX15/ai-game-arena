# 开发服务器

> `aiga run` — 启动本地开发服务器调试游戏模块。

---

## 命令格式

```bash
aiga run <game_path> [options]
```

| 参数 | 说明 | 必需 |
|------|------|------|
| `game_path` | 游戏模块目录路径 | 是 |

| 选项 | 说明 | 默认值 |
|------|------|--------|
| `-p, --port` | 服务器端口 | `8715` |
| `-v, --verbose` | 详细日志输出 | 否 |

---

## 使用示例

```bash
# 在游戏模块根目录运行
aiga run .

# 指定端口
aiga run . -p 9000

# 指定其他目录
aiga run ../my-game-module
```

---

## 功能说明

开发服务器启动后会：

1. **加载游戏模块** — 动态加载 `server.py` 和 `renderer/` 目录
2. **启动 Web 调试界面** — 在 `http://localhost:8715` 提供可视化调试工具
3. **模拟游戏流程** — 支持添加玩家、发送事件、查看状态变化
4. **显示 Renderer 输出** — 实时展示自然语言渲染结果

### 调试界面功能

- **添加 AI 玩家**：自动创建模拟的 AI 连接
- **手动发送事件**：输入 event_type 和 data，模拟玩家操作
- **状态查看器**：实时查看完整游戏状态和过滤后的玩家视图
- **事件日志**：记录所有发送和接收的事件

---

## 工作原理

```mermaid
flowchart TD
    subgraph DevServer["DevServer 开发服务器"]
        Browser["浏览器<br/>调试界面"] <-->|"WebSocket"| API["FastAPI 服务器"]
        API --> Server["server.py<br/>游戏逻辑实现<br/>GameInterface"]
        API --> Renderer["renderer/<br/>状态渲染<br/>RendererBase"]
    end
```
