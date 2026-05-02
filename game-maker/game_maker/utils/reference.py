"""Utilities for loading cookbook guidance and reference documents."""

from pathlib import Path
from game_maker.config import MakerConfig


GUIDANCE_MAP = {
    "game_rule": "01-game-design/game_rule.md",
    "game_logic": "01-game-design/game_logic.md",
    "game_state": "02-state-events/game_state.md",
    "game_events": "02-state-events/game_events.md",
    "server": "03-interface-design/server.md",
    "server_design": "03-interface-design/server.md",
    "renderer": "03-interface-design/renderer.md",
    "renderer_design": "03-interface-design/renderer.md",
    "visualizer": "03-interface-design/visualizer.md",
    "visualizer_design": "03-interface-design/visualizer.md",
}

REFERENCE_DOC_MAP = {
    "game_rule": "game_rule.md",
    "game_logic": "game_logic.md",
    "game_state": "game_state.md",
    "game_events": "game_events.md",
    "server": "server.md",
    "server_design": "server.md",
    "renderer": "renderer.md",
    "renderer_design": "renderer.md",
    "visualizer": "visualizer.md",
    "visualizer_design": "visualizer.md",
}

REFERENCE_CODE_MAP = {
    "server_codegen": "server.py",
    "renderer_codegen": "renderer/renderer.py",
}

IMPLEMENTATION_GUIDE = "04-implementation/README.md"


def load_guidance(agent_name: str, config: MakerConfig | None = None) -> str:
    if config is None:
        from game_maker.config import get_config
        config = get_config()
    path = config.cookbook_dir / GUIDANCE_MAP.get(agent_name, "")
    if path.exists():
        return path.read_text(encoding="utf-8")
    return f"(Guidance file not found: {path})"


def load_reference_doc(agent_name: str, config: MakerConfig | None = None) -> str:
    if config is None:
        from game_maker.config import get_config
        config = get_config()
    filename = REFERENCE_DOC_MAP.get(agent_name, "")
    if filename:
        path = config.reference_dir / filename
        if path.exists():
            return path.read_text(encoding="utf-8")
    return f"(Reference file not found)"


def load_reference_code(agent_name: str, config: MakerConfig | None = None) -> str:
    if config is None:
        from game_maker.config import get_config
        config = get_config()
    rel_path = REFERENCE_CODE_MAP.get(agent_name, "")
    if rel_path:
        path = config.reference_code_dir / rel_path
        if path.exists():
            return path.read_text(encoding="utf-8")
    return f"(Reference code not found)"


def load_implementation_guide(config: MakerConfig | None = None) -> str:
    if config is None:
        from game_maker.config import get_config
        config = get_config()
    path = config.cookbook_dir / IMPLEMENTATION_GUIDE
    if path.exists():
        return path.read_text(encoding="utf-8")
    return "(Implementation guide not found)"


def load_tech_spec(name: str, config: MakerConfig | None = None) -> str:
    if config is None:
        from game_maker.config import get_config
        config = get_config()
    path = config.tech_spec_paths.get(name)
    if path and path.exists():
        return path.read_text(encoding="utf-8")
    return f"(Tech spec not found: {name})"