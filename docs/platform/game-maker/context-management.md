# 上下文管理与 Token 预算

> 本文档详细描述 Pipeline 上下文的依赖映射、精简版提取策略和 Token 预算估算。

---

## 一、上下文依赖映射

每个 Agent 不是拿到整个 GameState，而是通过 `format_inputs()` 选择性提取所需的上下文。

### 1.1 依赖映射表

| Agent | game_rule | game_logic | game_state | game_events | server | renderer | visualizer |
|-------|-----------|------------|------------|-------------|--------|----------|------------|
| **1.1 game_rule** | - | - | - | - | - | - | - |
| **1.2 game_logic** | **全文** | - | - | - | - | - | - |
| **2.1 game_state** | 精简版 | **全文** | - | - | - | - | - |
| **2.2 game_events** | 精简版 | 精简版(动作表) | **全文** | - | - | - | - |
| **3.1 server** | - | 精简版(动作表) | 精简版(状态结构) | **全文** | - | - | - |
| **3.2 renderer** | - | - | **全文** | **全文** | 精简版(事件处理表) | - | - |
| **3.3 visualizer** | - | - | **全文** | **全文** | 精简版 | 精简版(客户端事件表) | - |
| **4.1 server_codegen** | - | 精简版(动作表) | **全文** | **全文** | **全文** | - | - |
| **4.2 renderer_codegen** | - | - | **全文** | **全文** | - | **全文** | - |
| **4.3 visualizer_codegen** | - | - | **全文** | **全文** | - | - | **全文** |
| **4.4 config_codegen** | 精简版(可配置项) | - | - | - | 精简版(setup) | - | - |

### 1.2 精简版定义

每类精简版的具体提取策略：

| 精简版名称 | 来源文档 | 提取内容 | 目的 |
|-----------|----------|----------|------|
| `game_rule_summary` | game_rule.md | 游戏目标、参与人数、胜利条件、可配置项章节的前 3 段 | 让后续 Agent 理解游戏核心概念 |
| `action_table` | game_logic.md | 动作提取表格 (Markdown 表格) | 核心依赖：事件设计、接口设计都需要动作表 |
| `state_structure` | game_state.md | 所有 JSON/Python 代码块 (状态结构定义) | 后续 Agent 需要精确的状态字段 |
| `event_list_table` | game_events.md | 事件列表表格 | 事件名、方向、数据格式的精确映射 |
| `server_event_table` | server.md | 事件处理表格 + setup 方法描述 | Renderer/Visualizer 需要知道服务端处理能力 |
| `renderer_client_events` | renderer.md | 客户端事件表格 + 文本模板 | Visualizer 需要知道 Renderer 的客户端事件 |
| `config_summary` | game_rule.md | 可配置项章节 | game.json 生成需要可配置参数定义 |

---

## 二、精简版提取策略

### 2.1 提取器实现

