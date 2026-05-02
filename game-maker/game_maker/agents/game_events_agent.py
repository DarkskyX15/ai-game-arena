"""Game Events Design Agent (Phase 2.2)."""

from game_maker.agents.base import DesignAgent, _register
from game_maker.schemas.game_events import GameEventsSchema
from game_maker.utils import (
    load_guidance, load_reference_doc,
    extract_game_rule_summary, extract_action_table, extract_state_structure,
)


@_register
class GameEventsAgent(DesignAgent):
    agent_name = "game_events"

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
        action_tbl = ""
        state_struct = ""
        if state.get("game_rule_doc"):
            rule_summary = extract_game_rule_summary(state["game_rule_doc"])
        if state.get("game_logic_doc"):
            action_tbl = extract_action_table(state["game_logic_doc"])
        if state.get("game_state_doc"):
            state_struct = extract_state_structure(state["game_state_doc"])
        return {
            "guidance": load_guidance(self.agent_name),
            "reference": load_reference_doc(self.agent_name),
            "game_concept": state.get("game_concept", ""),
            "game_rule_summary": rule_summary,
            "action_table": action_tbl,
            "state_structure": state_struct,
            "validation_errors": "",
        }

    def validate_structure(self, output: str) -> tuple[bool, list[str]]:
        return GameEventsSchema.validate(output)