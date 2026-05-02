"""Config (game.json) Generation Agent (Phase 4.4)."""

import json

from langchain_core.prompts import ChatPromptTemplate, SystemMessagePromptTemplate

from game_maker.agents.base import BaseAgent, _register
from game_maker.agents.format_check_mixin import CODEGEN_EXPECTED_FILES
from game_maker.utils import load_tech_spec, extract_config_summary
from game_maker.utils.io import write_code
from game_maker.utils.code_parser import parse_game_json_output


@_register
class ConfigCodegen(BaseAgent):
    agent_name = "config_codegen"
    output_key = "generated_files"
    output_filename = "game.json"

    def get_system_prompt(self) -> str:
        from game_maker.prompts.loader import load_prompt_template
        template = load_prompt_template(self.agent_name)
        system_msg = template.messages[0]
        system_template = system_msg.prompt.template
        result = system_template.replace(
            "{game_config_spec}", load_tech_spec("game_config_spec")
        ).replace(
            "{reference_code}", self._load_reference_game_json()
        )
        return result

    def _load_reference_game_json(self) -> str:
        from game_maker.config import get_config
        config = get_config()
        path = config.reference_code_dir / "game.json"
        if path.exists():
            return path.read_text(encoding="utf-8")
        return "(Reference game.json not found)"

    def get_prompt_template(self) -> ChatPromptTemplate:
        from game_maker.prompts.loader import load_prompt_template
        t = load_prompt_template(self.agent_name)
        human_msg = t.messages[1]
        system_msg = SystemMessagePromptTemplate.from_template(
            self.get_system_prompt(), template_format="jinja2"
        )
        return ChatPromptTemplate.from_messages([system_msg, human_msg])

    def format_inputs(self, state: dict) -> dict:
        config_summ = ""
        server_summ = ""
        if state.get("game_rule_doc"):
            config_summ = extract_config_summary(state["game_rule_doc"])
        if state.get("server_design_doc"):
            from game_maker.utils.context_extractor import extract_server_event_table
            server_summ = extract_server_event_table(state["server_design_doc"])
        return {
            "game_concept": state.get("game_concept", ""),
            "config_summary": config_summ,
            "server_design_summary": server_summ,
            "validation_errors": "",
        }

    def validate_structure(self, output: str) -> tuple[bool, list[str]]:
        errors = []
        game_json = parse_game_json_output(output)
        if not game_json:
            errors.append("未能解析出有效的 JSON")
            return False, errors
        required = ["type", "name", "description", "module", "version"]
        for field in required:
            if field not in game_json:
                errors.append(f"game.json 缺少必要字段: {field}")
        return len(errors) == 0, errors

    def save(self, output: str, state: dict) -> dict:
        game_json = parse_game_json_output(output)
        if game_json:
            output_dir = state.get("output_dir", ".")
            content = json.dumps(game_json, indent=4, ensure_ascii=False)
            path = write_code(output_dir, "game.json", content)
            return {"game.json": str(path)}
        return {}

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
                "配置关键检查失败：\n" + "\n".join(f"- {e}" for e in errors)
            )
            output = chain.invoke(inputs)
            valid, errors = self.validate_structure(output)

        all_errors = state.get("errors", [])
        if not valid:
            all_errors = all_errors + [
                f"config_codegen: {'; '.join(errors)}"
            ]

        expected_files = CODEGEN_EXPECTED_FILES.get(self.agent_name, [])

        return {
            "codegen_raw_output": output,
            "format_expected_files": expected_files,
            "format_agent_name": self.agent_name,
            "errors": all_errors,
        }
