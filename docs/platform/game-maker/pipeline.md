# Pipeline 架构与流程

> 本文档详细描述 Game-Maker 的 Pipeline 编排、State 结构、节点函数、Checkpoint 机制和 CLI 交互设计。

---

## 一、LangGraph StateGraph 定义

### 1.1 完整图结构

```python
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver

def build_pipeline() -> StateGraph:
    graph = StateGraph(GameState)

    # 设计文档节点 (阶段 1-3)
    graph.add_node("game_rule",         game_rule_node)
    graph.add_node("game_logic",        game_logic_node)
    graph.add_node("game_state",        game_state_node)
    graph.add_node("game_events",       game_events_node)
    graph.add_node("server_design",     server_design_node)
    graph.add_node("renderer_design",   renderer_design_node)
    graph.add_node("visualizer_design", visualizer_design_node)

    # 交叉引用校验
    graph.add_node("cross_reference_check", cross_reference_node)

    # 代码生成节点 (阶段 4)
    graph.add_node("server_codegen",     server_codegen_node)
    graph.add_node("server_format_check", server_format_check_node)
    graph.add_node("renderer_codegen",  renderer_codegen_node)
    graph.add_node("renderer_format_check", renderer_format_check_node)
    graph.add_node("visualizer_codegen", visualizer_codegen_node)
    graph.add_node("visualizer_format_check", visualizer_format_check_node)
    graph.add_node("config_codegen",    config_codegen_node)
    graph.add_node("config_format_check", config_format_check_node)

    # 可选测试节点
    graph.add_node("dev_server_test",   dev_server_test_node)

    # 设计文档串行边
    graph.add_edge(START,              "game_rule")
    graph.add_edge("game_rule",        "game_logic")
    graph.add_edge("game_logic",       "game_state")
    graph.add_edge("game_state",       "game_events")
    graph.add_edge("game_events",      "server_design")
    graph.add_edge("server_design",    "renderer_design")
    graph.add_edge("renderer_design",  "visualizer_design")

    # 设计完成后 → 交叉引用校验 → 代码生成
    graph.add_edge("visualizer_design", "cross_reference_check")
    graph.add_edge("cross_reference_check", "server_codegen")

    # 代码生成 + 格式校验（条件边：通过则继续，失败则重试）
    graph.add_conditional_edges(
        "server_format_check", route_after_format_check,
        {"retry": "server_codegen", "next": "renderer_codegen"}
    )
    graph.add_edge("server_codegen", "server_format_check")

    graph.add_conditional_edges(
        "renderer_format_check", route_after_format_check,
        {"retry": "renderer_codegen", "next": "visualizer_codegen"}
    )
    graph.add_edge("renderer_codegen", "renderer_format_check")

    graph.add_conditional_edges(
        "visualizer_format_check", route_after_format_check,
        {"retry": "visualizer_codegen", "next": "config_codegen"}
    )
    graph.add_edge("visualizer_codegen", "visualizer_format_check")

    graph.add_conditional_edges(
        "config_format_check", route_after_format_check,
        {"retry": "config_codegen", "next": "dev_server_test"}
    )
    graph.add_edge("config_codegen", "config_format_check")

    graph.add_edge("dev_server_test",    END)

    return graph
```

### 1.2 编译与运行

```python
def compile_pipeline(checkpointer=None, interrupt=True) -> CompiledGraph:
    graph = build_pipeline()

    # 每个 Agent 执行前暂停，供用户 Review/Edit
    # 注意：format_check 节点和 dev_server_test 不在中断列表中
    interrupt_nodes = [
        "game_rule", "game_logic", "game_state", "game_events",
        "server_design", "renderer_design", "visualizer_design",
        "cross_reference_check",
        "server_codegen", "renderer_codegen", "visualizer_codegen",
        "config_codegen",
    ]

    app = graph.compile(
        checkpointer=checkpointer,
        interrupt_before=interrupt_nodes if interrupt else [],
    )
    return app
```

### 1.3 条件跳过 DevServer 测试

```python
# dev_server_test 节点实现
async def dev_server_test_node(state: GameState) -> dict:
    if not state.get("run_dev_test", False):
        return {}  # 空更新，直接跳过
    
    # ... 运行 DevServer 测试逻辑
    return {"errors": []}
```

---

## 二、GameState 定义

