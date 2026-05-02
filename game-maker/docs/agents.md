# Agent 设计与 Prompt 策略

> 本文档详细描述 11 个 Agent 的设计：Prompt 构成、内部流程、输入输出定义。

---

## 一、Prompt 五层结构

每个 Agent 的 Prompt 由 5 个层次组成，按优先级从高到低：

```
┌─────────────────────────────────────────────┐
│  Layer 1: System Role Prompt                │  身份、任务、格式要求
├─────────────────────────────────────────────┤
│  Layer 2: Cookbook Guidance                 │  docs/cookbook/ 对应文档原文
├─────────────────────────────────────────────┤
│  Layer 3: Reference Example                │  guess-number 对应产出文档
├─────────────────────────────────────────────┤
│  Layer 4: Pipeline Context                  │  前序 Agent 产出 (全文 or 精简)
├─────────────────────────────────────────────┤
│  Layer 5: User Input                        │  用户的游戏概念描述
└─────────────────────────────────────────────┘
```

### 1.1 各层内容来源

| 层次 | 来源 | 处理方式 |
|------|------|----------|
| Layer 1 | 每个 Agent 硬编码的 system prompt | 始终全文 |
| Layer 2 | `docs/cookbook/` 对应章节 | 运行时加载，始终全文 |
| Layer 3 | `build-module/guess-number/docs/build/` 对应文件 | 运行时加载，始终全文 |
| Layer 4 | GameState 中前序产出 | 按依赖映射表决定全文或精简 |
| Layer 5 | 用户 CLI 输入 | 始终全文 |

### 1.2 Layer 2: Cookbook Guidance 映射

```python
GUIDANCE_MAP = {
    "game_rule":    "01-game-design/game_rule.md",
    "game_logic":   "01-game-design/game_logic.md",
    "game_state":   "02-state-events/game_state.md",
    "game_events":  "02-state-events/game_events.md",
    "server":       "03-interface-design/server.md",
    "renderer":     "03-interface-design/renderer.md",
    "visualizer":   "03-interface-design/visualizer.md",
}
```

### 1.3 Layer 3: Reference Example 映射

```python
REFERENCE_MAP = {
    "game_rule":       "build-module/guess-number/docs/build/game_rule.md",
    "game_logic":      "build-module/guess-number/docs/build/game_logic.md",
    "game_state":      "build-module/guess-number/docs/build/game_state.md",
    "game_events":     "build-module/guess-number/docs/build/game_events.md",
    "server":          "build-module/guess-number/docs/build/server.md",
    "renderer":        "build-module/guess-number/docs/build/renderer.md",
    "visualizer":      "build-module/guess-number/docs/build/visualizer.md",
    "server_codegen":  "build-module/guess-number/server.py",
    "renderer_codegen":"build-module/guess-number/renderer/renderer.py",
}
```

### 1.4 Prompt 组装格式

以 `GameEventsAgent` 为例：

```
[System Message]
你是一位游戏系统设计工程师，精通游戏事件系统的设计与规范...

[Human Message]
## 设计指南（必须遵循）

{guidance}

## 参考示例

以下是一个实际游戏（猜数字 Pro Plus）的对应文档：

{reference}

## 前序产出

### 游戏概念
{game_concept}

### 游戏规则精要
{game_rule_summary}

### 动作提取表（来自运行逻辑拆解）
{action_table}

### 游戏状态结构
{state_structure}

---

请根据以上信息，产出完整的《游戏事件设计文档》(game_events.md)。

{validation_errors}
```

---

## 二、BaseAgent 抽象基类

