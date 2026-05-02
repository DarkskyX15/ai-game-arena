"""Visualizer Design Agent (Phase 3.3)."""

from game_maker.agents.base import DesignAgent, _register
from game_maker.schemas.visualizer_design import VisualizerDesignSchema
from game_maker.utils import (
    load_guidance, load_reference_doc, load_tech_spec,
    extract_server_event_table, extract_renderer_client_events,
)


@_register
class VisualizerAgent(DesignAgent):
    agent_name = "visualizer_design"

    def get_system_prompt(self) -> str:
        src = load_tech_spec("visualizer")
        if not src or "未找到" in src:
            return "interface VisualizerInstance { initialize(container: HTMLElement, context: any): void; cleanup(): void; onStateUpdate(isFull: boolean, state: any, version: number): void; onGameEvent(eventType: string, data: any): void; }"
        return src

    def format_inputs(self, state: dict) -> dict:
        server_tbl = ""
        renderer_ce = ""
        if state.get("server_design_doc"):
            server_tbl = extract_server_event_table(state["server_design_doc"])
        if state.get("renderer_design_doc"):
            renderer_ce = extract_renderer_client_events(state["renderer_design_doc"])
        return {
            "guidance": load_guidance(self.agent_name),
            "reference": load_reference_doc(self.agent_name),
            "game_concept": state.get("game_concept", ""),
            "game_state_doc": state.get("game_state_doc", ""),
            "game_events_doc": state.get("game_events_doc", ""),
            "server_event_table": server_tbl,
            "renderer_client_events": renderer_ce,
            "validation_errors": "",
        }

    def validate_structure(self, output: str) -> tuple[bool, list[str]]:
        return VisualizerDesignSchema.validate(output)