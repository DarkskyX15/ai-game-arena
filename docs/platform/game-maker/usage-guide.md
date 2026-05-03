# Game-Maker 使用指南

> AIGA 游戏模块生成器 — 基于 AI Agent Pipeline 的自动化设计与代码生成工具

---

## 一、前置条件

### 1.1 安装依赖

```bash
cd game-maker
pip install -e .
```

或手动安装核心依赖：

```bash
pip install langchain-core>=0.3 langchain-openai>=0.2 langgraph>=0.2 langgraph-checkpoint-sqlite pydantic>=2.0 rich click pyyaml>=6.0
```

### 1.2 创建配置文件

复制示例配置并填写 API Key：

```bash
cp game-maker.yaml.example game-maker.yaml
```

编辑 `game-maker.yaml`：

```yaml
llm:
  providers:
    openai:
      base_url: "https://api.openai.com/v1"
      api_key: "${OPENAI_API_KEY}"      # 从环境变量读取
    # deepseek:                           # 可添加多个提供商
    #   base_url: "https://api.deepseek.com"
    #   api_key: "${DEEPSEEK_API_KEY}"
    # local:                              # 本地模型（如 Ollama）
    #   base_url: "http://localhost:11434/v1"
    #   api_key: "ollama"

  temperature: 0.3                       # 全局默认温度
  default: openai/gpt-4o                 # 默认模型（provider/model 格式）

  # Per-Agent 模型覆盖（未列出的 Agent 使用 default）
  agent_models:
    game_rule: openai/gpt-4o-mini
    game_logic: openai/gpt-4o
    server_design: openai/o3
    server_codegen:
      provider: openai
      model: o3
      temperature: 0.2                   # 可覆盖单个 Agent 的温度
    config_codegen: openai/gpt-4o-mini
```

> **注意**: `game-maker.yaml` 已在 `.gitignore` 中，不会被提交到版本库，保护 API Key 安全。

### 1.3 配置格式说明

#### 提供商定义 (`providers`)

每个提供商独立配置 `base_url` 和 `api_key`：

| 字段 | 说明 |
|------|------|
| `base_url` | API 地址，兼容任何 OpenAI 兼容接口 |
| `api_key` | API 密钥，支持 `${ENV_VAR}` 环境变量插值 |

#### 环境变量插值

YAML 中的 `${VAR}` 会在加载时自动替换为环境变量值：

```yaml
api_key: "${OPENAI_API_KEY}"     # 从环境变量读取
api_key: "sk-xxx"                # 直接写明（不推荐提交到 git）
api_key: "ollama"                 # 本地模型可用任意值
```

#### 模型配置 (`agent_models`)

两种格式：

```yaml
agent_models:
  game_rule: openai/gpt-4o-mini          # 简写: "provider/model"
  server_codegen:                        # 展开: 可覆盖 temperature
    provider: openai
    model: o3
    temperature: 0.2
```

未在 `agent_models` 中列出的 Agent 使用 `default` 配置。

### 1.4 验证安装

```bash
cd game-maker
python -c "
from game_maker.config import load_config
from pathlib import Path

cfg = load_config(Path('game-maker.yaml'))
print(f'Providers: {list(cfg.llm_providers.keys())}')
print(f'Default: {cfg.llm_default_provider}/{cfg.llm_default_model}')
print(f'cookbook_dir: {cfg.cookbook_dir} (exists={cfg.cookbook_dir.exists()})')
print(f'reference_dir: {cfg.reference_dir} (exists={cfg.reference_dir.exists()})')
print(f'game_interface: {cfg.tech_spec_paths[\"game_interface\"].exists()}')
"
```

---

## 二、核心测试

### 2.1 模块导入测试

```bash
cd game-maker
python -c "
from game_maker.config import load_config
from game_maker.graph.state import GameState, PHASES, DOC_FILENAMES
from game_maker.graph.pipeline import compile_pipeline
from game_maker.agents import get_agent
from game_maker.graph.checkpoint import create_memory_saver

cfg = load_config(Path('game-maker.yaml'))
checkpointer = create_memory_saver()
app = compile_pipeline(checkpointer=checkpointer)
print(f'Nodes: {len(app.get_graph().nodes)}')
print('All imports OK!')
"
```

### 2.2 配置解析测试

