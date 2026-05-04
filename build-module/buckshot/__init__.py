"""
Buckshot - AIGA Game Module

游戏模块入口文件
"""
from .server import BuckshotGame

game_factory = BuckshotGame

__all__ = ["BuckshotGame", "game_factory"]
