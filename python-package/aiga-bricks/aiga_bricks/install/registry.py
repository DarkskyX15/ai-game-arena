"""注册表管理"""

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional

from .files import HashedFile


@dataclass
class RegistryEntry:
    """注册表条目"""
    name: str
    description: str
    module: str
    version: str
    config: Dict[str, Any]


class Registry:
    """游戏注册表"""

    def __init__(self, registry_path: Path):
        self.registry_path = registry_path
        self._data: Dict[str, Any] = {}

    def load(self) -> 'Registry':
        """加载注册表"""
        if self.registry_path.exists():
            with open(self.registry_path, 'r', encoding='utf-8') as f:
                self._data = json.load(f)
        else:
            self._data = {}
        return self

    def save(self) -> None:
        """保存注册表"""
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.registry_path, 'w', encoding='utf-8') as f:
            json.dump(self._data, f, indent=2, ensure_ascii=False)

    def add(self, game_type: str, entry: RegistryEntry) -> None:
        """添加游戏条目"""
        self._data[game_type] = {
            'name': entry.name,
            'description': entry.description,
            'module': entry.module,
            'version': entry.version,
            'config': entry.config
        }

    def remove(self, game_type: str) -> bool:
        """移除游戏条目"""
        if game_type in self._data:
            del self._data[game_type]
            return True
        return False

    def get(self, game_type: str) -> Optional[RegistryEntry]:
        """获取游戏条目"""
        data = self._data.get(game_type)
        if data:
            return RegistryEntry(**data)
        return None

    def list_all(self) -> List[Dict[str, str]]:
        """列出所有游戏"""
        games = []
        for game_type, entry in self._data.items():
            games.append({
                'type': game_type,
                'name': entry.get('name', 'Unknown'),
                'description': entry.get('description', ''),
                'version': entry.get('version', 'unknown'),
                'module': entry.get('module', '')
            })
        return sorted(games, key=lambda x: x['name'])


def write_manifest(
    game_type: str,
    version: str,
    files: List[HashedFile],
    manifest_dir: Path
) -> Path:
    """
    生成并写入 manifest

    Args:
        game_type: 游戏类型
        version: 游戏版本
        files: HashedFile 列表
        manifest_dir: manifest 保存目录

    Returns:
        manifest 文件路径
    """
    manifest_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = manifest_dir / f"{game_type}.json"

    manifest = {
        "game_type": game_type,
        "version": version,
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "files": [asdict(f) for f in files]
    }

    with open(manifest_path, 'w', encoding='utf-8') as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    return manifest_path
