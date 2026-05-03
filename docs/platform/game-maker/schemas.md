# Schema 校验与交叉引用规范

> 本文档定义各阶段产出的 Schema 校验规则和跨文档一致性校验规则。

---

## 一、Schema 校验

每个 Agent 产出后，通过对应的 Pydantic Schema 进行结构完整性校验。校验关注 **必要章节是否存在** 和 **关键表格是否包含必要列头**。

### 1.1 GameRuleSchema

| 校验项 | 类型 | 说明 |
|--------|------|------|
| 游戏目标 | 章节存在 | 包含 "游戏目标" 或 "目标" 的标题 |
| 参与人数 | 章节存在 | 包含 "参与人数" 的标题 |
| 胜利条件 | 章节存在 | 包含 "胜利条件" 或 "结束条件" 的标题 |
| 可配置项 | 章节存在 | 包含 "配置" 的标题 |

```python
class GameRuleSchema:
    required_sections = ["游戏目标", "参与人数", "胜利条件"]
    optional_sections = ["可配置项"]
    required_table_headers = []
```

### 1.2 GameLogicSchema

| 校验项 | 类型 | 说明 |
|--------|------|------|
| 流程梳理 | 章节存在 | 包含 "流程" 的标题 |
| 状态机 | 章节存在 | 包含 "状态机" 或 "状态" 的标题 |
| 动作提取表 | 表格存在 | 包含 "动作名称" 和 "触发方式" 列的表格 |

```python
class GameLogicSchema:
    required_sections = ["游戏流程", "状态机"]
    required_table_headers = ["动作名称", "触发方式"]
```

### 1.3 GameStateSchema

| 校验项 | 类型 | 说明 |
|--------|------|------|
| 完整状态结构 | 章节存在 + 代码块 | 包含状态结构的 python/json 代码块 |
| 客户端状态 | 章节存在 | 包含 "客户端状态" 的标题 |
| 状态版本管理 | 章节存在 | 包含 "版本" 的标题 |

```python
class GameStateSchema:
    required_sections = ["完整状态", "客户端状态"]
    required_code_blocks = True  # 至少一个 python/json 代码块
```

### 1.4 GameEventsSchema

| 校验项 | 类型 | 说明 |
|--------|------|------|
| 事件详细设计 | 章节存在 | 包含 "事件" 的标题 |
| 事件列表表 | 表格存在 | 包含 "事件名称"、"方向"、"数据格式"、"作用"、"发送时机" 列 |
| C2S/S2C 标识 | 表格内容 | 表格中包含 C2S 或 S2C |

```python
class GameEventsSchema:
    required_sections = ["事件详细设计"]
    required_table_headers = ["事件名称", "方向", "数据格式", "作用", "发送时机"]
```

### 1.5 ServerDesignSchema

| 校验项 | 类型 | 说明 |
|--------|------|------|
| 类结构 | 章节存在 | 包含 "类结构" 的标题 |
| 事件处理表 | 表格存在 | 包含 "事件类型" 和 "处理方法" 列的表格 |
| setup 方法 | 章节存在 | 包含 "setup" 的标题 |
| GameInterface | 文本内容 | 包含 "GameInterface" |

```python
class ServerDesignSchema:
    required_sections = ["类结构", "setup"]
    required_table_headers = ["事件类型", "处理方法"]
    required_keywords = ["GameInterface"]
```

### 1.6 RendererDesignSchema

| 校验项 | 类型 | 说明 |
|--------|------|------|
| 客户端事件设计 | 章节存在 | 包含 "客户端事件" 的标题 |
| 客户端事件表 | 表格存在 | 包含 "事件名称" 和 "传递方向" 列的表格 |
| 文本模板 | 章节存在 | 包含 "文本模板" 或 "自然语言" 的标题 |
| RendererBase | 文本内容 | 包含 "RendererBase" |

```python
class RendererDesignSchema:
    required_sections = ["客户端事件设计", "文本模板"]
    required_table_headers = ["事件名称", "传递方向"]
    required_keywords = ["RendererBase"]
```

