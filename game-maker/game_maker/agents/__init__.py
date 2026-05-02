"""Agents package - all pipeline agents."""

from game_maker.agents.base import BaseAgent, DesignAgent, _register, _AGENT_REGISTRY


def get_agent(name: str):
    if not _AGENT_REGISTRY:
        _import_all()
    cls = _AGENT_REGISTRY.get(name)
    if cls is None:
        raise ValueError(f"Unknown agent: {name}")
    return cls


def _import_all():
    from game_maker.agents import (
        game_rule_agent,
        game_logic_agent,
        game_state_agent,
        game_events_agent,
        server_design_agent,
        renderer_agent,
        visualizer_agent,
        server_codegen,
        renderer_codegen,
        visualizer_codegen,
        config_codegen,
    )