```bash
python -c "
from game_maker.config import load_config, print_llm_config, AGENT_NAMES
from pathlib import Path

cfg = load_config(Path('game-maker.yaml'))

# 打印每个 Agent 的模型配置
for agent in AGENT_NAMES:
    model = cfg.get_model_for(agent)
    temp = cfg.get_temperature_for(agent)
    base_url = cfg.get_base_url_for(agent)
    print(f'{agent:25s} -> {model:20s} temp={temp} url={base_url}')

# 打印配置表
print_llm_config(cfg)
"
```

### 2.3 Schema 校验测试

```bash
python -c "
from game_maker.schemas import GameRuleSchema, GameLogicSchema, GameEventsSchema

doc_ok = '''
## 游戏目标
达到指定分数

## 参与人数
2人

## 胜利条件
积分最高者获胜

## 游戏结束
达到回合上限
'''
ok, errs = GameRuleSchema.validate(doc_ok)
print(f'GameRule PASS: ok={ok}')

doc_fail = '''## 其他内容\n一些文字'''
ok2, errs2 = GameRuleSchema.validate(doc_fail)
print(f'GameRule FAIL: ok={ok2}, errors={errs2}')
"
```

### 2.4 Agent 注册 + 模板加载测试

```bash
python -c "
from game_maker.agents import get_agent
from game_maker.prompts.loader import validate_all_templates

expected = [
    'game_rule', 'game_logic', 'game_state', 'game_events',
    'server_design', 'renderer_design', 'visualizer_design',
    'server_codegen', 'renderer_codegen', 'visualizer_codegen', 'config_codegen'
]
for name in expected:
    cls = get_agent(name)
    print(f'  {name}: {cls.__name__}')

errors = validate_all_templates()
print(f'Template validation: {\"OK\" if not errors else errors}')
"
```

### 2.5 Pipeline 编译测试

```bash
python -c "
from game_maker.graph.pipeline import compile_pipeline
from game_maker.graph.checkpoint import create_memory_saver

checkpointer = create_memory_saver()
app = compile_pipeline(checkpointer=checkpointer)
print(f'Pipeline compiled. Node count: {len(app.get_graph().nodes)}')
"
```

---

## 三、使用方式

### 3.1 CLI 命令总览

```bash
game-maker --help
```

```
Game Maker - AIGA game module generator powered by AI agents.

Commands:
  create  Create a new game module from a concept description.
  resume   Resume a paused pipeline.
  run      Run a single agent.
```

### 3.2 create — 完整 Pipeline

从游戏概念出发，经过全部 11 个 Agent 生成完整的游戏模块。

```bash
# 基本用法（交互式，每步暂停审阅）
game-maker create "五子棋对战游戏" --output game-modules/gomoku

# 指定配置文件
game-maker create "双骰子博弈" --config path/to/config.yaml --output game-modules/dice

# 非交互模式（跳过所有审阅点，自动运行所有步骤）
game-maker create "井字棋" --output game-modules/tictactoe --no-interactive

# 生成后运行 DevServer 测试
game-maker create "猜数字简化版" --output game-modules/guess-simple --dev-test

# 启用断点续跑（持久化 checkpoint）
game-maker create "五子棋" --output game-modules/gomoku --checkpoint
```

**交互式审阅操作**（每个 checkpoint 处暂停）：

| 操作 | 说明 |
|------|------|
| `approve` | 接受当前产出，继续下一步 |
| `edit` | 打开编辑器修改产出文档，修改后继续 |
| `retry` | 重新生成当前步骤（LLM 重新调用） |
| `skip` | 跳过当前步骤，使用现有产出 |
| `quit` | 保存并退出，后续可用 `resume` 继续 |

**完整参数**：

```
game-maker create CONCEPT [OPTIONS]

Arguments:
  CONCEPT  游戏概念描述（中文/英文均可）

Options:
  -o, --output TEXT          输出目录路径（默认: game-modules/{module_name}）
  -c, --config TEXT           配置文件路径（默认: game-maker.yaml）
  --dev-test                 生成后运行 DevServer 测试
  --no-interactive           跳过交互式审阅点
  --checkpoint                启用持久化 checkpoint
```

### 3.3 run — 单步运行

只运行某个 Agent，适合调试或迭代修改单个步骤。

```bash
# 只运行游戏规则生成
game-maker run game_rule --concept "五子棋对战游戏" --output docs/build/

# 只运行服务器代码生成（需要已有设计文档）
game-maker run server_codegen --output game-modules/my-game/

# 可用的 Agent 名称：
#   game_rule, game_logic, game_state, game_events,
#   server_design, renderer_design, visualizer_design,
#   server_codegen, renderer_codegen, visualizer_codegen, config_codegen
```

