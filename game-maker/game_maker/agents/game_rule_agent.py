"""Game Rule Design Agent (Phase 1.1)."""

from game_maker.agents.base import DesignAgent, _register
from game_maker.schemas.game_rule import GameRuleSchema


@_register
class GameRuleAgent(DesignAgent):
    agent_name = "game_rule"

    def get_system_prompt(self) -> str:
        from game_maker.prompts.loader import load_prompt_template
        template = load_prompt_template(self.agent_name)
        messages = template.messages
        for msg in messages:
            if hasattr(msg, 'prompt') and msg.prompt:
                return msg.prompt.template
        return ""

    def format_inputs(self, state: dict) -> dict:
        from game_maker.utils import load_guidance, load_reference_doc
        return {
            "guidance": load_guidance(self.agent_name),
            "reference": load_reference_doc(self.agent_name),
            "game_concept": state.get("game_concept", ""),
            "validation_errors": "",
        }

    def validate_structure(self, output: str) -> tuple[bool, list[str]]:
        return GameRuleSchema.validate(output)