"""game.json 配置操作"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional

# 必要字段
REQUIRED_FIELDS = ['type', 'name', 'description', 'module', 'version', 'files']


class GameConfigError(Exception):
    """游戏配置错误"""
    pass


@dataclass
class GameMeta:
    """游戏元数据"""
    type: str
    name: str
    description: str
    module: str
    version: str
    config: Dict[str, Any]


def load_game_config(game_path: Path) -> Dict[str, Any]:
    """
    加载 game.json 配置

    Args:
        game_path: 游戏包路径

    Returns:
        game.json 内容

    Raises:
        GameConfigError: 文件不存在或解析失败
    """
    game_json_path = game_path / "game.json"
    if not game_json_path.exists():
        raise GameConfigError(f"Missing game.json in {game_path}")

    try:
        with open(game_json_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        raise GameConfigError(f"Invalid game.json: {e}")


def validate_game_config(config: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """
    验证游戏配置

    Args:
        config: game.json 内容

    Returns:
        (是否有效, 错误信息)
    """
    for field in REQUIRED_FIELDS:
        if field not in config:
            return False, f"Missing required field: {field}"
    return True, None


def get_backend_files(config: Dict[str, Any]) -> List[str]:
    """
    获取后端文件列表

    Args:
        config: game.json 内容

    Returns:
        后端文件路径列表
    """
    return config.get('files', {}).get('backend', [])


def get_client_files(config: Dict[str, Any]) -> List[Dict[str, str]]:
    """
    获取客户端文件列表

    Args:
        config: game.json 内容

    Returns:
        客户端文件配置列表，每个元素为 {"path": str, "type": str, "prefix": str}
    """
    return config.get('files', {}).get('client', [])


def extract_game_metadata(config: Dict[str, Any]) -> GameMeta:
    """
    提取游戏元数据

    Args:
        config: game.json 内容

    Returns:
        GameMeta 对象
    """
    return GameMeta(
        type=config['type'],
        name=config['name'],
        description=config['description'],
        module=config['module'],
        version=config['version'],
        config=config.get('config', {})
    )
