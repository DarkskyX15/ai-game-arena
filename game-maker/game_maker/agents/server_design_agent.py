"""Server Interface Design Agent (Phase 3.1)."""

from game_maker.agents.base import DesignAgent, _register
from game_maker.schemas.server_design import ServerDesignSchema
from game_maker.utils import (
    load_guidance, load_reference_doc, load_tech_spec,
    extract_action_table, extract_state_structure,
)


@_register
class ServerDesignAgent(DesignAgent):
    agent_name = "server_design"

    def get_system_prompt(self) -> str:
        return load_tech_spec("game_interface")

    def format_inputs(self, state: dict) -> dict:
        action_tbl = ""
        state_struct = ""
        if state.get("game_logic_doc"):
            action_tbl = extract_action_table(state["game_logic_doc"])
        if state.get("game_state_doc"):
            state_struct = extract_state_structure(state["game_state_doc"])
        return {
            "guidance": load_guidance(self.agent_name),
            "reference": load_reference_doc(self.agent_name),
            "game_concept": state.get("game_concept", ""),
            "action_table": action_tbl,
            "state_structure": state_struct,
            "game_events_doc": state.get("game_events_doc", ""),
            "validation_errors": "",
        }

    def validate_structure(self, output: str) -> tuple[bool, list[str]]:
        return ServerDesignSchema.validate(output)