```python
from abc import ABC, abstractmethod
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from pathlib import Path

class BaseAgent(ABC):
    output_key: str           # GameState 中的键名，如 "game_rule_doc"
    output_filename: str     # 保存文件名，如 "game_rule.md"
    max_retries: int = 2     # 校验失败重试次数
    
    def __init__(self, llm: ChatOpenAI):
        self.llm = llm
    
    @abstractmethod
    def get_system_prompt(self) -> str:
        """Layer 1: 返回系统角色 Prompt"""
        pass
    
    @abstractmethod
    def get_prompt_template(self) -> ChatPromptTemplate:
        """返回完整的 ChatPromptTemplate (包含 Layer 1-5 占位符)"""
        pass
    
    @abstractmethod
    def format_inputs(self, state: dict) -> dict:
        """从 GameState 中提取并组装此 Agent 需要的输入"""
        pass
    
    def build_chain(self):
        """构建 LCEL chain"""
        return self.get_prompt_template() | self.llm | StrOutputParser()
    
    def validate_structure(self, output: str) -> tuple[bool, list[str]]:
        """
        校验产出文档结构完整性。
        子类应覆盖此方法，使用对应的 Schema 类。
        """
        return True, []  # 默认实现，不校验
    
    def save(self, output: str, state: dict) -> None:
        """将产出写入文件"""
        output_dir = Path(state["output_dir"])
        docs_dir = output_dir / "docs" / "build"
        docs_dir.mkdir(parents=True, exist_ok=True)
        (docs_dir / self.output_filename).write_text(output, encoding="utf-8")
    
    def run(self, state: dict) -> dict:
        """
        执行 Agent 的完整流程:
        1. 组装输入
        2. LLM 生成 (+ 重试)
        3. Schema 校验
        4. 写入文件
        5. 返回 State 更新
        """
        inputs = self.format_inputs(state)
        chain = self.build_chain()
        
        last_errors = []
        for attempt in range(self.max_retries + 1):
            # 注入校验错误反馈 (如果有)
            if last_errors:
                inputs["validation_errors"] = (
                    f"上一次生成的文档有以下问题，请修正：\n"
                    + "\n".join(f"- {e}" for e in last_errors)
                )
            else:
                inputs["validation_errors"] = ""
            
            # LLM 生成
            output = chain.invoke(inputs)
            
            # Schema 校验
            valid, errors = self.validate_structure(output)
            if valid:
                self.save(output, state)
                return {self.output_key: output}
            
            last_errors = errors
        
        # 重试耗尽，返回带错误的产出
        self.save(output, state)  # 仍然保存，用户可以手动编辑
        all_errors = state.get("errors", []) + [
            f"{self.output_key}: 校验未通过 - {'; '.join(last_errors)}"
        ]
        return {self.output_key: output, "errors": all_errors}
```

---

## 三、7 个设计文档 Agent

### 3.1 GameRuleAgent (阶段 1.1)

**产出**: `game_rule.md`
**GameState 键**: `game_rule_doc`

**System Prompt 要点**:
- 身份: 资深游戏设计师
- 任务: 根据游戏概念产出完整的《游戏规则文档》
- 格式要求: 必须包含 8 个章节 (游戏目标/参与人数/流程/结束条件/规则/特殊规则/可配置项/术语表)
- 约束: 规则必须无歧义、可判定、可程序化

**前序依赖**: 无
**format_inputs**:
```python
def format_inputs(self, state: dict) -> dict:
    return {
        "guidance": load_guidance("game_rule"),
        "reference": load_reference("game_rule"),
        "game_concept": state["game_concept"],
        "validation_errors": "",
    }
```

---

### 3.2 GameLogicAgent (阶段 1.2)

**产出**: `game_logic.md`
**GameState 键**: `game_logic_doc`

**System Prompt 要点**:
- 身份: 游戏系统架构师
- 任务: 将游戏规则转化为可编程的逻辑步骤
- 核心产出: 状态机设计 + 动作提取表
- 约束: 必须包含 Mermaid 状态图、动作提取表

**前序依赖**:
| 依赖项 | 注入方式 |
|--------|----------|
| `game_rule_doc` | 全文 |

**format_inputs**:
```python
def format_inputs(self, state: dict) -> dict:
    return {
        "guidance": load_guidance("game_logic"),
        "reference": load_reference("game_logic"),
        "game_concept": state["game_concept"],
        "game_rule_doc": state["game_rule_doc"],  # 全文
        "validation_errors": "",
    }
```

---

### 3.3 GameStateAgent (阶段 2.1)

**产出**: `game_state.md`
**GameState 键**: `game_state_doc`

**System Prompt 要点**:
- 身份: 游戏数据架构师
- 任务: 设计游戏状态的完整数据结构
- 核心产出: 完整状态结构 (JSON 示例) + 客户端状态 + 玩家视图
- 约束: 状态结构必须与 game_logic.md 中的动作提取表一致

**前序依赖**:
| 依赖项 | 注入方式 |
|--------|----------|
| `game_rule_doc` | 精简版 (extract_game_rule_summary) |
| `game_logic_doc` | 全文 |

---

### 3.4 GameEventsAgent (阶段 2.2)

**产出**: `game_events.md`
**GameState 键**: `game_events_doc`

