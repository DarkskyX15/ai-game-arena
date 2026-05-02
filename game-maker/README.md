# Game-Maker 项目计划

> 将 AIGA Cookbook 提炼为可执行的 Agent Pipeline，自动化游戏模块的设计与代码生成。

---

## 一、核心思路

AIGA 的 `docs/cookbook/` 定义了 4 阶段 7 步骤的 SOP，每步有明确的输入、产出和依赖关系。Game-Maker 将其提炼为 **LLM 驱动的 Agent Pipeline**：

- 每个 Agent 对应一个步骤
- Agent 接收前序产出作为上下文，生成该步骤的文档/代码
- 通过 Schema 校验 + 交叉引用校验确保质量
- 支持 Human-in-the-loop 审阅和断点续跑

```
用户输入 ──→ Agent 1.1 ──→ Agent 1.2 ──→ ... ──→ Agent 4.4 ──→ 完整游戏模块
(游戏概念)   (game_rule)   (game_logic)         (game.json)     (可运行的代码)
```

---

## 二、技术选型

| 项目 | 选择 | 理由 |
|------|------|------|
| **Agent 框架** | LangGraph | 声明式 StateGraph 编排、内置 Checkpointer 断点续跑、`interrupt_before` 人机交互 |
| **LLM 调用** | langchain-openai (ChatOpenAI) | 统一接口、支持 `base_url` 替换兼容其他 API、内置重试 |
| **Schema 校验** | Pydantic | 定义结构化模型 + 校验逻辑 |
| **CLI** | Click | 轻量命令行框架 |
| **输出美化** | Rich | 终端彩色输出、进度显示 |
| **DevServer 测试** | aiga-bricks (本地) | 可选的运行时验证 |

### 依赖项

```toml
dependencies = [
    "langchain-core>=0.3",
    "langchain-openai>=0.2",
    "langgraph>=0.2",
    "pydantic>=2.0",
    "rich>=13.0",
    "click>=8.0",
]
# 可选依赖
[project.optional-dependencies]
dev = ["aiga-bricks"]  # DevServer 测试
```

---

## 三、项目结构

```
game-maker/
├── README.md                           # 本文件 - 项目计划总览
├── docs/                               # 详细设计文档
│   ├── pipeline.md                     # Pipeline 架构与流程
│   ├── agents.md                       # Agent 设计与 Prompt 策略
│   ├── context-management.md           # 上下文管理与 Token 预算
│   └── schemas.md                      # Schema 校验规范
│
├── game_maker/                         # 主包 (待实现)
│   ├── __init__.py
│   ├── cli.py                          # CLI 入口 (Click)
│   ├── config.py                       # 全局配置 (LLM 参数、路径等)
│   │
│   ├── graph/                          # LangGraph 流水线
│   │   ├── __init__.py
│   │   ├── state.py                    # GameState TypedDict
│   │   ├── pipeline.py                 # StateGraph 定义与编译
│   │   └── nodes.py                    # 节点函数注册
│   │
│   ├── agents/                         # 各阶段 Agent
│   │   ├── __init__.py
│   │   ├── base.py                     # BaseAgent 抽象基类
│   │   ├── game_rule_agent.py          # 1.1 → game_rule.md
│   │   ├── game_logic_agent.py         # 1.2 → game_logic.md
│   │   ├── game_state_agent.py         # 2.1 → game_state.md
│   │   ├── game_events_agent.py        # 2.2 → game_events.md
│   │   ├── server_design_agent.py      # 3.1 → server.md
│   │   ├── renderer_agent.py           # 3.2 → renderer.md
│   │   ├── visualizer_agent.py         # 3.3 → visualizer.md
│   │   ├── server_codegen.py           # 4.1 → game.py, state.py, types.py, __init__.py
│   │   ├── renderer_codegen.py         # 4.2 → renderer/__init__.py, renderer.py
│   │   ├── visualizer_codegen.py       # 4.3 → visualizer 项目文件
│   │   └── config_codegen.py           # 4.4 → game.json
│   │
│   ├── prompts/                        # Prompt 模板
│   │   ├── __init__.py
│   │   ├── loader.py                   # 加载 markdown → ChatPromptTemplate
│   │   └── templates/                 # Markdown 模板文件
│   │       ├── game_rule.md
│   │       ├── game_logic.md
│   │       ├── game_state.md
│   │       ├── game_events.md
│   │       ├── server_design.md
│   │       ├── renderer_design.md
│   │       ├── visualizer_design.md
│   │       └── code_gen/
│   │           ├── server_py.md
│   │           ├── renderer_py.md
│   │           └── visualizer_ts.md
│   │
│   ├── schemas/                        # Pydantic 校验模型
│   │   ├── __init__.py
│   │   ├── game_rule.py
│   │   ├── game_logic.py
│   │   ├── game_state.py
│   │   ├── game_events.py
│   │   ├── server_design.py
│   │   ├── renderer_design.py
│   │   └── visualizer_design.py
│   │
│   ├── validators/                     # 交叉引用校验
│   │   ├── __init__.py
│   │   └── cross_reference.py          # 跨文档一致性校验
│   │
│   ├── templates/                      # 代码骨架模板
│   │   ├── module_scaffold.py          # 目录脚手架生成器
│   │   ├── server_template.py          # GameInterface 骨架
│   │   ├── renderer_template.py        # RendererBase 骨架
│   │   ├── visualizer_template/        # Visualizer 脚手架
│   │   └── game_json_template.py       # game.json 骨架生成
│   │
│   └── utils/
│       ├── __init__.py
│       ├── llm.py                     # ChatOpenAI 工厂函数
│       ├── io.py                      # 文件读写、目录创建
│       ├── code_parser.py             # 多文件 LLM 输出解析
│       └── reference.py              # 加载 cookbook 原文和 guess-number 参考
│
└── tests/
    ├── __init__.py
    ├── test_state.py
    ├── test_graph.py
    ├── test_agents.py
    └── test_validators.py
```

