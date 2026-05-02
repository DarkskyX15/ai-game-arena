"""Game State Design Agent (Phase 2.1)."""

from game_maker.agents.base import DesignAgent, _register
from game_maker.schemas.game_state_schema import GameStateSchema
from game_maker.utils import load_guidance, load_reference_doc, extract_game_rule_summary


@_register
class GameStateAgent(DesignAgent):
    agent_name = "game_state"

    def get_system_prompt(self) -> str:
        from game_maker.prompts.loader import load_prompt_template
        template = load_prompt_template(self.agent_name)
        messages = template.messages
        for msg in messages:
            if hasattr(msg, 'prompt') and msg.prompt:
                return msg.prompt.template
        return ""

    def format_inputs(self, state: dict) -> dict:
        rule_summary = ""
        if state.get("game_rule_doc"):
            rule_summary = extract_game_rule_summary(state["game_rule_doc"])
        return {
            "guidance": load_guidance(self.agent_name),
            "reference": load_reference_doc(self.agent_name),
            "game_concept": state.get("game_concept", ""),
            "game_rule_summary": rule_summary,
            "game_logic_doc": state.get("game_logic_doc", ""),
            "validation_errors": "",
        }

    def validate_structure(self, output: str) -> tuple[bool, list[str]]:
        return GameStateSchema.validate(output)