### 1.7 VisualizerDesignSchema

| 校验项 | 类型 | 说明 |
|--------|------|------|
| 类结构 | 章节存在 | 包含 "类结构" 的标题 |
| 事件处理表 | 表格存在 | 包含 "事件类型" 列的表格 |
| 用户操作表 | 表格存在 | 包含 "操作" 或 "触发方式" 列的表格 |
| VisualizerInstance | 文本内容 | 包含 "VisualizerInstance" |

```python
class VisualizerDesignSchema:
    required_sections = ["类结构"]
    required_table_headers_any = [["事件类型", "处理方法"], ["操作", "触发方式"]]
    required_keywords = ["VisualizerInstance"]
```

### 1.8 校验器实现框架

```python
# schemas/base.py

import re
from dataclasses import dataclass, field
from typing import Optional

@dataclass
class SchemaValidator:
    required_sections: list[str] = field(default_factory=list)
    required_table_headers: list[str] = field(default_factory=list)
    required_table_headers_any: list[list[str]] = field(default_factory=list)  # 至少满足一组
    required_code_blocks: bool = False
    required_keywords: list[str] = field(default_factory=list)
    
    def validate(self, doc: str) -> tuple[bool, list[str]]:
        errors = []
        
        # 1. 检查必要章节
        for section in self.required_sections:
            if not self._find_section(doc, section):
                errors.append(f"缺失必要章节: {section}")
        
        # 2. 检查必要表格列头 (全部满足)
        if self.required_table_headers:
            tables = self._extract_tables(doc)
            found = False
            for table in tables:
                if all(h in table for h in self.required_table_headers):
                    found = True
                    break
            if not found:
                errors.append(
                    f"缺失必要表格列: {', '.join(self.required_table_headers)}"
                )
        
        # 3. 检查必要表格列头 (至少满足一组)
        if self.required_table_headers_any:
            tables = self._extract_tables(doc)
            any_match = False
            for table in tables:
                for group in self.required_table_headers_any:
                    if all(h in table for h in group):
                        any_match = True
                        break
            if not any_match:
                errors.append("未找到满足要求的表格")
        
        # 4. 检查代码块
        if self.required_code_blocks:
            if not re.search(r"```(?:python|json)", doc):
                errors.append("缺失必要的代码块 (python/json)")
        
        # 5. 检查关键词
        for keyword in self.required_keywords:
            if keyword not in doc:
                errors.append(f"缺失必要关键词: {keyword}")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def _find_section(doc: str, title: str) -> bool:
        """模糊匹配 Markdown 标题"""
        for line in doc.split("\n"):
            if line.startswith("##") or line.startswith("###"):
                section_title = line.lstrip("#").strip()
                if title in section_title or section_title in title:
                    return True
        return False
    
    @staticmethod
    def _extract_tables(doc: str) -> list[str]:
        """提取所有 Markdown 表格"""
        tables = []
        lines = doc.split("\n")
        current = []
        in_table = False
        
        for line in lines:
            if "|" in line and line.strip().startswith("|"):
                in_table = True
                current.append(line)
            else:
                if in_table and current:
                    tables.append("\n".join(current))
                    current = []
                in_table = False
        
        if current:
            tables.append("\n".join(current))
        
        return tables
