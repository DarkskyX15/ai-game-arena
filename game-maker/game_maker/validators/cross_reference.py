"""Cross-reference validation across design documents."""

import re
from pathlib import Path

from game_maker.schemas.base import SchemaValidator


class CrossReferenceValidator:
    def __init__(self, docs_dir: Path):
        self.docs_dir = docs_dir
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self._docs: dict[str, str] = {}

    def validate_all(self) -> tuple[list[str], list[str]]:
        self.errors = []
        self.warnings = []
        docs = self._load_all_docs()
        if not docs:
            self.warnings.append("未找到设计文档，跳过交叉引用校验")
            return self.errors, self.warnings

        self._check_xref_01(docs)
        self._check_xref_02(docs)
        self._check_xref_03(docs)
        self._check_xref_05(docs)
        self._check_xref_06(docs)
        self._check_xref_07(docs)
        return self.errors, self.warnings

    def _load_all_docs(self) -> dict[str, str]:
        if self._docs:
            return self._docs
        filenames = [
            "game_rule", "game_logic", "game_state",
            "game_events", "server", "renderer", "visualizer",
        ]
        for name in filenames:
            path = self.docs_dir / f"{name}.md"
            if path.exists():
                self._docs[name] = path.read_text(encoding="utf-8")
        return self._docs

    def _extract_action_names(self, game_logic: str) -> set[str]:
        tables = SchemaValidator._extract_tables(game_logic)
        names: set[str] = set()
        for table in tables:
            if "动作名称" in table or "触发方式" in table:
                lines = table.strip().split("\n")
                for line in lines:
                    cells = [c.strip() for c in line.split("|") if c.strip()]
                    if cells and cells[0] not in ("动作名称", "Action", "---"):
                        names.add(cells[0])
        return names

    def _extract_c2s_events(self, game_events: str) -> set[str]:
        event_names: set[str] = set()
        tables = SchemaValidator._extract_tables(game_events)
        for table in tables:
            lines = table.strip().split("\n")
            for line in lines:
                cells = [c.strip() for c in line.split("|") if c.strip()]
                if len(cells) >= 2 and ("C2S" in line or "客户端→服务器" in line) and cells[0] not in ("事件名称", "Event", "---"):
                    event_names.add(cells[0])
        return event_names

    def _extract_all_event_names(self, game_events: str) -> set[str]:
        names: set[str] = set()
        tables = SchemaValidator._extract_tables(game_events)
        for table in tables:
            lines = table.strip().split("\n")
            for line in lines:
                cells = [c.strip() for c in line.split("|") if c.strip()]
                if len(cells) >= 1 and cells[0] not in ("事件名称", "Event", "---"):
                    names.add(cells[0])
        return names

    def _check_xref_01(self, docs: dict):
        if "game_logic" not in docs or "game_events" not in docs:
            return
        actions = self._extract_action_names(docs["game_logic"])
        events = self._extract_all_event_names(docs["game_events"])
        if not actions or not events:
            return
        missing = actions - events - {"系统行为"}
        if missing:
            self.warnings.append(
                f"XREF-01: 动作提取表中的动作 {missing} 在事件列表中未找到对应事件"
            )

    def _check_xref_02(self, docs: dict):
        if "game_events" not in docs or "game_logic" not in docs:
            return
        c2s_events = self._extract_c2s_events(docs["game_events"])
        actions = self._extract_action_names(docs["game_logic"])
        if not c2s_events or not actions:
            return
        missing = c2s_events - actions
        if missing:
            self.warnings.append(
                f"XREF-02: C2S 事件 {missing} 在动作提取表中未找到对应动作"
            )

    def _check_xref_03(self, docs: dict):
        if "server" not in docs or "game_events" not in docs:
            return
        server_events: set[str] = set()
        tables = SchemaValidator._extract_tables(docs["server"])
        for table in tables:
            if "事件类型" in table:
                lines = table.strip().split("\n")
                for line in lines:
                    cells = [c.strip() for c in line.split("|") if c.strip()]
                    if len(cells) >= 1 and cells[0] not in ("事件类型", "Event", "---"):
                        server_events.add(cells[0])

        all_events = self._extract_all_event_names(docs["game_events"])
        system_events = {"start_game", "add_player", "kick_player",
                         "player_disconnect", "force_end", "force_stop"}
        missing = server_events - all_events - system_events
        if missing:
            self.errors.append(
                f"XREF-03: server.md 中的事件 {missing} 在 game_events.md 中未定义"
            )

    def _check_xref_05(self, docs: dict):
        if "renderer" not in docs or "game_events" not in docs:
            return
        renderer_events = set(re.findall(r"game_event[\"']?\s*[:=]\s*[\"'](\w+)", docs["renderer"]))
        if not renderer_events:
            return
        s2c_events: set[str] = set()
        tables = SchemaValidator._extract_tables(docs["game_events"])
        for table in tables:
            lines = table.strip().split("\n")
            for line in lines:
                cells = [c.strip() for c in line.split("|") if c.strip()]
                if len(cells) >= 2 and ("S2C" in line or "服务器" in line):
                    s2c_events.add(cells[0])
        if not s2c_events:
            return
        missing = renderer_events - s2c_events
        if missing:
            self.warnings.append(
                f"XREF-05: renderer 中引用的 game_event {missing} 在 game_events.md 的 S2C 事件中未定义"
            )

    def _check_xref_06(self, docs: dict):
        if "visualizer" not in docs or "game_events" not in docs:
            return
        viz_events = set(re.findall(r"[\"'](\w+)[\"']\s*(?:事件|event|EventType)", docs["visualizer"]))
        all_events = self._extract_all_event_names(docs["game_events"])
        all_events.update({"start_game", "force_end", "force_stop",
                           "add_player", "kick_player", "player_disconnect"})
        missing = viz_events - all_events
        if missing:
            self.warnings.append(
                f"XREF-06: visualizer 中引用的事件类型 {missing} 在 game_events.md 中未定义"
            )

    def _check_xref_07(self, docs: dict):
        if "game_state" not in docs or "game_logic" not in docs:
            return
        state_statuses: set[str] = set()
        state_statuses.update(re.findall(r"\"status\".*?\"(\w+)\"", docs["game_state"]))
        state_statuses.update(re.findall(r"状态[：:]\s*(\w+)", docs["game_state"]))
        logic_states: set[str] = set()
        logic_states.update(re.findall(r"(\w+)\s*-->", docs["game_logic"]))
        logic_states.update(re.findall(r"-->\s*(\w+)", docs["game_logic"]))
        if state_statuses and logic_states:
            defaults = {"waiting", "playing", "finished", "paused"}
            missing = state_statuses - logic_states - defaults
            if missing:
                self.warnings.append(
                    f"XREF-07: game_state 中的状态值 {missing} 在 game_logic 的状态机中未定义"
                )


