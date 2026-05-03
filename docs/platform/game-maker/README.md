# Game-Maker

> LLM 驱动的 Agent Pipeline，将游戏概念自动转化为完整的 AIGA 游戏模块代码。

---

## 概述

Game-Maker 将 AIGA Cookbook 的 4 阶段 7 步骤 SOP 提炼为自动化的 Agent Pipeline。输入一段游戏概念描述（如"五子棋对战游戏"），自动产出可运行的完整游戏模块。

**当前状态**：核心功能已完成 80%+，包含全部 11 个 Agent、Schema 校验、交叉引用校验、CLI 完整命令和 DevServer 测试集成。

---

## 技术栈

| 组件 | 技术 |
|------|------|
| Agent 编排 | LangGraph (StateGraph + Checkpointer) |
| LLM 调用 | langchain-openai (ChatOpenAI) |
| Schema 校验 | Pydantic |
| CLI | Click |
| 终端美化 | Rich |

---

## Pipeline 架构

```mermaid
flowchart TD
    Input["用户输入：游戏概念"] --> A1

    subgraph Phase1["第一阶段：设计文档"]
        A1["Agent 1.1<br/>GameRuleAgent"] --> A2["Agent 1.2<br/>GameLogicAgent"]
    end

    subgraph Phase2["第二阶段：状态与事件"]
        B1["Agent 2.1<br/>GameStateAgent"] --> B2["Agent 2.2<br/>GameEventsAgent"]
    end

    subgraph Phase3["第三阶段：接口设计"]
        C1["Agent 3.1<br/>ServerDesignAgent"] --> C2["Agent 3.2<br/>RendererAgent"] --> C3["Agent 3.3<br/>VisualizerAgent"]
    end

    subgraph Check["校验"]
        XRef["Cross Reference Check<br/>交叉引用校验"]
    end

    subgraph Phase4["第四阶段：代码生成"]
        D1["Agent 4.1<br/>ServerCodegen"] --> D1F["Format Check"]
        D1F -->|"重试"| D1
        D1F -->|"通过"| D2["Agent 4.2<br/>RendererCodegen"]
        D2 --> D2F["Format Check"]
        D2F -->|"重试"| D2
        D2F -->|"通过"| D3["Agent 4.3<br/>VisualizerCodegen"]
        D3 --> D3F["Format Check"]
        D3F -->|"重试"| D3
        D3F -->|"通过"| D4["Agent 4.4<br/>ConfigCodegen"]
        D4 --> D4F["Format Check"]
        D4F -->|"重试"| D4
        D4F -->|"通过"| Dev["DevServer 测试"]
    end

    Phase1 --> Phase2 --> Phase3 --> Check --> Phase4
    Dev --> Output["产出：完整游戏模块"]
```

每个 Agent 执行后设有 LangGraph `interrupt_before` 断点（共 13 个断点），用户可以 Review / Edit / Approve / Retry / Skip。代码生成阶段每个 Agent 后还有 Format Check 自动校验—通过则继续、失败则重试。

---

## CLI 命令

```bash
# 完整 pipeline
game-maker create "五子棋对战游戏" --output game-modules/gomoku

# 从断点恢复
game-maker resume --thread game-xxx

# 单独运行某个 agent
game-maker run game_rule --concept "双骰子博弈" --output docs/build/
```

---

## 实现状态

| 模块 | 状态 |
|------|------|
| `graph/state.py` — GameState 定义 | ✅ 完成 |
| `graph/pipeline.py` — 17 节点 StateGraph | ✅ 完成 |
| `graph/checkpoint.py` — 断点续跑 | ✅ 完成 |
| `agents/` — 11 个 Agent + 1 个 FormatChecker | ✅ 完成 |
| `schemas/` — 7 个 Pydantic 校验模型 | ✅ 完成 |
| `prompts/templates/` — 11 个 Prompt 模板 | ✅ 完成 |
| `validators/cross_reference.py` — 交叉引用 | ✅ 完成 |
| `cli.py` — 3 个命令 (create/resume/run) | ✅ 完成 |
| DevServer 测试集成 | ✅ 完成 |

---

## 快速开始

```bash
cd game-maker
pip install -e .

# 设置 API Key
export OPENAI_API_KEY="sk-..."

# 运行
game-maker create "猜数字游戏" --output ../build-module/my-guess-game
```

---

## 详细文档

| 文档 | 内容 |
|------|------|
| [pipeline.md](pipeline.md) | StateGraph 定义、State 结构、17 节点流程 |
| [agents.md](agents.md) | 11 个 Agent 的 Prompt 构成和内部流程 |
| [context-management.md](context-management.md) | 上下文依赖映射、Token 预算 |
| [schemas.md](schemas.md) | Schema 校验规范、交叉引用规则 |
