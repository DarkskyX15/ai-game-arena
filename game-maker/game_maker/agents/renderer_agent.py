"""Renderer Design Agent (Phase 3.2)."""

from game_maker.agents.base import DesignAgent, _register
from game_maker.schemas.renderer_design import RendererDesignSchema
from game_maker.utils import (
    load_guidance, load_reference_doc, load_tech_spec,
    extract_server_event_table,
)


@_register
class RendererAgent(DesignAgent):
    agent_name = "renderer_design"

    def get_system_prompt(self) -> str:
        return load_tech_spec("renderer_base")

    def format_inputs(self, state: dict) -> dict:
        server_tbl = ""
        if state.get("server_design_doc"):
            server_tbl = extract_server_event_table(state["server_design_doc"])
        return {
            "guidance": load_guidance(self.agent_name),
            "reference": load_reference_doc(self.agent_name),
            "game_concept": state.get("game_concept", ""),
            "game_state_doc": state.get("game_state_doc", ""),
            "game_events_doc": state.get("game_events_doc", ""),
            "server_event_table": server_tbl,
            "validation_errors": "",
        }

    def validate_structure(self, output: str) -> tuple[bool, list[str]]:
        return RendererDesignSchema.validate(output)