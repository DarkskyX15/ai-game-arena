"""
猜数字 Pro Plus 游戏模块

此模块导出 GuessNumberGame 类和 game_factory 工厂函数，
供 AIGA 后端动态加载使用。
"""
from .server import GuessNumberGame, game_factory

__all__ = ["GuessNumberGame", "game_factory"]