```python
# utils/context_extractor.py

import re
from pathlib import Path

def split_sections(doc: str) -> dict[str, str]:
    """按 Markdown 标题拆分章节"""
    sections = {}
    current_title = ""
    current_content = []
    
    for line in doc.split("\n"):
        if line.startswith("## ") or line.startswith("### "):
            if current_title:
                sections[current_title] = "\n".join(current_content)
            current_title = line.lstrip("#").strip()
            current_content = []
        else:
            current_content.append(line)
    
    if current_title:
        sections[current_title] = "\n".join(current_content)
    
    return sections


def extract_game_rule_summary(doc: str) -> str:
    """提取 game_rule 的核心要素：目标、人数、胜利条件、可配置项"""
    sections = split_sections(doc)
    result = []
    
    priority_sections = [
        "游戏目标", "参与人数", "游戏结束与胜利条件", 
        "游戏结束", "胜利条件", "可配置项"
    ]
    
    for title in priority_sections:
        # 模糊匹配标题
        matched = None
        for sec_title, content in sections.items():
            if title in sec_title or sec_title in title:
                matched = content
                break
        
        if matched:
            # 截取前 3 段
            paragraphs = matched.strip().split("\n\n")[:3]
            result.append(f"### {title}\n" + "\n\n".join(paragraphs))
    
    return "\n\n".join(result)


def extract_action_table(doc: str) -> str:
    """提取 game_logic 中的动作提取表格"""
    # 策略1: 找到 "动作提取" 章节中的表格
    sections = split_sections(doc)
    for title, content in sections.items():
        if "动作提取" in title or "动作" in title:
            # 提取 Markdown 表格
            tables = _extract_markdown_tables(content)
            if tables:
                # 找到包含 "动作名称" 列的表格
                for table in tables:
                    if "动作名称" in table or "触发方式" in table:
                        return table
    
    # 策略2: 全文搜索包含特定列头的表格
    return _find_table_with_headers(doc, ["动作名称"])


def extract_state_structure(doc: str) -> str:
    """提取 game_state 中的状态结构定义"""
    # 提取所有 Python/JSON 代码块
    blocks = re.findall(r"```(?:python|json)\n(.*?)```", doc, re.DOTALL)
    if blocks:
        return "\n\n".join(blocks)
    
    # fallback: 提取包含状态关键字的部分
    sections = split_sections(doc)
    for title in ["完整状态结构", "状态结构", "状态设计"]:
        for sec_title, content in sections.items():
            if title in sec_title:
                # 取前 5 段
                return "\n\n".join(content.strip().split("\n\n")[:5])
    
    return doc[:2000]  # 最终 fallback


def extract_event_list_table(doc: str) -> str:
    """提取 game_events 中的事件列表表格"""
    # 找到包含 "事件名称" 和 "方向" 列的表格
    return _find_table_with_headers(doc, ["事件名称", "方向"])


def extract_server_event_table(doc: str) -> str:
    """提取 server.md 中的事件处理表格和 setup 方法描述"""
    result_parts = []
    
    sections = split_sections(doc)
    
    # 提取事件处理表
    for title in ["on_game_event", "事件处理", "事件处理表"]:
        for sec_title, content in sections.items():
            if any(kw in sec_title for kw in [title]):
                # 找到包含 "事件类型" 列的表格
                tables = _extract_markdown_tables(content)
                for table in tables:
                    if "事件类型" in table or "处理方法" in table:
                        result_parts.append(table)
                        break
    
    # 提取 setup 方法
    for title in ["setup", "配置"]:
        for sec_title, content in sections.items():
            if title in sec_title.lower():
                result_parts.append(f"### Setup 方法\n" + "\n\n".join(content.split("\n\n")[:3]))
                break
    
    return "\n\n".join(result_parts)


def extract_renderer_client_events(doc: str) -> str:
    """提取 renderer.md 中的客户端事件表格和文本模板"""
    result_parts = []
    
    # 客户端事件表
    tables = _extract_markdown_tables(doc)
    for table in tables:
        if "事件名称" in table and "传递方向" in table:
            result_parts.append(table)
            break
    
    # 文本模板
    sections = split_sections(doc)
    for title, content in sections.items():
        if "文本模板" in title or "自然语言" in title:
            result_parts.append(content[:1500])
            break
    
    return "\n\n".join(result_parts)


def extract_config_summary(doc: str) -> str:
    """提取 game_rule.md 中的可配置项"""
    sections = split_sections(doc)
    for title, content in sections.items():
        if "配置" in title and "可" in title:
            return content.strip()
    
    # fallback: 搜索配置项表格
    tables = _extract_markdown_tables(doc)
    for table in tables:
        if "参数" in table or "配置" in table or "默认值" in table:
            return table
    
    return ""


# ===== 辅助函数 =====

def _extract_markdown_tables(text: str) -> list[str]:
    """提取所有 Markdown 表格"""
    tables = []
    lines = text.split("\n")
    current_table = []
    in_table = False
    
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|") and "|" in stripped[1:]:
            in_table = True
            current_table.append(line)
        else:
            if in_table and current_table:
                tables.append("\n".join(current_table))
                current_table = []
            in_table = False
    
    if current_table:
        tables.append("\n".join(current_table))
    
    return tables


def _find_table_with_headers(doc: str, headers: list[str]) -> str:
    """找到包含指定列头的 Markdown 表格"""
    tables = _extract_markdown_tables(doc)
    for table in tables:
        if all(h in table for h in headers):
            return table
    
    # fallback: 返回所有表格中最大的
    if tables:
        return max(tables, key=len)
    
    return "(未找到相关表格)"
```