---

## 四、Pipeline 流程图

```
用户输入: 游戏概念描述
    │
    ▼
┌─────────────────┐   Checkpoint ┌─────────────────┐   Checkpoint
│ GameRuleAgent    │──────────────││ GameLogicAgent  │──────────────│
│ (1.1)            │  Review/Edit ││ (1.2)           │  Review/Edit │
└────────┬─────────┘              └────────┬─────────┘
         │                                 │
         ▼                                 ▼
┌─────────────────┐              ┌─────────────────┐
│ GameStateAgent   │──────────────││ GameEventsAgent │
│ (2.1)            │              ││ (2.2)           │
└────────┬─────────┘              └────────┬─────────┘
         │                                 │
         ▼                                 ▼
┌─────────────────┐              ┌─────────────────┐
│ ServerDesignAgent│──────────────││ RendererAgent   │
│ (3.1)            │              ││ (3.2)           │
└────────┬─────────┘              └────────┬─────────┘
         │                                 │
         ▼                                 ▼
┌─────────────────┐              ┌─────────────────┐
│ VisualizerAgent  │──────────────││ ServerCodegen   │
│ (3.3)            │              ││ (4.1)           │
└────────┬─────────┘              └────────┬─────────┘
         │                                 │
         ▼                                 ▼
┌─────────────────┐   ┌─────────────────┐ ┌─────────────────┐
│ RendererCodegen │   │VisualizerCodegen│ │ ConfigCodegen   │
│ (4.2)           │   │(4.3)            │ │ (4.4)           │
└────────┬─────────┘   └────────┬─────────┘ └────────┬─────────┘
         │                       │                     │
         └───────────────────────┼─────────────────────┘
                                 ▼
                      ┌──────────────────┐
                      │ DevServer 测试    │ (可选)
                      └──────────────────┘
```

每个灰色分隔线处为 LangGraph 的 `interrupt_before` 断点，用户可以 Review / Edit / Approve / Retry / Skip。

---

## 五、7 大功能点

| # | 功能点 | 说明 | 详细文档 |
|---|--------|------|----------|
| 1 | **LangGraph Pipeline** | StateGraph 串行编排 11 个节点 + 可选 DevServer 测试节点，内置 Checkpointer 断点续跑 | [pipeline.md](docs/pipeline.md) |
| 2 | **设计文档生成 (7 Agent)** | Cookbook 指导 + 参考示例 + 前序上下文 → LLM → Markdown 文档 | [agents.md](docs/agents.md) |
| 3 | **代码生成 (4 Agent)** | 设计文档 + 代码模板 + 参考代码 → LLM → 可运行的 GameInterface / Renderer / Visualizer / game.json | [agents.md](docs/agents.md) |
| 4 | **Schema 校验** | Pydantic 模型定义必要章节/表格，Agent 产出必须通过校验 | [schemas.md](docs/schemas.md) |
| 5 | **交叉引用校验** | 检查跨文档一致性（事件名/动作名/状态字段/方法签名） | [schemas.md](docs/schemas.md) |
| 6 | **交互式 Checkpoint** | 借助 LangGraph `interrupt_before`，每步暂停供用户审阅 | [pipeline.md](docs/pipeline.md) |
| 7 | **可选 DevServer 测试** | 代码生成后可启动 aiga_bricks DevServer 验证 | [pipeline.md](docs/pipeline.md) |

---

## 六、CLI 命令

```bash
# 完整 pipeline
game-maker create "五子棋对战游戏" --output game-modules/gomoku

# 从指定阶段恢复 (断点续跑)
game-maker resume --thread game-xxx

# 单独运行某个 agent
game-maker run game_rule --concept "双骰子博弈" --output docs/build/

# 仅生成代码 (需要已有设计文档)
game-maker generate --docs docs/build/ --output game-modules/my-game/

# 查看 pipeline 状态
game-maker status --thread game-xxx
```

