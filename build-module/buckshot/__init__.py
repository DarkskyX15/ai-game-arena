"""
Buckshot - AIGA Game Module

游戏模块入口文件
"""

from .server import BuckshotGame

# AIGA 后端通过此工厂函数创建游戏实例
# 工厂函数签名: game_factory(game_id: str) -> GameInterface
game_factory = BuckshotGame

__all__ = ["BuckshotGame", "game_factory"]
