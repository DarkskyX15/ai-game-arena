"""
AIGA 工具函数子包

提供日志捕获、调试标记等通用工具。
"""

from .relog import relog, capture_log, irelog, capture_ilog, set_ilog_console_level
from .markers import (
    reset_markers,
    get_markers,
    mark_event_descriptor,
    mark_server_descriptor,
    mark_renderer_descriptor,
    mark_visualizer_descriptor,
    mark_client_actions,
    mark_game_actions,
    MarkersRegistry,
)

__all__ = [
    "relog", "capture_log", "irelog", "capture_ilog", "set_ilog_console_level",
    "reset_markers", "get_markers",
    "mark_event_descriptor",
    "mark_server_descriptor",
    "mark_renderer_descriptor",
    "mark_visualizer_descriptor",
    "mark_client_actions",
    "mark_game_actions",
    "MarkersRegistry",
]
