"""
调试标记注册系统

提供游戏模块向 DevTool 前端声明调试配置和模板的注册函数。
借鉴 relog.py 的全局注册表 + 线程锁模式。

设计原则：
- 零侵入：不注册的模块不受影响，前端回退到默认行为
- 声明式：在模块顶层调用 mark_xxx 函数，import 时自动注册
- 热重载兼容：reset_markers() 清空旧数据
- REST 交付：DevServer 通过 HTTP API 暴露给前端
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
import threading


@dataclass
class MarkersRegistry:
    """
    游戏模块调试标记注册表

    字段说明：
    - event_descriptor: 事件副标题提取规则
    - server_descriptor: 服务端游戏状态速查字段
    - renderer_descriptor: Renderer 状态速查字段
    - visualizer_descriptor: Visualizer 状态速查字段
    - client_actions: Renderer 客户端可发送的自定义事件
    - game_actions: 服务端可模拟的游戏事件
    """
    event_descriptor: Dict[str, List[str]] = field(default_factory=dict)
    server_descriptor: List[Tuple[str, str]] = field(default_factory=list)
    renderer_descriptor: List[Tuple[str, str]] = field(default_factory=list)
    visualizer_descriptor: List[Tuple[str, str]] = field(default_factory=list)
    client_actions: Dict[str, Tuple[str, Dict[str, Any]]] = field(default_factory=dict)
    game_actions: Dict[str, Dict[str, Any]] = field(default_factory=dict)


_registry: Optional[MarkersRegistry] = None
_lock = threading.Lock()


def _get_registry() -> MarkersRegistry:
    global _registry
    with _lock:
        if _registry is None:
            _registry = MarkersRegistry()
        return _registry


def reset_markers() -> None:
    global _registry
    with _lock:
        _registry = None


def get_markers() -> MarkersRegistry:
    return _get_registry()


def mark_event_descriptor(descriptor: Dict[str, List[str]]) -> None:
    """
    注册事件副标题提取规则

    匹配字典键的事件会从消息包体中取出对应列表中以 "$" 开头的字段值，
    并用字段值替换 "$" 开头的字段名。
    如果字段值不存在，则保持字段名不变。

    以空格分隔后显示为副标题预览。

    Args:
        descriptor: {event_type: [field_name, ...]}
    """
    registry = _get_registry()
    registry.event_descriptor.update(descriptor)


def mark_server_descriptor(descriptor: List[Tuple[str, str]]) -> None:
    """
    注册服务端游戏状态速查字段列表

    列表中每项为 (state_key, display_label)。

    Args:
        descriptor: [(state_key, display_label), ...]
    """
    registry = _get_registry()
    registry.server_descriptor.extend(descriptor)


def mark_renderer_descriptor(descriptor: List[Tuple[str, str]]) -> None:
    """
    注册 Renderer 状态速查字段列表

    列表中每项为 (state_key, display_label)。

    Args:
        descriptor: [(state_key, display_label), ...]
    """
    registry = _get_registry()
    registry.renderer_descriptor.extend(descriptor)


def mark_visualizer_descriptor(descriptor: List[Tuple[str, str]]) -> None:
    """
    注册 Visualizer 状态速查字段列表

    列表中每项为 (state_key, display_label)。

    Args:
        descriptor: [(state_key, display_label), ...]
    """
    registry = _get_registry()
    registry.visualizer_descriptor.extend(descriptor)


def mark_client_actions(actions: Dict[str, Tuple[str, Dict[str, Any]]]) -> None:
    """
    注册 Renderer 客户端可发送的自定义事件

    用于 RendererView 中客户端事件模拟面板。
    - 字典键：事件名称
    - Tuple[0]：分组名（"game" / "system"）
    - Tuple[1]：示例包体

    Args:
        actions: {event_name: (group_name, example_payload)}
    """
    registry = _get_registry()
    registry.client_actions.update(actions)


def mark_game_actions(actions: Dict[str, Dict[str, Any]]) -> None:
    """
    注册服务端可模拟的游戏事件

    system 类型事件由 DevTool 前端内置，不需要注册。

    Args:
        actions: {event_type: example_payload}
    """
    registry = _get_registry()
    registry.game_actions.update(actions)
