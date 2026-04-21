"""
{{game_name}} - AIGA Game Module

游戏模块入口文件
"""

from .server import {{class_name}}Game

# AIGA 后端通过此工厂函数创建游戏实例
# 工厂函数签名: game_factory(game_id: str) -> GameInterface
game_factory = {{class_name}}Game

__all__ = ["{{class_name}}Game", "game_factory"]
