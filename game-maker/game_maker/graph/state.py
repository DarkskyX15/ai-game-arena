"""GameState definition for LangGraph pipeline."""

from typing import TypedDict, Optional, Annotated
from langgraph.graph.message import add_messages


class GameState(TypedDict):
    game_concept: str
    game_type: str
    game_name: str
    module_name: str
    output_dir: str

    game_rule_doc: Optional[str]
    game_logic_doc: Optional[str]
    game_state_doc: Optional[str]
    game_events_doc: Optional[str]
    server_design_doc: Optional[str]
    renderer_design_doc: Optional[str]
    visualizer_design_doc: Optional[str]

    generated_files: dict
    errors: list[str]
    warnings: list[str]
    format_issues: list[str]
    format_raw_output: str
    format_expected_files: list[str]
    format_agent_name: str
    codegen_raw_output: Optional[str]
    format_retry_count: int
    xref_fix_log: Optional[list[str]]
    current_phase: str
    run_dev_test: bool

    messages: Annotated[list, add_messages]


PHASES = {
    "game_rule": "1.1",
    "game_logic": "1.2",
    "game_state": "2.1",
    "game_events": "2.2",
    "server_design": "3.1",
    "renderer_design": "3.2",
    "visualizer_design": "3.3",
    "server_codegen": "4.1",
    "server_format_check": "4.1F",
    "renderer_codegen": "4.2",
    "renderer_format_check": "4.2F",
    "visualizer_codegen": "4.3",
    "visualizer_format_check": "4.3F",
    "config_codegen": "4.4",
    "config_format_check": "4.4F",
    "dev_server_test": "5.0",
}

PHASE_LABELS = {
    "1.1": "Game Rule Design",
    "1.2": "Game Logic Design",
    "2.1": "Game State Design",
    "2.2": "Game Events Design",
    "3.1": "Server Interface Design",
    "3.2": "Renderer Design",
    "3.3": "Visualizer Design",
    "4.1": "Server Code Generation",
    "4.1F": "Server Format Check",
    "4.2": "Renderer Code Generation",
    "4.2F": "Renderer Format Check",
    "4.3": "Visualizer Code Generation",
    "4.3F": "Visualizer Format Check",
    "4.4": "Config Generation",
    "4.4F": "Config Format Check",
    "5.0": "DevServer Test",
}


DOC_FILENAMES = {
    "game_rule": "game_rule.md",
    "game_logic": "game_logic.md",
    "game_state": "game_state.md",
    "game_events": "game_events.md",
    "server_design": "server.md",
    "renderer_design": "renderer.md",
    "visualizer_design": "visualizer.md",
}

DOC_OUTPUT_KEYS = {
    "game_rule": "game_rule_doc",
    "game_logic": "game_logic_doc",
    "game_state": "game_state_doc",
    "game_events": "game_events_doc",
    "server_design": "server_design_doc",
    "renderer_design": "renderer_design_doc",
    "visualizer_design": "visualizer_design_doc",
}