### 3.4 resume — 断点续跑

从上次中断处继续执行 Pipeline。

```bash
game-maker resume --thread game-abc12345 --output game-modules/gomoku
```

### 3.5 LLM 配置详解

#### 多提供商配置

可为不同 Agent 指定不同的 LLM 提供商和模型：

```yaml
llm:
  providers:
    openai:
      base_url: "https://api.openai.com/v1"
      api_key: "${OPENAI_API_KEY}"
    deepseek:
      base_url: "https://api.deepseek.com"
      api_key: "${DEEPSEEK_API_KEY}"
    local:
      base_url: "http://localhost:11434/v1"
      api_key: "ollama"

  temperature: 0.3
  default: openai/gpt-4o

  agent_models:
    game_rule: openai/gpt-4o-mini       # 轻量模型做简单任务
    game_logic: openai/gpt-4o            # 标准模型做中等任务
    server_design: deepseek/deepseek-r1  # 不同提供商处理复杂逻辑
    server_codegen:
      provider: openai
      model: o3
      temperature: 0.2                   # 代码生成用低温度
    config_codegen: local/llama3         # 本地模型做简单任务
```

#### 配置优先级

1. `agent_models` 中指定的 Agent → 使用该 Agent 的 provider/model/temperature
2. 未在 `agent_models` 中列出的 Agent → 使用 `default` 配置
3. Provider 未定义时 → 报错并终止

#### API Key 安全

- 使用 `${ENV_VAR}` 从环境变量读取，避免硬编码密钥
- `game-maker.yaml` 已加入 `.gitignore`，不会被提交
- `game-maker.yaml.example` 仅含示例，不含真实密钥

### 3.6 编程方式使用

```python
from pathlib import Path
from game_maker.config import load_config, set_config
from game_maker.graph.pipeline import compile_pipeline
from game_maker.graph.checkpoint import create_memory_saver

# 加载配置
config = load_config(Path("game-maker.yaml"))
set_config(config)

# 构建 Pipeline
app = compile_pipeline(checkpointer=create_memory_saver())

# 运行
initial_state = {
    "game_concept": "五子棋对战游戏",
    "game_type": "gomoku",
    "game_name": "五子棋",
    "module_name": "gomoku",
    "output_dir": "/path/to/output",
    "run_dev_test": False,
    "errors": [],
    "generated_files": {},
}
result = app.invoke(initial_state, {"configurable": {"thread_id": "test-run"}})
```

---

## 四、输出结构

完整的 Pipeline 运行后，输出目录结构如下：

```
{output_dir}/
├── __init__.py                    # 模块导出 (game_factory)
├── game.json                      # 游戏配置文件
├── game.py                        # GameInterface 实现
├── state.py                       # 状态管理
├── types.py                       # 数据类型定义
│
├── renderer/
│   ├── __init__.py                # 导出 ExportRenderer
│   └── renderer.py               # Renderer 实现
│
├── {module_name}-visualizer/
│   └── src/
│       └── visualizer.ts          # Visualizer 实现
│
├── docs/
│   └── build/                     # 设计文档（7 个）
│       ├── game_rule.md           # 1.1 游戏规则
│       ├── game_logic.md          # 1.2 运行逻辑
│       ├── game_state.md          # 2.1 游戏状态
│       ├── game_events.md         # 2.2 游戏事件
│       ├── server.md              # 3.1 服务器接口
│       ├── renderer.md            # 3.2 Renderer
│       └── visualizer.md          # 3.3 Visualizer
│
└── .game-maker/                   # Pipeline 状态（checkpoint）
    └── checkpoint.db
```

---

## 五、Pipeline 流程

```
用户输入: "五子棋对战游戏"
    │
    ▼
[1.1] GameRuleAgent ──→ game_rule.md       ← 审阅点
    │
    ▼
[1.2] GameLogicAgent ──→ game_logic.md      ← 审阅点
    │
    ▼
[2.1] GameStateAgent ──→ game_state.md      ← 审阅点
    │
    ▼
[2.2] GameEventsAgent ──→ game_events.md     ← 审阅点
    │
    ▼
[3.1] ServerDesignAgent ──→ server.md       ← 审阅点
    │
    ▼
[3.2] RendererAgent ──→ renderer.md          ← 审阅点
    │
    ▼
[3.3] VisualizerAgent ──→ visualizer.md     ← 审阅点
    │
    ▼
[XREF] 交叉引用校验                         ← 审阅点
    │
    ▼
[4.1] ServerCodegen ──→ game.py etc.        ← 审阅点
    │
    ▼
[4.2] RendererCodegen ──→ renderer/          ← 审阅点
    │
    ▼
[4.3] VisualizerCodegen ──→ visualizer/      ← 审阅点
    │
    ▼
[4.4] ConfigCodegen ──→ game.json            ← 审阅点
    │
    ▼
[5.0] DevServer Test (可选)
```