**System Prompt 要点**:
- 身份: 游戏事件系统设计师
- 任务: 统计并命名所有游戏事件，定义事件结构
- 核心产出: 事件列表表 (C2S/S2C) + 事件数据结构
- 约束: 发送时机必须与 game_logic.md 中的动作提取对应

**前序依赖**:
| 依赖项 | 注入方式 |
|--------|----------|
| `game_rule_doc` | 精简版 |
| `game_logic_doc` | 精简版 (仅动作提取表) |
| `game_state_doc` | 全文 |

---

### 3.5 ServerDesignAgent (阶段 3.1)

**产出**: `server.md`
**GameState 键**: `server_design_doc`

**System Prompt 要点**:
- 身份: 游戏服务器架构师
- 任务: 设计游戏服务器端的接口实现
- 核心产出: 类结构 + 事件处理表 + 方法设计
- 必须遵循: GameInterface 报基类接口规范
- 约束: 推荐范式1 (状态优先)

**前序依赖**:
| 依赖项 | 注入方式 |
|--------|----------|
| `game_logic_doc` | 精简版 (仅动作提取表) |
| `game_state_doc` | 精简版 (仅状态结构) |
| `game_events_doc` | 全文 |

**特殊**: 注入 GameInterface 源码作为技术规范参考。

---

### 3.6 RendererAgent (阶段 3.2)

**产出**: `renderer.md`
**GameState 键**: `renderer_design_doc`

**System Prompt 要点**:
- 身份: 游戏客户端架构师
- 任务: 设计 Python Renderer (状态过滤 + 自然语言渲染 + 事件转换)
- 核心产出: 客户端事件表 + 文本模板 + 事件处理表 + 动作处理表
- 必须遵循: RendererBase 基类接口规范
- 约束: 客户端事件与服务端事件的映射必须与 game_events.md 一致

**前序依赖**:
| 依赖项 | 注入方式 |
|--------|----------|
| `game_state_doc` | 全文 |
| `game_events_doc` | 全文 |
| `server_design_doc` | 精简版 (仅事件处理表) |

**特殊**: 注入 RendererBase 源码作为技术规范参考。

---

### 3.7 VisualizerAgent (阶段 3.3)

**产出**: `visualizer.md`
**GameState 键**: `visualizer_design_doc`

**System Prompt 要点**:
- 身份: 游戏前端开发者
- 任务: 设计前端 Visualizer
- 核心产出: 类结构 + 事件处理表 + 用户操作表 + UI 布局 + 样式规范
- 必须遵循: VisualizerInstance 接口规范
- 约束: 必须支持玩家模式和观战模式

**前序依赖**:
| 依赖项 | 注入方式 |
|--------|----------|
| `game_state_doc` | 全文 |
| `game_events_doc` | 全文 |
| `server_design_doc` | 精简版 |
| `renderer_design_doc` | 精简版 (仅客户端事件表) |

**特殊**: 注入 VisualizerInstance TypeScript 类型定义。

---

## 四、4 个代码生成 Agent

代码生成 Agent 与设计文档 Agent 有两个关键区别：

1. **需要注入技术规范源码** (GameInterface、RendererBase、VisualizerInstance 接口)
2. **产出是多文件代码**，需要解析拆分

### 4.1 ServerCodegen (阶段 4.1)

**产出**: `game.py`, `state.py`, `types.py`, `__init__.py`

**额外注入**:
| 内容 | 来源 |
|------|------|
| GameInterface 源码 | `python-package/aiga-bricks/aiga_bricks/game_interface.py` |
| guess-number server.py | `build-module/guess-number/server.py` (全文) |

**前序依赖**:
| 依赖项 | 注入方式 |
|--------|----------|
| `server_design_doc` | 全文 |
| `game_state_doc` | 全文 |
| `game_events_doc` | 全文 |
| `game_logic_doc` | 精简版 (仅动作提取表) |

**输出格式约定**:
```
请按文件顺序输出，每个文件用 ```python 标记：
# filename: types.py
...

# filename: state.py
...

# filename: game.py
...