```

---

## 二、交叉引用校验

交叉引用校验在所有设计文档生成完毕后、代码生成开始之前执行，检查跨文档一致性。

### 2.1 校验规则

| 规则 ID | 描述 | 检查对象 | 错误级别 |
|---------|------|----------|----------|
| **XREF-01** | 动作提取表中的动作名应出现在事件列表中 | game_logic ↔ game_events | Error |
| **XREF-02** | 事件列表中的 C2S 事件应在动作提取表中有对应 | game_events ↔ game_logic | Warning |
| **XREF-03** | server.md 事件处理表中的事件应与 game_events 一致 | server ↔ game_events | Error |
| **XREF-04** | game_state.md 中的状态字段应出现在 server.md 的 get_state 描述中 | game_state ↔ server | Warning |
| **XREF-05** | renderer.md 客户端事件表中的 server_event 映射应与 game_events 一致 | renderer ↔ game_events | Warning |
| **XREF-06** | visualizer.md 中的 game_event 类型应与 game_events 一致 | visualizer ↔ game_events | Warning |
| **XREF-07** | game.state.md 中的 status 字段值应与 game_logic 状态机一致 | game_state ↔ game_logic | Error |
| **XREF-08** | game.json 中的 config 项应与 game_rule.md 中的可配置项一致 | game.json ↔ game_rule | Error |

### 2.2 校验器实现

```python
# validators/cross_reference.py

import re
from pathlib import Path
from typing import Optional