---

## 七、设计文档索引

| 文档 | 内容 |
|------|------|
| [pipeline.md](docs/pipeline.md) | LangGraph StateGraph 定义、State 结构、节点函数、Checkpoint 机制、CLI 交互 |
| [agents.md](docs/agents.md) | 11 个 Agent 的 Prompt 构成、内部流程、格式输入输出定义 |
| [context-management.md](docs/context-management.md) | 上下文依赖映射、精简版提取策略、Token 预算估算 |
| [schemas.md](docs/schemas.md) | 各阶段 Schema 校验规范、交叉引用校验规则 |

---

## 八、与 Cookbook 的对应关系

| Cookbook 阶段 | Cookbook 文档 | Game-Maker Agent | 产出文件 |
|--------------|--------------|-----------------|----------|
| 1.1 游戏规则制定 | `01-game-design/game_rule.md` | `GameRuleAgent` | `docs/build/game_rule.md` |
| 1.2 运行逻辑拆解 | `01-game-design/game_logic.md` | `GameLogicAgent` | `docs/build/game_logic.md` |
| 2.1 游戏状态设计 | `02-state-events/game_state.md` | `GameStateAgent` | `docs/build/game_state.md` |
| 2.2 游戏事件设计 | `02-state-events/game_events.md` | `GameEventsAgent` | `docs/build/game_events.md` |
| 3.1 服务器接口设计 | `03-interface-design/server.md` | `ServerDesignAgent` | `docs/build/server.md` |
| 3.2 Renderer 设计 | `03-interface-design/renderer.md` | `RendererAgent` | `docs/build/renderer.md` |
| 3.3 Visualizer 设计 | `03-interface-design/visualizer.md` | `VisualizerAgent` | `docs/build/visualizer.md` |
| 4.1 服务器逻辑 | `04-implementation/README.md` | `ServerCodegen` | `game.py`, `state.py`, `types.py`, `__init__.py` |
| 4.2 Renderer 逻辑 | `04-implementation/README.md` | `RendererCodegen` | `renderer/__init__.py`, `renderer.py` |
| 4.3 Visualizer 逻辑 | `04-implementation/README.md` | `VisualizerCodegen` | `{name}-visualizer/` 项目 |
| 4.4 配置文件 | `shared/game-config.md` | `ConfigCodegen` | `game.json` |

---

## 九、实现优先级

### Phase 1: MVP (核心 Pipeline + 文档生成)

1. `graph/state.py` — GameState 定义
2. `graph/pipeline.py` — StateGraph 骨架串联
3. `agents/base.py` — BaseAgent 抽象基类
4. `prompts/templates/` — 7 个设计文档的 Prompt 模板
5. `agents/game_rule_agent.py` 到 `agents/visualizer_agent.py` — 7 个设计文档 Agent
6. `schemas/` — 7 个 Pydantic 校验模型
7. `cli.py` — `create` 命令基本流程

### Phase 2: 代码生成

8. `agents/server_codegen.py` 到 `agents/config_codegen.py` — 4 个代码生成 Agent
9. `templates/` — 代码骨架模板
10. `utils/code_parser.py` — 多文件输出解析

### Phase 3: 质量保障

11. `validators/cross_reference.py` — 交叉引用校验
12. `checks/` — DevServer 可选测试集成
13. `cli.py` — `resume`, `run`, `generate`, `status` 命令

### Phase 4: 打磨

14. Prompt 模板调优 (基于测试案例迭代)
15. 错误处理与重试逻辑
16. 日志与进度显示
17. 文档完善

---

## 十、关键参考文件

| 参考内容 | 路径 |
|---------|------|
| Cookbook 指导文档 | `docs/cookbook/` |
| 猜数字 Pro Plus 设计文档 | `build-module/guess-number/docs/build/` |
| 猜数字 Pro Plus 服务器代码 | `build-module/guess-number/server.py` |
| 猜数字 Pro Plus Renderer | `build-module/guess-number/renderer/renderer.py` |
| GameInterface 基类 | `python-package/aiga-bricks/aiga_bricks/game_interface.py` |
| RendererBase 基类 | `python-package/aiga-bricks/aiga_bricks/renderer_base.py` |
| game.json 配置规范 | `docs/shared/game-config.md` |
| Visualizer 类型定义 | `npm-package/aiga/types/src/visualizer.ts` |

---

## 十一、快速开始

详细的使用指南请参考 [docs/usage-guide.md](docs/usage-guide.md)，包含：

- 安装与配置
- 核心测试命令
- CLI 使用方式（create / run / resume）
- 输出结构说明
- 校验机制详解
- 常见问题排查

快速开始：

```bash
# 1. 安装依赖
cd game-maker && pip install -e .

# 2. 设置 API Key
export OPENAI_API_KEY="sk-..."

# 3. 运行完整 Pipeline
game-maker create "五子棋对战游戏" --output game-modules/gomoku
```