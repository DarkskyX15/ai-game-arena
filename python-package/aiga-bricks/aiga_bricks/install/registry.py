"""注册表管理"""

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional

from .files import HashedFile
from .config import GameMeta


@dataclass
class Manifest:
    """Manifest 数据类"""
    game_type: str
    version: str
    generated_at: str
    files: List[HashedFile]

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Manifest':
        """从字典创建 Manifest"""
        files = [
            HashedFile(
                type=f['type'],
                hash_name=f['hash_name'],
                real_path=f['real_path'],
                hash=f['hash'],
                size=f['size']
            )
            for f in data.get('files', [])
        ]
        return cls(
            game_type=data['game_type'],
            version=data['version'],
            generated_at=data['generated_at'],
            files=files
        )

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'game_type': self.game_type,
            'version': self.version,
            'generated_at': self.generated_at,
            'files': [
                {
                    'type': f.type,
                    'hash_name': f.hash_name,
                    'real_path': f.real_path,
                    'hash': f.hash,
                    'size': f.size
                }
                for f in self.files
            ]
        }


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

    def add(self, game_type: str, meta: GameMeta) -> None:
        """添加游戏条目"""
        self._data[game_type] = {
            'name': meta.name,
            'description': meta.description,
            'module': meta.module,
            'version': meta.version,
            'config': meta.config
        }

    def remove(self, game_type: str) -> bool:
        """移除游戏条目"""
        if game_type in self._data:
            del self._data[game_type]
            return True
        return False

    def get(self, game_type: str) -> Optional[GameMeta]:
        """获取游戏条目"""
        data = self._data.get(game_type)
        if data:
            return GameMeta(
                type=game_type,
                name=data['name'],
                description=data['description'],
                module=data['module'],
                version=data['version'],
                config=data.get('config', {})
            )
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


def generate_manifest(
    game_type: str,
    version: str,
    files: List[HashedFile]
) -> Manifest:
    """
    生成 Manifest 对象

    Args:
        game_type: 游戏类型
        version: 游戏版本
        files: HashedFile 列表

    Returns:
        Manifest 对象
    """
    return Manifest(
        game_type=game_type,
        version=version,
        generated_at=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        files=files
    )


def write_manifest(
    manifest: Manifest,
    manifest_dir: Path
) -> Path:
    """
    将 Manifest 写入文件

    Args:
        manifest: Manifest 对象
        manifest_dir: manifest 保存目录

    Returns:
        manifest 文件路径
    """
    manifest_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = manifest_dir / f"{manifest.game_type}.json"

    with open(manifest_path, 'w', encoding='utf-8') as f:
        json.dump(manifest.to_dict(), f, indent=2, ensure_ascii=False)

    return manifest_path


def read_manifest(manifest_path: Path) -> Optional[Manifest]:
    """
    读取 Manifest 文件

    Args:
        manifest_path: manifest 文件路径

    Returns:
        Manifest 对象，如果文件不存在或解析失败返回 None
    """
    if not manifest_path.exists():
        return None

    try:
        with open(manifest_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return Manifest.from_dict(data)
    except (json.JSONDecodeError, KeyError, TypeError):
        return None


def remove_manifest(manifest_path: Path) -> bool:
    """
    删除 manifest 文件

    Args:
        manifest_path: manifest 文件路径

    Returns:
        是否成功删除
    """
    if manifest_path.exists():
        manifest_path.unlink()
        return True
    return False
