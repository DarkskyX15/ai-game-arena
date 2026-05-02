"""Visualizer Code Generation Agent (Phase 4.3)."""

from langchain_core.prompts import ChatPromptTemplate, SystemMessagePromptTemplate

from game_maker.agents.base import BaseAgent, _register
from game_maker.agents.format_check_mixin import CODEGEN_EXPECTED_FILES
from game_maker.utils import load_tech_spec
from game_maker.utils.io import write_code
from game_maker.utils.code_parser import parse_multi_file_output


@_register
class VisualizerCodegen(BaseAgent):
    agent_name = "visualizer_codegen"
    output_key = "generated_files"
    output_filename = "visualizer.ts"

    _FALLBACK_VISUALIZER_SPEC = (
        "interface VisualizerInstance { "
        "initialize(container: HTMLElement, context: any): void; "
        "cleanup(): void; "
        "onStateUpdate(isFull: boolean, state: any, version: number): void; "
        "onGameEvent(eventType: string, data: any): void; }"
    )

    def get_system_prompt(self) -> str:
        from game_maker.prompts.loader import load_prompt_template
        template = load_prompt_template(self.agent_name)
        system_msg = template.messages[0]
        system_template = system_msg.prompt.template
        visualizer_src = load_tech_spec("visualizer")
        if not visualizer_src or "未找到" in visualizer_src:
            visualizer_src = self._FALLBACK_VISUALIZER_SPEC
        return system_template.replace("{visualizer_type_source}", visualizer_src)

    def get_prompt_template(self) -> ChatPromptTemplate:
        from game_maker.prompts.loader import load_prompt_template
        t = load_prompt_template(self.agent_name)
        human_msg = t.messages[1]
        system_msg = SystemMessagePromptTemplate.from_template(
            self.get_system_prompt(), template_format="jinja2"
        )
        return ChatPromptTemplate.from_messages([system_msg, human_msg])

    def format_inputs(self, state: dict) -> dict:
        return {
            "game_concept": state.get("game_concept", ""),
            "game_state_doc": state.get("game_state_doc", ""),
            "game_events_doc": state.get("game_events_doc", ""),
            "visualizer_design_doc": state.get("visualizer_design_doc", ""),
            "validation_errors": "",
        }

    def validate_structure(self, output: str) -> tuple[bool, list[str]]:
        errors = []
        if "VisualizerInstance" not in output and "createVisualizer" not in output:
            errors.append("代码中未找到 VisualizerInstance 实现或 createVisualizer")
        return len(errors) == 0, errors

    def save(self, output: str, state: dict) -> dict:
        module_name = state.get("module_name", "game")
        files = parse_multi_file_output(output)
        output_dir = state.get("output_dir", ".")
        written = {}
        for filename, content in files.items():
            subdir = f"{module_name}-visualizer/src"
            path = write_code(output_dir, f"{subdir}/{filename}", content)
            written[filename] = str(path)
        if not files:
            import re
            code_blocks = re.findall(r"```(?:javascript|typescript|ts)\s*\n(.*?)```", output, re.DOTALL)
            if code_blocks:
                subdir = f"{module_name}-visualizer/src"
                path = write_code(output_dir, f"{subdir}/visualizer.ts", code_blocks[0])
                written["visualizer.ts"] = str(path)
        return written

    def run(self, state: dict) -> dict:
        inputs = self.format_inputs(state)
        chain = self.build_chain()

        format_issues_from_state = state.get("format_issues", [])
        if format_issues_from_state and state.get("format_agent_name") == self.agent_name:
            inputs["validation_errors"] = (
                "上一次输出的格式检查发现以下问题，请修正：\n"
                + "\n".join(f"- {e}" for e in format_issues_from_state)
            )

        output = chain.invoke(inputs)

        valid, errors = self.validate_structure(output)
        for attempt in range(self.max_retries):
            if valid:
                break
            inputs["validation_errors"] = (
                "代码关键检查失败：\n" + "\n".join(f"- {e}" for e in errors)
            )
            output = chain.invoke(inputs)
            valid, errors = self.validate_structure(output)

        all_errors = state.get("errors", [])
        if not valid:
            all_errors = all_errors + [
                f"visualizer_codegen: {'; '.join(errors)}"
            ]

        expected_files = CODEGEN_EXPECTED_FILES.get(self.agent_name, [])

        return {
            "codegen_raw_output": output,
            "format_expected_files": expected_files,
            "format_agent_name": self.agent_name,
            "errors": all_errors,
        }