每个审阅点处自动暂停，用户可以选择 approve / edit / retry / skip / quit。

---

## 六、校验机制

### 6.1 Schema 校验（每个 Agent 内部）

每个 Agent 生成文档后自动进行结构完整性校验：

| Agent | 必要章节 | 必要表格列 | 必要关键词 |
|-------|----------|-----------|-----------|
| GameRule | 游戏目标, 参与人数, 胜利条件, 游戏结束 | — | — |
| GameLogic | 游戏流程, 状态机 | 动作名称, 触发方式 | — |
| GameState | 完整状态, 客户端状态 | — | (代码块) |
| GameEvents | 事件详细设计 | 事件名称, 方向, 数据格式, 作用, 发送时机 | — |
| ServerDesign | 类结构, setup | 事件类型, 处理方法 | GameInterface |
| RendererDesign | 客户端事件设计, 文本模板 | 事件名称, 传递方向 | RendererBase |
| VisualizerDesign | 类结构 | (事件处理表 或 用户操作表) | Visualizer |

校验失败时，Agent 会将错误反馈注入 Prompt 并自动重试（最多 2 次）。

### 6.2 交叉引用校验（设计文档完成后）

在所有设计文档生成后、代码生成前，统一执行跨文档一致性校验：

| 规则 ID | 描述 | 检查对象 | 级别 |
|---------|------|----------|------|
| XREF-01 | 动作提取表 → 事件列表 | game_logic ↔ game_events | Warning |
| XREF-02 | C2S 事件 → 动作提取表 | game_events ↔ game_logic | Warning |
| XREF-03 | server 事件处理 → game_events | server ↔ game_events | Error |
| XREF-05 | renderer 客户端事件映射 | renderer ↔ game_events | Warning |
| XREF-06 | visualizer 事件类型 | visualizer ↔ game_events | Warning |
| XREF-07 | 状态值 ↔ 状态机 | game_state ↔ game_logic | Warning |

### 6.3 代码生成校验

| Agent | 校验内容 |
|-------|----------|
| ServerCodegen | 代码包含 `GameInterface`、`game_factory` |
| RendererCodegen | 代码包含 `RendererBase`、`ExportRenderer` |
| VisualizerCodegen | 代码包含 `createVisualizer` 或 `VisualizerInstance` |
| ConfigCodegen | JSON 包含 `type`、`name`、`description`、`module`、`version` |

---

## 七、上下文管理

### 7.1 Agent 间数据传递

每个 Agent 仅接收它所需的前序上下文，而非完整的 GameState。上下文按相关度分级注入：

| Agent | game_rule | game_logic | game_state | game_events | server_design | renderer_design |
|-------|-----------|------------|------------|-------------|--------|----------|
| 1.1 game_rule | — | — | — | — | — | — |
| 1.2 game_logic | **全文** | — | — | — | — | — |
| 2.1 game_state | 精简版 | **全文** | — | — | — | — |
| 2.2 game_events | 精简版 | 精简版(动作表) | **全文** | — | — | — |
| 3.1 server | — | 精简版(动作表) | 精简版(状态结构) | **全文** | — | — |
| 3.2 renderer_design | — | — | **全文** | **全文** | 精简版(事件处理表) | — |
| 3.3 visualizer_design | — | — | **全文** | **全文** | 精简版 | 精简版(客户端事件) |

### 7.2 Token 预算

所有 Agent 的输入 Token 均在 GPT-4o 的 128K 限制内：

| Agent | 预计输入 Token | 预计输出 Token |
|-------|-------------|-------------|
| 1.1 game_rule | ~6,300 | ~4,000 |
| 1.2 game_logic | ~10,000 | ~5,000 |
| 2.1 game_state | ~9,000 | ~3,000 |
| 2.2 game_events | ~7,000 | ~3,500 |
| 3.1 server | ~11,800 | ~5,000 |
| 3.2 renderer_design | ~15,300 | ~4,500 |
| 3.3 visualizer_design | ~13,300 | ~4,000 |
| 4.1 server_codegen | ~20,800 | ~8,000 |
| 4.2 renderer_codegen | ~16,100 | ~5,000 |
| 4.3 visualizer_codegen | ~17,100 | ~6,000 |
| 4.4 config_codegen | ~5,300 | ~1,500 |