### 2.2 提取器注册表

```python
# agents/context_config.py

EXTRACTORS = {
    "game_rule_summary":  extract_game_rule_summary,
    "action_table":       extract_action_table,
    "state_structure":    extract_state_structure,
    "event_list_table":   extract_event_list_table,
    "server_event_table": extract_server_event_table,
    "renderer_client_events": extract_renderer_client_events,
    "config_summary":     extract_config_summary,
}

# 每个 Agent 的上下文需求定义
CONTEXT_REQUIREMENTS = {
    "game_rule": [],  # 无前序依赖
    "game_logic": [
        {"key": "game_rule_doc", "extractor": None},  # None = 全文
    ],
    "game_state": [
        {"key": "game_rule_doc",  "extractor": "game_rule_summary"},
        {"key": "game_logic_doc", "extractor": None},  # 全文
    ],
    "game_events": [
        {"key": "game_rule_doc",  "extractor": "game_rule_summary"},
        {"key": "game_logic_doc", "extractor": "action_table"},
        {"key": "game_state_doc", "extractor": None},  # 全文
    ],
    "server": [
        {"key": "game_logic_doc",  "extractor": "action_table"},
        {"key": "game_state_doc",  "extractor": "state_structure"},
        {"key": "game_events_doc", "extractor": None},  # 全文
    ],
    "renderer": [
        {"key": "game_state_doc",       "extractor": None},
        {"key": "game_events_doc",      "extractor": None},
        {"key": "server_design_doc",    "extractor": "server_event_table"},
    ],
    "visualizer": [
        {"key": "game_state_doc",       "extractor": None},
        {"key": "game_events_doc",      "extractor": None},
        {"key": "server_design_doc",    "extractor": "server_event_table"},
        {"key": "renderer_design_doc",  "extractor": "renderer_client_events"},
    ],
    "server_codegen": [
        {"key": "game_logic_doc",  "extractor": "action_table"},
        {"key": "game_state_doc",  "extractor": None},
        {"key": "game_events_doc", "extractor": None},
        {"key": "server_design_doc", "extractor": None},
    ],
    "renderer_codegen": [
        {"key": "game_state_doc",       "extractor": None},
        {"key": "game_events_doc",      "extractor": None},
        {"key": "renderer_design_doc",  "extractor": None},
    ],
    "visualizer_codegen": [
        {"key": "game_state_doc",         "extractor": None},
        {"key": "game_events_doc",        "extractor": None},
        {"key": "visualizer_design_doc",  "extractor": None},
    ],
    "config_codegen": [
        {"key": "game_rule_doc",   "extractor": "config_summary"},
        {"key": "server_design_doc", "extractor": "server_event_table"},
    ],
}
```

---

## 三、Token 预算估算

基于 GPT-4o (128K input) 的 Token 估算。估算方法：1 Token ≈ 0.75 英文词 ≈ 0.5 中文字。

### 3.1 各层 Token 估算

| 内容类型 | 精简版 Token | 全文 Token | 说明 |
|---------|-------------|-----------|------|
| System Role Prompt | 300 | 300 | 每个 Agent 约 300 tokens |
| Cookbook Guidance | 2,000-5,000 | 2,000-5,000 | 最长的 server.md ~5K, 最短的 game_rule.md ~2K |
| Reference Example | 2,000-4,000 | 2,000-4,000 | guess-number 的对应文档 |
| game_rule_full | N/A | ~4,000 | 完整游戏规则文档 |
| game_rule_summary | ~800 | N/A | 目标+人数+条件+配置项 |
| game_logic_full | N/A | ~3,000 | 完整逻辑文档 |
| action_table | ~600 | N/A | 动作提取表格 |
| game_state_full | N/A | ~2,500 | 完整状态文档 |
| state_structure | ~500 | N/A | JSON 结构定义 |
| game_events_full | N/A | ~2,000 | 完整事件文档 |
| event_list_table | ~700 | N/A | 事件列表表格 |
| server_design_full | N/A | ~4,000 | 完整服务器设计 |
| server_event_table | ~800 | N/A | 事件处理表 + setup 描述 |
| renderer_design_full | N/A | ~4,500 | 完整 Renderer 设计 |
| renderer_client_events | ~1,200 | N/A | 客户端事件表 + 文本模板 |
| visualizer_design_full | N/A | ~4,000 | 完整 Visualizer 设计 |
| config_summary | ~500 | N/A | 可配置项章节 |
| User Input (游戏概念) | ~500 | ~500 | 典型游戏概念描述 |

