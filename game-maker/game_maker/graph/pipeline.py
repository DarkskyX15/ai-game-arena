"""LangGraph pipeline definition and compilation."""

from langgraph.graph import StateGraph, START, END

from game_maker.graph.state import GameState


def build_pipeline() -> StateGraph:
    from game_maker.graph.nodes import (
        game_rule_node,
        game_logic_node,
        game_state_node,
        game_events_node,
        server_design_node,
        renderer_design_node,
        visualizer_design_node,
        server_codegen_node,
        renderer_codegen_node,
        visualizer_codegen_node,
        config_codegen_node,
        cross_reference_node,
        server_format_check_node,
        renderer_format_check_node,
        visualizer_format_check_node,
        config_format_check_node,
        _route_after_format_check,
        dev_server_test_node,
    )

    graph = StateGraph(GameState)

    graph.add_node("game_rule", game_rule_node)
    graph.add_node("game_logic", game_logic_node)
    graph.add_node("game_state", game_state_node)
    graph.add_node("game_events", game_events_node)
    graph.add_node("server_design", server_design_node)
    graph.add_node("renderer_design", renderer_design_node)
    graph.add_node("visualizer_design", visualizer_design_node)
    graph.add_node("cross_reference_check", cross_reference_node)
    graph.add_node("server_codegen", server_codegen_node)
    graph.add_node("renderer_codegen", renderer_codegen_node)
    graph.add_node("visualizer_codegen", visualizer_codegen_node)
    graph.add_node("config_codegen", config_codegen_node)
    graph.add_node("server_format_check", server_format_check_node)
    graph.add_node("renderer_format_check", renderer_format_check_node)
    graph.add_node("visualizer_format_check", visualizer_format_check_node)
    graph.add_node("config_format_check", config_format_check_node)
    graph.add_node("dev_server_test", dev_server_test_node)

    graph.add_edge(START, "game_rule")
    graph.add_edge("game_rule", "game_logic")
    graph.add_edge("game_logic", "game_state")
    graph.add_edge("game_state", "game_events")
    graph.add_edge("game_events", "server_design")
    graph.add_edge("server_design", "renderer_design")
    graph.add_edge("renderer_design", "visualizer_design")
    graph.add_edge("visualizer_design", "cross_reference_check")

    graph.add_edge("cross_reference_check", "server_codegen")
    graph.add_edge("server_codegen", "server_format_check")
    graph.add_conditional_edges("server_format_check", _route_after_format_check, {
        "retry": "server_codegen",
        "next": "renderer_codegen",
    })

    graph.add_edge("renderer_codegen", "renderer_format_check")
    graph.add_conditional_edges("renderer_format_check", _route_after_format_check, {
        "retry": "renderer_codegen",
        "next": "visualizer_codegen",
    })

    graph.add_edge("visualizer_codegen", "visualizer_format_check")
    graph.add_conditional_edges("visualizer_format_check", _route_after_format_check, {
        "retry": "visualizer_codegen",
        "next": "config_codegen",
    })

    graph.add_edge("config_codegen", "config_format_check")
    graph.add_conditional_edges("config_format_check", _route_after_format_check, {
        "retry": "config_codegen",
        "next": "dev_server_test",
    })

    graph.add_edge("dev_server_test", END)

    return graph


INTERRUPT_NODES = [
    "game_rule", "game_logic", "game_state", "game_events",
    "server_design", "renderer_design", "visualizer_design",
    "cross_reference_check",
    "server_codegen", "renderer_codegen",
    "visualizer_codegen", "config_codegen",
]


def compile_pipeline(checkpointer=None, interrupt=True):
    if checkpointer is None:
        from game_maker.graph.checkpoint import create_memory_saver
        checkpointer = create_memory_saver()

    graph = build_pipeline()
    kwargs = {"checkpointer": checkpointer}
    if interrupt:
        kwargs["interrupt_before"] = INTERRUPT_NODES
    app = graph.compile(**kwargs)
    return app