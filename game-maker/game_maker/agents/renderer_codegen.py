"""Renderer Code Generation Agent (Phase 4.2)."""

from langchain_core.prompts import ChatPromptTemplate, SystemMessagePromptTemplate

from game_maker.agents.base import BaseAgent, _register
from game_maker.agents.format_check_mixin import CODEGEN_EXPECTED_FILES
from game_maker.utils import (
    load_tech_spec, load_reference_code,
)
from game_maker.utils.io import write_code
from game_maker.utils.code_parser import parse_multi_file_output


@_register
class RendererCodegen(BaseAgent):
    agent_name = "renderer_codegen"
    output_key = "generated_files"
    output_filename = "renderer/__init__.py"

    def get_system_prompt(self) -> str:
        from game_maker.prompts.loader import load_prompt_template
        template = load_prompt_template(self.agent_name)
        system_msg = template.messages[0]
        system_template = system_msg.prompt.template
        result = system_template.replace(
            "{renderer_base_source}", load_tech_spec("renderer_base")
        ).replace(
            "{reference_code}", load_reference_code(self.agent_name)
        )
        return result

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
            "renderer_design_doc": state.get("renderer_design_doc", ""),
            "validation_errors": "",
        }

    def validate_structure(self, output: str) -> tuple[bool, list[str]]:
        errors = []
        if "RendererBase" not in output:
            errors.append("代码中未找到 RendererBase 继承")
        if "ExportRenderer" not in output:
            errors.append("代码中未找到 ExportRenderer 导出")
        return len(errors) == 0, errors

    def save(self, output: str, state: dict) -> dict:
        files = parse_multi_file_output(output)
        output_dir = state.get("output_dir", ".")
        written = {}
        for filename, content in files.items():
            path = write_code(output_dir, f"renderer/{filename}", content)
            written[filename] = str(path)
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
                f"renderer_codegen: {'; '.join(errors)}"
            ]

        expected_files = CODEGEN_EXPECTED_FILES.get(self.agent_name, [])

        return {
            "codegen_raw_output": output,
            "format_expected_files": expected_files,
            "format_agent_name": self.agent_name,
            "errors": all_errors,
        }