### 3.2 各 Agent 总输入 Token 估算

| Agent | System | Cookbook | Reference | Context | User | **总输入** | 预计输出 |
|-------|--------|----------|-----------|---------|------|-----------|---------|
| 1.1 game_rule | 300 | 3,000 | 2,500 | 0 | 500 | **~6,300** | ~4,000 |
| 1.2 game_logic | 300 | 2,500 | 3,000 | 4,000 | 200 | **~10,000** | ~5,000 |
| 2.1 game_state | 300 | 2,200 | 2,500 | 3,800 | 200 | **~9,000** | ~3,000 |
| 2.2 game_events | 300 | 2,000 | 2,000 | 2,500 | 200 | **~7,000** | ~3,500 |
| 3.1 server | 400 | 4,500 | 3,500 | 3,200 | 200 | **~11,800** | ~5,000 |
| 3.2 renderer | 400 | 5,000 | 3,000 | 6,700 | 200 | **~15,300** | ~4,500 |
| 3.3 visualizer | 400 | 4,000 | 3,000 | 5,700 | 200 | **~13,300** | ~4,000 |
| 4.1 server_codegen | 400 | 2,000 | 6,700 | 11,500 | 200 | **~20,800** | ~8,000 |
| 4.2 renderer_codegen | 400 | 1,500 | 4,000 | 10,000 | 200 | **~16,100** | ~5,000 |
| 4.3 visualizer_codegen | 400 | 1,500 | 5,000 | 10,000 | 200 | **~17,100** | ~6,000 |
| 4.4 config_codegen | 300 | 2,000 | 1,500 | 1,300 | 200 | **~5,300** | ~1,500 |

所有 Agent 均在 128K 输入限制内，且留有充足余量。最坏情况 (server_codegen) 约 20.8K tokens，远低于限制。

### 3.3 总 Token 消耗估算

一次完整的 Pipeline 运行 (11 个 Agent，含 1 次重试)：

| 指标 | 估算值 |
|------|--------|
| 总输入 Token | ~120K |
| 总输出 Token | ~50K |
| 总 Token (含重试) | ~200K |
| 按 GPT-4o 定价 | ~$1.0 (输入) + $3.0 (输出) ≈ $4.0 |

---

## 四、上下文管理的高级场景

### 4.1 用户编辑后重新运行

用户在 checkpoint 处编辑了 `game_rule_doc`，需要重新运行后续所有步骤：

```python
# 更新 State 中的产出
app.update_state(config, {"game_rule_doc": edited_content}, as_node="game_rule")

# 从断点继续执行 (后续节点会自动使用更新后的 State)
app.invoke(None, config)
```

LangGraph 的 Checkpointer 会自动处理 State 的更新和后续节点的重新执行。

### 4.2 仅运行代码生成阶段

用户已有设计文档，只想生成代码：

```python
# CLI: game-maker generate --docs path/to/docs/ --output path/to/output/
initial_state = {
    "game_concept": "",
    "output_dir": output_dir,
    "game_rule_doc":    load_doc(docs_dir / "game_rule.md"),
    "game_logic_doc":   load_doc(docs_dir / "game_logic.md"),
    "game_state_doc":   load_doc(docs_dir / "game_state.md"),
    "game_events_doc":  load_doc(docs_dir / "game_events.md"),
    "server_design_doc":    load_doc(docs_dir / "server.md"),
    "renderer_design_doc":  load_doc(docs_dir / "renderer.md"),
    "visualizer_design_doc": load_doc(docs_dir / "visualizer.md"),
    # ...
}

# 编译不包含设计阶段的子图
codegen_graph = build_codegen_only_graph()
app = codegen_graph.compile(checkpointer=checkpointer)
app.invoke(initial_state, config)
```

### 4.3 单步运行

调试时只需运行单个 Agent：

