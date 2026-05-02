"""Prompt template loader - parses .md template files with ===SYSTEM=== and ===HUMAN=== sections."""

from pathlib import Path
from langchain_core.prompts import ChatPromptTemplate

TEMPLATES_DIR = Path(__file__).parent / "templates"


def _parse_template(content: str) -> tuple[str, str]:
    """Parse a template file into system and human sections.
    
    Format:
        ===SYSTEM===
        ... system prompt content ...
        ===HUMAN===
        ... human prompt content ...
    
    If no ===HUMAN=== marker, entire content is treated as system prompt
    and human defaults to "{input}".
    """
    if "===HUMAN===" in content:
        parts = content.split("===HUMAN===")
        system = parts[0].replace("===SYSTEM===", "").strip()
        human = parts[1].strip()
        return system, human
    
    if "===SYSTEM===" in content:
        system = content.replace("===SYSTEM===", "").strip()
        return system, "{input}"
    
    return content.strip(), "{input}"


def load_prompt_template(agent_name: str) -> ChatPromptTemplate:
    """Load a ChatPromptTemplate from a template file.
    
    Args:
        agent_name: Agent name (e.g. 'game_rule', 'server_codegen')
    
    Returns:
        ChatPromptTemplate with 'system' and 'human' messages
    """
    if agent_name.endswith("_codegen"):
        path = TEMPLATES_DIR / "code_gen" / f"{agent_name}.md"
    else:
        path = TEMPLATES_DIR / f"{agent_name}.md"
    
    if not path.exists():
        raise FileNotFoundError(f"Prompt template not found: {path}")
    
    content = path.read_text(encoding="utf-8")
    system_content, human_content = _parse_template(content)
    
    return ChatPromptTemplate.from_messages([
        ("system", system_content),
        ("human", human_content),
    ])


def validate_all_templates() -> list[str]:
    """Validate that all agent template files exist and are well-formed.
    
    Returns:
        List of error messages. Empty list means all templates are valid.
    """
    from game_maker.agents import _import_all
    _import_all()
    from game_maker.agents.base import _AGENT_REGISTRY
    
    errors = []
    
    expected_agents = [
        "game_rule", "game_logic", "game_state", "game_events",
        "server_design", "renderer", "visualizer",
        "server_codegen", "renderer_codegen", "visualizer_codegen", "config_codegen",
    ]
    
    for agent_name in expected_agents:
        if agent_name.endswith("_codegen"):
            path = TEMPLATES_DIR / "code_gen" / f"{agent_name}.md"
        else:
            path = TEMPLATES_DIR / f"{agent_name}.md"
        
        if not path.exists():
            errors.append(f"Missing template: {path}")
            continue
        
        try:
            content = path.read_text(encoding="utf-8")
            system, human = _parse_template(content)
            if not system:
                errors.append(f"Empty system section in: {path}")
            if not human:
                errors.append(f"Empty human section in: {path}")
        except Exception as e:
            errors.append(f"Error parsing {path}: {e}")
    
    return errors