class XrefAutoFixer:
    def __init__(self, llm, max_iterations: int = 3):
        self.llm = llm
        self.max_iterations = max_iterations

    def fix(
        self, docs: dict[str, str],
        errors: list[str], warnings: list[str],
        progress_callback=None,
    ) -> tuple[dict[str, str], list[str], list[str], list[str]]:
        fixed_docs = dict(docs)
        remaining_errors = list(errors)
        remaining_warnings = list(warnings)
        fix_log: list[str] = []

        for iteration in range(1, self.max_iterations + 1):
            all_issues = remaining_errors + remaining_warnings
            if not all_issues:
                fix_log.append(f"Iteration {iteration}: 所有问题已解决")
                if progress_callback:
                    progress_callback(dict(
                        iteration=iteration, max_iterations=self.max_iterations,
                        errors_before=0, warnings_before=0,
                        errors_after=0, warnings_after=0,
                        status="all_resolved", fixed_docs=[],
                    ))
                break

            errors_before = len(remaining_errors)
            warnings_before = len(remaining_warnings)
            fix_log.append(
                f"Iteration {iteration}: "
                f"开始修复 {errors_before} 错误 + {warnings_before} 警告"
            )

            if progress_callback:
                progress_callback(dict(
                    iteration=iteration, max_iterations=self.max_iterations,
                    errors_before=errors_before, warnings_before=warnings_before,
                    errors_after=None, warnings_after=None,
                    status="llm_fixing", fixed_docs=[],
                ))

            fixes = self._call_llm_fix(fixed_docs, remaining_errors + remaining_warnings)
            if not fixes:
                fix_log.append(f"Iteration {iteration}: LLM 未返回修复内容，停止")
                if progress_callback:
                    progress_callback(dict(
                        iteration=iteration, max_iterations=self.max_iterations,
                        errors_before=errors_before, warnings_before=warnings_before,
                        errors_after=errors_before, warnings_after=warnings_before,
                        status="llm_empty", fixed_docs=[],
                    ))
                break

            for doc_name, content in fixes.items():
                fixed_docs[doc_name] = content
            fix_log.append(
                f"Iteration {iteration}: 修复了 {len(fixes)} 个文档: {', '.join(fixes.keys())}"
            )

            validator = CrossReferenceValidator(Path("."))
            validator._docs = fixed_docs
            remaining_errors, remaining_warnings = validator.validate_all()

            if progress_callback:
                progress_callback(dict(
                    iteration=iteration, max_iterations=self.max_iterations,
                    errors_before=errors_before, warnings_before=warnings_before,
                    errors_after=len(remaining_errors), warnings_after=len(remaining_warnings),
                    status="done" if not remaining_errors and not remaining_warnings else "partial",
                    fixed_docs=list(fixes.keys()),
                ))

            if not remaining_errors and not remaining_warnings:
                fix_log.append(f"Iteration {iteration}: 所有交叉引用问题已修复")
                break

        if remaining_errors or remaining_warnings:
            fix_log.append(
                f"修复完成: 剩余 {len(remaining_errors)} 错误 + {len(remaining_warnings)} 警告"
            )
        else:
            fix_log.append("所有交叉引用问题已修复")

        return fixed_docs, remaining_errors, remaining_warnings, fix_log

    def _call_llm_fix(
        self, docs: dict[str, str], issues: list[str],
    ) -> dict[str, str]:
        from langchain_core.prompts import (
            ChatPromptTemplate,
            SystemMessagePromptTemplate,
            HumanMessagePromptTemplate,
        )
        from langchain_core.output_parsers import JsonOutputParser
        from game_maker.prompts.loader import TEMPLATES_DIR

        template_path = TEMPLATES_DIR / "xref_auto_fix.md"
        if not template_path.exists():
            return {}

        content = template_path.read_text(encoding="utf-8")
        from game_maker.prompts.loader import _parse_template
        system_text, human_text = _parse_template(content)

        system_msg = SystemMessagePromptTemplate.from_template(
            system_text, template_format="jinja2"
        )
        human_msg = HumanMessagePromptTemplate.from_template(
            human_text, template_format="jinja2"
        )

        chain = ChatPromptTemplate.from_messages([system_msg, human_msg]) | self.llm | JsonOutputParser()

        issues_text = "\n".join(f"- {i}" for i in issues)

        parts = []
        for name in ["game_rule", "game_logic", "game_state", "game_events",
                      "server", "renderer", "visualizer"]:
            if name in docs and docs[name]:
                parts.append(f"### {name}.md\n\n{docs[name]}")
        docs_text = "\n\n---\n\n".join(parts)

        try:
            result = chain.invoke({
                "xref_issues": issues_text,
                "docs_text": docs_text,
            })
            if isinstance(result, dict):
                return {k: v for k, v in result.items() if isinstance(v, str) and v.strip()}
        except Exception:
            pass

        return {}