```python
# CLI: game-maker run game_events --concept "..." --output docs/build/
# 只创建 game_events 对应的节点
agent = GameEventsAgent(llm=get_llm())
inputs = agent.format_inputs(state)
output = agent.build_chain().invoke(inputs)
```

### 4.4 重试策略

当校验失败时，Agent 内部已实现重试机制：

```python
for attempt in range(self.max_retries + 1):
    output = chain.invoke(inputs)
    valid, errors = self.validate_structure(output)
    if valid:
        break
    # 将错误反馈注入下一次调用
    inputs["validation_errors"] = format_errors(errors)
```

如果 Agent 重试耗尽后仍然校验失败：
1. 产出仍然保存 (用户可以手动编辑)
2. 错误信息记录到 `state["errors"]`
3. Pipeline 继续执行 (不阻塞后续步骤)
4. 用户可以在 checkpoint 处手动修正

---

## 五、Cookbook 和参考文档的加载

### 5.1 Cookbook 文档加载

```python
# utils/reference.py
from pathlib import Path

COOKBOOK_DIR = Path(__file__).parent.parent.parent / "docs" / "cookbook"
REFERENCE_DIR = Path(__file__).parent.parent.parent / "build-module" / "guess-number" / "docs" / "build"

GUIDANCE_MAP = {
    "game_rule":    COOKBOOK_DIR / "01-game-design" / "game_rule.md",
    "game_logic":   COOKBOOK_DIR / "01-game-design" / "game_logic.md",
    "game_state":   COOKBOOK_DIR / "02-state-events" / "game_state.md",
    "game_events":  COOKBOOK_DIR / "02-state-events" / "game_events.md",
    "server":       COOKBOOK_DIR / "03-interface-design" / "server.md",
    "renderer":     COOKBOOK_DIR / "03-interface-design" / "renderer.md",
    "visualizer":   COOKBOOK_DIR / "03-interface-design" / "visualizer.md",
}

def load_guidance(agent_name: str) -> str:
    """加载 Cookbook 指导文档原文"""
    path = GUIDANCE_MAP.get(agent_name)
    if path and path.exists():
        return path.read_text(encoding="utf-8")
    return ""

def load_reference(agent_name: str) -> str:
    """加载 Reference (guess-number) 参考文档"""
    # 设计文档参考
    doc_map = {
        "game_rule":       "game_rule.md",
        "game_logic":      "game_logic.md",
        "game_state":      "game_state.md",
        "game_events":     "game_events.md",
        "server":          "server.md",
        "renderer":        "renderer.md",
        "visualizer":      "visualizer.md",
    }
    
    if agent_name in doc_map:
        path = REFERENCE_DIR / doc_map[agent_name]
        if path.exists():
            return path.read_text(encoding="utf-8")
    
    # 代码参考
    code_map = {
        "server_codegen":    ("server.py", Path(__file__).parent.parent.parent / "build-module" / "guess-number"),
        "renderer_codegen":  ("renderer/renderer.py", Path(__file__).parent.parent.parent / "build-module" / "guess-number"),
    }
    
    if agent_name in code_map:
        filename, base_dir = code_map[agent_name]
        path = base_dir / filename
        if path.exists():
            return path.read_text(encoding="utf-8")
    
    return ""
```

### 5.2 技术规范注入

代码生成 Agent 需要注入额外的技术规范源码：

```python
# 技术规范文件路径
TECH_SPEC_FILES = {
    "game_interface": Path("python-package/aiga-bricks/aiga_bricks/game_interface.py"),
    "renderer_base":  Path("python-package/aiga-bricks/aiga_bricks/renderer_base.py"),
    "visualizer_type": Path("npm-package/aiga/types/src/visualizer.ts"),
    "game_config_spec": Path("docs/shared/game-config.md"),
}

def load_tech_spec(name: str) -> str:
    """加载技术规范源码"""
    path = TECH_SPEC_FILES.get(name)
    if path and path.exists():
        return path.read_text(encoding="utf-8")
    return ""
```

在代码生成 Agent 的 System Prompt 中使用：

```python
SYSTEM_PROMPT = """...
## GameInterface 接口定义
{game_interface_source}

## 参考实现
{reference_source}
"""
```