一次完整 Pipeline 运行（含重试）预计消耗约 200K Token。

---

## 八、已知限制与后续工作

| 项目 | 状态 | 说明 |
|------|------|------|
| **YAML 配置系统** | 已完成 | 支持多提供商、per-agent 模型、${ENV_VAR} 插值 |
| **Pipeline Checkpointer** | 已修复 | 使用 `MemorySaver` 或 `SqliteSaver(conn)` 实例化 |
| **Prompt 模板外部化** | 已完成 | `prompts/templates/` 包含 11 个 Agent 的模板文件 |
| **代码骨架模板** | 待实现 | `templates/` 下的脚手架生成器尚未实现 |
| **Visualizer 脚手架** | 待实现 | `templates/visualizer_template/` 中的 Vue 3 项目模板未创建 |
| **CLI 交互式编辑** | 基础实现 | 调用 `notepad/nano`，需更友好的编辑器集成 |
| **单元测试** | 待编写 | `tests/` 目录为空 |
| **DevServer 测试** | 桩函数 | `dev_server_test_node` 为空实现 |
| **交叉引用校验** | 已实现 | 6 条 XREF 规则，嵌在 `cross_reference_check` 节点中 |

---

## 九、详细设计文档

| 文档 | 内容 |
|------|------|
| [README.md](README.md) | 项目总览、技术选型、结构、功能点 |
| [pipeline.md](pipeline.md) | LangGraph StateGraph、GameState、节点函数、Checkpoint |
| [agents.md](agents.md) | 11 个 Agent 的 Prompt 构成、输入输出 |
| [context-management.md](context-management.md) | 上下文依赖映射、精简版提取、Token 预算 |
| [schemas.md](schemas.md) | Schema 校验规范、交叉引用规则 |

---

## 十、常见问题

### Q: 运行时出现 `Config file not found`

```bash
# 确保在 game-maker 目录下存在 game-maker.yaml
cp game-maker.yaml.example game-maker.yaml
# 编辑填写 API Key
# 或指定其他路径
game-maker create "游戏" --config /path/to/config.yaml
```

### Q: 运行时出现 `AuthenticationError` 或 `401`

1. 检查 `game-maker.yaml` 中 `api_key` 是否正确
2. 如使用 `${OPENAI_API_KEY}`，确认环境变量已设置：`export OPENAI_API_KEY="sk-..."`
3. 如使用自定义 API，确认 `base_url` 和 `api_key` 匹配

### Q: 如何让不同 Agent 使用不同的模型？

在 `game-maker.yaml` 的 `agent_models` 中为每个 Agent 指定 `provider/model`：

```yaml
llm:
  providers:
    openai:
      base_url: "https://api.openai.com/v1"
      api_key: "${OPENAI_API_KEY}"
    local:
      base_url: "http://localhost:11434/v1"
      api_key: "ollama"
  default: openai/gpt-4o
  agent_models:
    game_rule: local/llama3           # 简单任务用本地模型
    server_codegen: openai/o3         # 复杂任务用强模型
    config_codegen: openai/gpt-4o-mini
```

### Q: 参考文档路径找不到

确保 `project_root` 正确指向 `ai-game-arena/` 目录，且 `build-module/guess-number/` 和 `docs/cookbook/` 存在。

### Q: 某个 Agent 的输出质量不好

1. 在审阅点选择 `edit` 手动修改产出
2. 选择 `retry` 让 LLM 重新生成
3. 在 `game-maker.yaml` 中为该 Agent 配置更强的模型或调整 `temperature`
4. 编辑 `prompts/templates/` 下对应的模板文件

### Q: 如何只重新运行某一步？

```bash
game-maker run game_events --concept "五子棋" --output game-modules/gomoku/docs/build/
```

注意：单步运行时需要确保输入文档已存在于输出目录中。

### Q: Provider 'xxx' not defined 报错

`agent_models` 中引用的 provider 必须在 `providers` 中定义。检查拼写是否一致：

```yaml
llm:
  providers:
    openai: ...     # ← 这个名字
  agent_models:
    game_rule: openai/gpt-4o-mini   # ← 必须完全匹配
```