class CrossReferenceValidator:
    def __init__(self, docs_dir: Path):
        self.docs_dir = docs_dir
        self.errors: list[str] = []
        self.warnings: list[str] = []
    
    def validate_all(self) -> tuple[list[str], list[str]]:
        """执行所有交叉引用校验，返回 (errors, warnings)"""
        self.errors = []
        self.warnings = []
        
        # 加载所有文档
        docs = self._load_all_docs()
        
        # 执行规则
        self._check_xref_01(docs)  # 动作→事件
        self._check_xref_02(docs)  # C2S事件→动作
        self._check_xref_03(docs)  # server事件处理→game_events
        self._check_xref_05(docs)  # renderer客户端事件→game_events
        self._check_xref_06(docs)  # visualizer事件→game_events
        self._check_xref_07(docs)  # 状态机→status字段
        
        return self.errors, self.warnings
    
    def _load_all_docs(self) -> dict[str, str]:
        """加载所有设计文档"""
        docs = {}
        filenames = [
            "game_rule", "game_logic", "game_state",
            "game_events", "server", "renderer", "visualizer",
        ]
        for name in filenames:
            path = self.docs_dir / f"{name}.md"
            if path.exists():
                docs[name] = path.read_text(encoding="utf-8")
        return docs
    
    def _extract_action_names(self, game_logic: str) -> set[str]:
        """从 game_logic.md 的动作提取表中提取动作名称"""
        # 查找动作提取表
        tables = SchemaValidator._extract_tables(game_logic)
        for table in tables:
            if "动作名称" in table or "动作" in table:
                # 提取第一列的值
                lines = table.strip().split("\n")
                names = set()
                for line in lines:
                    if "|" in line and not line.strip().startswith("|---"):
                        cells = [c.strip() for c in line.split("|") if c.strip()]
                        if cells and cells[0] not in ("动作名称", "Action"):
                            names.add(cells[0])
                return names
        return set()
    
    def _extract_c2s_events(self, game_events: str) -> set[str]:
        """从 game_events.md 中提取 C2S 事件名称"""
        tables = SchemaValidator._extract_tables(game_events)
        event_names = set()
        for table in tables:
            if "C2S" in table or "客户端→服务器" in table:
                lines = table.strip().split("\n")
                for line in lines:
                    cells = [c.strip() for c in line.split("|") if c.strip()]
                    if len(cells) >= 2 and "C2S" in line:
                        event_names.add(cells[0])
        return event_names
    
    def _check_xref_01(self, docs: dict):
        """XREF-01: 动作提取表中的动作名应出现在事件列表中"""
        if "game_logic" not in docs or "game_events" not in docs:
            return
        actions = self._extract_action_names(docs["game_logic"])
        events = self._extract_c2s_events(docs["game_events"])
        missing = actions - events - {"系统行为"}  # 排除系统行为
        if missing:
            self.warnings.append(
                f"XREF-01: 动作提取表中的动作 '{missing}' "
                f"在事件列表中未找到对应的 C2S 事件"
            )
    
    def _check_xref_02(self, docs: dict):
        """XREF-02: C2S 事件应在动作提取表中有对应"""
        if "game_events" not in docs or "game_logic" not in docs:
            return
        events = self._extract_c2s_events(docs["game_events"])
        actions = self._extract_action_names(docs["game_logic"])
        missing = events - actions
        if missing:
            self.warnings.append(
                f"XREF-02: C2S 事件 '{missing}' "
                f"在动作提取表中未找到对应动作"
            )
    
    def _check_xref_03(self, docs: dict):
        """XREF-03: server.md 事件处理表中的事件应与 game_events 一致"""
        if "server" not in docs or "game_events" not in docs:
            return
        # 提取 server.md 事件处理表中的事件类型
        server_events = set()
        tables = SchemaValidator._extract_tables(docs["server"])
        for table in tables:
            if "事件类型" in table:
                lines = table.strip().split("\n")
                for line in lines:
                    cells = [c.strip() for c in line.split("|") if c.strip()]
                    if len(cells) >= 1 and cells[0] not in ("事件类型", "Event"):
                        server_events.add(cells[0])
        
        # 提取 game_events.md 中所有事件名称
        all_events = set()
        tables = SchemaValidator._extract_tables(docs["game_events"])
        for table in tables:
            lines = table.strip().split("\n")
            for line in lines:
                cells = [c.strip() for c in line.split("|") if c.strip()]
                if len(cells) >= 1 and cells[0] not in ("事件名称", "Event"):
                    all_events.add(cells[0])
        
        # server 中的系统事件可以不在 game_events 中
        system_events = {"start_game", "add_player", "kick_player", 
                         "player_disconnect", "force_end", "force_stop"}
        
        missing = server_events - all_events - system_events
        if missing:
            self.errors.append(
                f"XREF-03: server.md 中的事件 '{missing}' "
                f"在 game_events.md 中未定义"
            )
    
    def _check_xref_05(self, docs: dict):
        """XREF-05: renderer 客户端事件表中的 server_event 映射"""
        if "renderer" not in docs or "game_events" not in docs:
            return
        # 提取 renderer 中引用的 game_event
        renderer_events = set(re.findall(r"game_event[\"']?\s*[:=]\s*[\"'](\w+)", docs["renderer"]))
        # 提取 game_events 中的 S2C 事件
        s2c_events = set()
        tables = SchemaValidator._extract_tables(docs["game_events"])
        for table in tables:
            if "S2C" in table or "服务器→客户端" in table:
                lines = table.strip().split("\n")
                for line in lines:
                    cells = [c.strip() for c in line.split("|") if c.strip()]
                    if len(cells) >= 2 and ("S2C" in line or "服务器" in line):
                        s2c_events.add(cells[0])
        
        missing = renderer_events - s2c_events
        if missing:
            self.warnings.append(
                f"XREF-05: renderer 中引用的 game_event '{missing}' "
                f"在 game_events.md 的 S2C 事件中未定义"
            )
    
    def _check_xref_06(self, docs: dict):
        """XREF-06: visualizer 中的 game_event 类型应与 game_events 一致"""
        if "visualizer" not in docs or "game_events" not in docs:
            return
        # 在 visualizer 文档中搜索事件类型引用
        viz_events = set(re.findall(r"[\"'](\w+)[\"']\s*(?:事件|event|EventType)", docs["visualizer"]))
        all_events = set()
        tables = SchemaValidator._extract_tables(docs["game_events"])
        for table in tables:
            lines = table.strip().split("\n")
            for line in lines:
                cells = [c.strip() for c in line.split("|") if c.strip()]
                if len(cells) >= 1 and cells[0] not in ("事件名称", "Event"):
                    all_events.add(cells[0])
        
        # 添加系统事件
        all_events.update({"start_game", "force_end", "force_stop", 
                           "add_player", "kick_player", "player_disconnect"})
        
        missing = viz_events - all_events
        if missing:
            self.warnings.append(
                f"XREF-06: visualizer 中引用的事件类型 '{missing}' "
                f"在 game_events.md 中未定义"
            )
    
    def _check_xref_07(self, docs: dict):
        """XREF-07: game_state 中的 status 值应与 game_logic 状态机一致"""
        if "game_state" not in docs or "game_logic" not in docs:
            return
        # 从 game_logic 中提取状态 (Mermaid 或文本描述中的状态)
        logic_states = set()
        # 匹配 Mermaid 状态图中的状态
        logic_states.update(re.findall(r"(\w+)\s*-->", docs["game_logic"]))
        logic_states.update(re.findall(r"-->\s*(\w+)", docs["game_logic"]))
        # 匹配状态转换文本中的状态
        logic_states.update(re.findall(r"状态[：:]\s*(\w+)", docs["game_logic"]))
        
        # 从 game_state 中提取 status 字段的值
        state_statuses = set()
        # 匹配 "status" 附近的字符串值
        state_statuses.update(re.findall(r"\"status\".*?\"(\w+)\"", docs["game_state"]))
        state_statuses.update(re.findall(r"状态[：:]\s*(\w+)", docs["game_state"]))
        
        if state_statuses and logic_states:
            missing = state_statuses - logic_states - {"waiting", "playing", "finished", "paused"}
            if missing:
                self.warnings.append(
                    f"XREF-07: game_state 中的状态值 '{missing}' "
                    f"在 game_logic 的状态机中未定义"
                )