# filename: __init__.py
...
```

---

### 4.2 RendererCodegen (阶段 4.2)

**产出**: `renderer/__init__.py`, `renderer/renderer.py`

**额外注入**:
| 内容 | 来源 |
|------|------|
| RendererBase 源码 | `python-package/aiga-bricks/aiga_bricks/renderer_base.py` |
| guess-number renderer | `build-module/guess-number/renderer/renderer.py` (全文) |

**前序依赖**:
| 依赖项 | 注入方式 |
|--------|----------|
| `renderer_design_doc` | 全文 |
| `game_state_doc` | 全文 |
| `game_events_doc` | 全文 |

---

### 4.3 VisualizerCodegen (阶段 4.3)

**产出**: `{game_name}-visualizer/` 项目文件

**额外注入**:
| 内容 | 来源 |
|------|------|
| VisualizerInstance 类型 | `npm-package/aiga/types/src/visualizer.ts` |
| guess-number visualizer | `build-module/guess-number/guess-number-visualizer/src/` |

**前序依赖**:
| 依赖项 | 注入方式 |
|--------|----------|
| `visualizer_design_doc` | 全文 |
| `game_state_doc` | 全文 |
| `game_events_doc` | 全文 |

**特殊**: 需要用户选择技术选型 (原生 JS / Vue 3)。

---

### 4.4 ConfigCodegen (阶段 4.4)

**产出**: `game.json`

**注入**:
| 内容 | 来源 |
|------|------|
| game.json 配置规范 | `docs/shared/game-config.md` |
| guess-number game.json | `build-module/guess-number/game.json` |

**前序依赖**:
| 依赖项 | 注入方式 |
|--------|----------|
| `game_rule_doc` | 精简版 (仅可配置项) |
| `server_design_doc` | 精简版 (仅 setup 方法) |

---

## 五、Agent 内部流程 (统一)

```
  ┌──────────────┐
  │ 1. format_inputs │  从 State 提取 + 加载 guidance/reference
  └──────┬───────┘
         ▼
  ┌──────────────┐
  │ 2. LLM 生成  │  ChatPromptTemplate | ChatOpenAI | StrOutputParser
  └──────┬───────┘
         ▼
  ┌──────────────┐
  │ 3. Schema校验 │  validate_structure(output) → (valid, errors)
  └──────┬───────┘
         │
    ┌────┴────┐
    │ valid?  │
    ├──Yes────┼──→ 4. 写入文件 → 5. 返回 State 更新
    │         │
    └──No─────┼──→ 注入错误反馈到 inputs["validation_errors"]
              │    重试 (最多 max_retries 次)
              │
    ┌─────────┴────────┐
    │ 重试耗尽          │
    │ 保存产出 + 记录错误 │
    └──────────────────┘
```

### 校验失败时的 Prompt 反馈格式

```python
inputs["validation_errors"] = (
    "上一次生成的文档有以下问题，请修正：\n"
    "- 缺失必要章节: 事件详细设计\n"
    "- 缺失必要表格列: 发送时机\n"
    "请确保产出文档包含所有必要内容。"
)
```

---

## 六、代码生成 Agent 的多文件输出解析

```python
# utils/code_parser.py
import re

def parse_multi_file_output(raw: str) -> dict[str, str]:
    """从 LLM 输出中解析出多个文件"""
    files = {}
    
    # 模式1: 显式文件名注释
    # ```python
    # # filename: types.py
    # ...
    # ```
    pattern1 = r"```python\s*\n#\s*(?:filename:\s*)?(\w+\.py)\s*\n(.*?)```"
    for match in re.finditer(pattern1, raw, re.DOTALL):
        filename = match.group(1)
        content = match.group(2)
        files[filename] = content
    
    if files:
        return files
    
    # 模式2: 文件名标题行
    # ### types.py
    # ```python
    # ...
    # ```
    pattern2 = r"###\s*(\w+\.py)\s*\n```python\s*\n(.*?)```"
    for match in re.finditer(pattern2, raw, re.DOTALL):
        filename = match.group(1)
        content = match.group(2)
        files[filename] = content
    
    if files:
        return files
    
    # 模式3: 整个输出作为单文件
    code_blocks = re.findall(r"```python\s*\n(.*?)```", raw, re.DOTALL)
    if code_blocks:
        files["game.py"] = code_blocks[0]
    
    return files
```

### game.json 的特殊处理

game.json 不是 Python 代码，而是 JSON。Prompt 要求 LLM 直接输出 JSON：

```python
def parse_game_json_output(raw: str) -> dict:
    """从 LLM 输出中提取 JSON"""
    # 尝试从 ```json 代码块中提取
    json_match = re.search(r"```json\s*\n(.*?)```", raw, re.DOTALL)
    if json_match:
        return json.loads(json_match.group(1))
    
    # 尝试直接解析
    return json.loads(raw)
```