```python
from typing import TypedDict, Optional, Annotated
from langgraph.graph.message import add_messages

class GameState(TypedDict):
    # ===== 用户输入 =====
    game_concept: str             # 用户描述的游戏概念
    game_type: str                # 推断的游戏类型标识 (如 "tic-tac-toe")
    game_name: str                # 游戏显示名称
    module_name: str              # Python 模块名
    output_dir: str               # 输出目录绝对路径
    
    # ===== 设计文档产出 (Markdown 文本) =====
    game_rule_doc: Optional[str]         # 阶段 1.1
    game_logic_doc: Optional[str]         # 阶段 1.2
    game_state_doc: Optional[str]         # 阶段 2.1
    game_events_doc: Optional[str]        # 阶段 2.2
    server_design_doc: Optional[str]      # 阶段 3.1
    renderer_design_doc: Optional[str]    # 阶段 3.2
    visualizer_design_doc: Optional[str]  # 阶段 3.3
    
    # ===== 代码产出 (文件路径映射) =====
    generated_files: dict  # {"game.py": "path/to/game.py", ...}
    
    # ===== 控制流 =====
    errors: list[str]             # 累积错误信息
    current_phase: str            # 当前阶段标识 (如 "1.1", "3.2", "4.1")
    run_dev_test: bool            # 是否运行 DevServer 测试
    
    # ===== LLM 配置 =====
    llm_model: str                # 模型名称 (如 "gpt-4o")
    llm_base_url: Optional[str]   # 自定义 API 地址
    llm_temperature: float        # 温度参数
    
    # ===== LLM 交互记录 =====
    messages: Annotated[list, add_messages]
```

---

## 三、节点函数实现模式

### 3.1 设计文档节点

```python
async def game_rule_node(state: GameState) -> dict:
    """阶段 1.1: 游戏规则制定"""
    agent = GameRuleAgent(llm=get_llm(state))
    
    # 1. 组装输入
    inputs = agent.format_inputs(state)
    
    # 2. LLM 生成 + 重试
    for attempt in range(agent.max_retries + 1):
        output = agent.build_chain().invoke(inputs)
        valid, errors = GameRuleSchema.validate(output)
        
        if valid:
            # 3. 写入文件
            agent.save(output, state)
            return {"game_rule_doc": output, "current_phase": "1.1"}
        
        # 校验失败，将错误反馈注入下一次调用
        if attempt < agent.max_retries:
            inputs = {**inputs, "validation_errors": "\n".join(errors)}
    
    # 重试耗尽
    return {
        "game_rule_doc": output,
        "current_phase": "1.1",
        "errors": state.get("errors", []) + [f"game_rule 校验未通过: {'; '.join(errors)}"],
    }
```

### 3.2 代码生成节点

```python
async def server_codegen_node(state: GameState) -> dict:
    """阶段 4.1: 服务器代码生成"""
    agent = ServerCodegenAgent(llm=get_llm(state))
    
    # 代码生成需要全文上下文
    inputs = agent.format_inputs(state)
    raw_output = agent.build_chain().invoke(inputs)
    
    # 解析多文件输出
    files = parse_multi_file_output(raw_output)
    
    # 验证必要文件存在
    required = ["game.py", "__init__.py"]
    for f in required:
        if f not in files:
            return {"errors": state.get("errors", []) + [f"缺失必要文件: {f}"]}
    
    # 写入文件
    output_dir = Path(state["output_dir"])
    written = {}
    for filename, content in files.items():
        filepath = output_dir / filename
        filepath.parent.mkdir(parents=True, exist_ok=True)
        filepath.write_text(content, encoding="utf-8")
        written[filename] = str(filepath)
    
    return {
        "generated_files": {**state.get("generated_files", {}), **written},
        "current_phase": "4.1",
    }
```

### 3.3 DevServer 测试节点

```python
async def dev_server_test_node(state: GameState) -> dict:
    """可选: 启动 DevServer 测试生成的游戏模块"""
    if not state.get("run_dev_test", False):
        return {}
    
    try:
        from aiga_bricks.devtools import DevServer
        
        # 动态加载生成的模块
        server = DevServer(
            game_type=state["game_type"],
            module_path=state["output_dir"],
        )
        
        # 基本连接测试
        errors = await server.run_basic_test()
        return {"errors": state.get("errors", []) + errors}
    
    except Exception as e:
        return {"errors": state.get("errors", []) + [f"DevServer 测试失败: {str(e)}"]}
```

---

## 四、Checkpoint 与 Human-in-the-loop

### 4.1 执行流程