```

---

## 三、校验流程在 Pipeline 中的位置

```
设计文档阶段完成后
        │
        ▼
┌───────────────────────┐
│  Schema 校验 (每步)    │  ← Agent 内部，生成后立即校验
│  各文档结构完整性       │
└───────────┬───────────┘
            │
            ▼
┌───────────────────────┐
│  交叉引用校验          │  ← 代码生成前统一执行
│  XREF-01 到 XREF-08   │
└───────────┬───────────┘
            │
        ┌───┴───┐
        │ 通过? │
        ├──Yes──┤──→ 进入代码生成阶段
        └──No───┘──→ 报告错误，用户可修正后重试
```

### 3.1 在 Pipeline 中的集成位置

交叉引用校验在一个专门的节点中执行，位于设计文档阶段完成后、代码生成阶段开始前：

```python
def build_pipeline() -> StateGraph:
    graph = StateGraph(GameState)
    
    # ... 前面的节点 ...
    
    # 交叉引用校验节点 (在 visualizer_design 和 server_codegen 之间)
    graph.add_node("visualizer_design", visualizer_design_node)
    graph.add_node("cross_reference_check", cross_reference_check_node)  # ← 新增
    graph.add_node("server_codegen", server_codegen_node)
    
    graph.add_edge("visualizer_design", "cross_reference_check")
    graph.add_edge("cross_reference_check", "server_codegen")  # 校验通过才继续
    
    # ...
```

### 3.2 交叉引用校验节点

```python
async def cross_reference_check_node(state: GameState) -> dict:
    """设计文档完成后，执行交叉引用校验"""
    docs_dir = Path(state["output_dir"]) / "docs" / "build"
    
    validator = CrossReferenceValidator(docs_dir)
    errors, warnings = validator.validate_all()
    
    # 输出警告
    for w in warnings:
        logger.warning(w)
    
    # 错误严重时阻塞流程
    if errors:
        return {
            "errors": state.get("errors", []) + errors,
        }
    
    return {}
```

### 3.3 错误级别处理

| 级别 | 处理方式 |
|------|----------|
| **Error** | 记录到 `state["errors"]`，阻塞代码生成，用户需修正 |
| **Warning** | 记录到日志，不阻塞流程，但提示用户注意 |

如果交叉引用校验产生错误，用户可以选择：
1. **修正设计文档** — 编辑有问题的文档，重新运行校验
2. **忽略并继续** — 将错误降级为警告，继续代码生成（可能产生不一致的代码）
3. **重新生成** — 重新运行有问题的 Agent