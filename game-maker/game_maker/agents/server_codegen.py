"""Server Code Generation Agent (Phase 4.1)."""

from langchain_core.prompts import ChatPromptTemplate, SystemMessagePromptTemplate

from game_maker.agents.base import BaseAgent, _register
from game_maker.agents.format_check_mixin import CODEGEN_EXPECTED_FILES
from game_maker.utils import (
    load_tech_spec, load_reference_code,
    extract_action_table,
)
from game_maker.utils.io import write_code
from game_maker.utils.code_parser import parse_multi_file_output


@_register
class ServerCodegen(BaseAgent):
    agent_name = "server_codegen"
    output_key = "generated_files"

    def get_system_prompt(self) -> str:
        from game_maker.prompts.loader import load_prompt_template
        template = load_prompt_template(self.agent_name)
        system_msg = template.messages[0]
        system_template = system_msg.prompt.template
        result = system_template.replace(
            "{game_interface_source}", load_tech_spec("game_interface")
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
        action_tbl = ""
        if state.get("game_logic_doc"):
            action_tbl = extract_action_table(state["game_logic_doc"])
        return {
            "game_concept": state.get("game_concept", ""),
            "game_state_doc": state.get("game_state_doc", ""),
            "game_events_doc": state.get("game_events_doc", ""),
            "server_design_doc": state.get("server_design_doc", ""),
            "action_table": action_tbl,
            "validation_errors": "",
        }

    def validate_structure(self, output: str) -> tuple[bool, list[str]]:
        errors = []
        if "GameInterface" not in output:
            errors.append("代码中未找到 GameInterface 继承")
        if "game_factory" not in output:
            errors.append("代码中未找到 game_factory 函数")
        return len(errors) == 0, errors

    def save(self, output: str, state: dict) -> dict:
        files = parse_multi_file_output(output)
        output_dir = state.get("output_dir", ".")
        written = {}
        for filename, content in files.items():
            path = write_code(output_dir, filename, content)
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
                f"server_codegen: {'; '.join(errors)}"
            ]

        expected_files = CODEGEN_EXPECTED_FILES.get(self.agent_name, [])

        return {
            "codegen_raw_output": output,
            "format_expected_files": expected_files,
            "format_agent_name": self.agent_name,
            "errors": all_errors,
        }
