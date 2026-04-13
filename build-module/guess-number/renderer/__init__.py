"""
猜数字 Pro Plus Renderer 模块

此模块导出 ExportRenderer 类，供 AIGA 客户端动态加载
"""
from .renderer import GuessNumberRenderer

# AIGA 客户端通过此名称加载 Renderer
ExportRenderer = GuessNumberRenderer

__all__ = ["ExportRenderer", "GuessNumberRenderer"]