```python
# CLI: game-maker create
def create_game(concept: str, output: str, model: str = "gpt-4o"):
    app = compile_pipeline()
    
    initial_state = {
        "game_concept": concept,
        "output_dir": output,
        "llm_model": model,
        "errors": [],
        "run_dev_test": False,
    }
    
    config = {"configurable": {"thread_id": f"game-{generate_id()}"}}
    
    # 开始执行 (会在 interrupt_before 处暂停)
    result = app.invoke(initial_state, config)
    
    # 进入交互循环
    while True:
        current_node = get_next_node(app, config)
        if current_node is None:
            break  # Pipeline 完成
        
        # 显示当前节点产出
        state = app.get_state(config)
        display_output(state, current_node)
        
        # 用户交互
        action = prompt_user_action(current_node)
        
        if action == "approve":
            app.invoke(None, config)  # 继续到下一个节点
        elif action == "edit":
            # 用户编辑产出到临时文件
            edited = open_editor(state, current_node)
            # 更新 State
            app.update_state(config, edited, as_node=current_node)
            app.invoke(None, config)
        elif action == "retry":
            app.invoke(None, config)  # 重新执行当前节点
        elif action == "skip":
            app.invoke(None, config)  # 跳过, 使用当前产出
```

### 4.2 断点续跑

```python
# CLI: game-maker resume --thread game-xxx
def resume_game(thread_id: str):
    app = compile_pipeline(checkpoint_path="checkpoint.db")
    config = {"configurable": {"thread_id": thread_id}}
    
    # 恢复执行 (从上次断点继续)
    state = app.get_state(config)
    display_current_status(state)
    
    # ... 同上交互循环
```

### 4.3 用户交互选项

在每个 checkpoint 处，用户可以执行以下操作：

| 操作 | 说明 | LangGraph 操作 |
|------|------|---------------|
| **Approve** | 接受当前产出，继续下一步 | `app.invoke(None, config)` |
| **Edit** | 打开编辑器修改产出，然后继续 | `app.update_state(config, edited, as_node=...)` → `app.invoke(None, config)` |
| **Retry** | 重新生成当前步骤 (可附带修改指令) | `app.invoke(None, config)` (重新触发同一节点) |
| **Skip** | 跳过当前步骤，保持现有产出 | `app.invoke(None, config)` |
| **Quit** | 保存并退出，下次可 resume | 保存 checkpoint，退出 |

---

## 五、CLI 接口设计

### 5.1 `create` 命令

```bash
game-maker create "五子棋对战游戏" \
    --output game-modules/gomoku \
    --model gpt-4o \
    --temperature 0.3 \
    --dev-test  # 可选: 生成后运行 DevServer 测试
```

流程:
1. 解析参数，创建输出目录
2. 初始化 GameState
3. 编译 Pipeline (带 Checkpointer)
4. 执行 Pipeline，在每个 checkpoint 处暂停
5. 交互式 Review/Edit/Approve 循环
6. 完成后输出游戏模块文件列表

### 5.2 `resume` 命令

```bash
game-maker resume --thread game-xxx
```

从断点恢复执行，继续交互循环。

### 5.3 `run` 命令

```bash
game-maker run game_rule --concept "双骰子博弈" --output docs/build/
```

单独运行某个 Agent，适合调试或迭代修改单个步骤。

---

## 六、输出目录结构

Pipeline 运行完成后，输出目录结构如下：

```
{output_dir}/
├── __init__.py
├── game.json
├── game.py
├── state.py
├── types.py
│
├── renderer/
│   ├── __init__.py
│   └── renderer.py
│
├── {game_name}-visualizer/
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   ├── index.html
│   └── src/
│       ├── visualizer.ts
│       └── App.vue
│
├── docs/
│   ├── build/                    # 设计阶段产出
│   │   ├── game_rule.md
│   │   ├── game_logic.md
│   │   ├── game_state.md
│   │   ├── game_events.md
│   │   ├── server.md
│   │   ├── renderer.md
│   │   └── visualizer.md
│   ├── game.md                   # (TODO: 未来由 Agent 生成)
│   └── client.md                 # (TODO: 未来由 Agent 生成)
│
└── files/                        # 资源文件 (可选)
```

---

## 七、错误处理策略

| 错误类型 | 处理方式 |
|---------|---------|
| LLM API 错误 (限流/网络) | `with_retry()` 自动重试 3 次 |
| Schema 校验失败 | 将错误反馈注入 Prompt，重试最多 2 次 |
| 代码解析失败 (多文件输出) | 尝试回退到单文件模式，或拆分请求 |
| 交叉引用校验失败 | 记录警告但不阻塞流程，用户可在 Review 阶段修正 |
| DevServer 测试失败 | 记录错误信息，不影响最终输出 |
| 用户编辑导致 State 不一致 | 重新运行受影响的后续节点 |