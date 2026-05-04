"""
恶魔轮盘 — 数据类型定义

包含游戏配置、玩家状态、游戏状态的数据类及序列化方法。
"""
from dataclasses import dataclass, field, asdict
from typing import Dict, Any, List, Optional


@dataclass
class GameConfig:
    """游戏配置"""
    initial_chances: int = 3
    hp_min: int = 4
    hp_max: int = 6
    half_min_shells: int = 1
    half_max_shells: int = 3
    live_constraints: Dict[str, List[int]] = field(default_factory=lambda: {
        "1": [0, 1], "2": [0, 2], "3": [1, 2]
    })
    blank_constraints: Dict[str, List[int]] = field(default_factory=lambda: {
        "1": [0, 1], "2": [0, 2], "3": [1, 2]
    })
    items_per_refill: int = 2
    max_items: int = 8
    enable_extended_items: bool = False
    first_player: str = "dealer"

    @classmethod
    def from_dict(cls, config: Dict[str, Any]) -> "GameConfig":
        game_settings = config.get("game_settings", {})
        hp_settings = config.get("hp_settings", {})
        shell_settings = config.get("shell_settings", {})
        item_settings = config.get("item_settings", {})

        return cls(
            initial_chances=game_settings.get("initial_chances", 3),
            hp_min=hp_settings.get("hp_min", 4),
            hp_max=hp_settings.get("hp_max", 6),
            half_min_shells=shell_settings.get("half_min_shells", 1),
            half_max_shells=shell_settings.get("half_max_shells", 3),
            live_constraints=shell_settings.get("live_constraints", {"1": [0, 1], "2": [0, 2], "3": [1, 2]}),
            blank_constraints=shell_settings.get("blank_constraints", {"1": [0, 1], "2": [0, 2], "3": [1, 2]}),
            items_per_refill=item_settings.get("items_per_refill", 2),
            max_items=item_settings.get("max_items", 8),
            enable_extended_items=item_settings.get("enable_extended_items", False),
            first_player=game_settings.get("first_player", "dealer"),
        )

    def validate(self):
        if not (1 <= self.initial_chances <= 10):
            raise ValueError("initial_chances must be between 1 and 10")
        if not (1 <= self.hp_min <= self.hp_max <= 10):
            raise ValueError("invalid hp range")
        if not (1 <= self.half_min_shells <= self.half_max_shells <= 5):
            raise ValueError("invalid half_shells range")
        if not (0 <= self.items_per_refill <= 5):
            raise ValueError("items_per_refill must be between 0 and 5")
        if not (1 <= self.max_items <= 10):
            raise ValueError("max_items must be between 1 and 10")
        if self.first_player not in ("dealer", "challenger", "random"):
            raise ValueError("first_player must be dealer/challenger/random")

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Player:
    """玩家状态"""
    id: str
    nickname: str = ""
    role: str = ""  # "dealer" or "challenger"
    hp: int = 4
    max_hp: int = 4
    chances: int = 3
    items: List[str] = field(default_factory=list)
    is_cuffed: bool = False
    cuffed_turns_remaining: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Chamber:
    """弹膛状态"""
    shells: List[str] = field(default_factory=list)  # "live" or "blank"
    current_index: int = 0
    total_shells: int = 0

    @property
    def remaining(self) -> int:
        return len(self.shells) - self.current_index

    @property
    def is_empty(self) -> bool:
        return self.current_index >= len(self.shells)

    @property
    def current_shell(self) -> Optional[str]:
        if self.is_empty:
            return None
        return self.shells[self.current_index]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "shells": self.shells,
            "current_index": self.current_index,
            "total_shells": self.total_shells,
            "remaining": self.remaining,
        }


@dataclass
class ShellSelection:
    """弹药选择状态"""
    half_shells: int = 0
    phase: str = "waiting"  # "waiting" | "first_selecting" | "second_selecting" | "done"
    choices: Dict[str, Dict[str, int]] = field(default_factory=dict)
    first_selector: str = ""   # 先选弹药的玩家ID（回合后手）
    second_selector: str = ""  # 后选弹药的玩家ID（回合先手）

    def to_dict(self) -> Dict[str, Any]:
        return {
            "half_shells": self.half_shells,
            "phase": self.phase,
            "choices": self.choices,
            "first_selector": self.first_selector,
            "second_selector": self.second_selector,
        }


@dataclass
class RoundInfo:
    """轮次信息"""
    round_number: int = 0
    sub_round_number: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "round_number": self.round_number,
            "sub_round_number": self.sub_round_number,
        }


@dataclass
class GameState:
    """游戏完整状态"""
    game_id: str = ""
    status: str = "waiting"  # "waiting" | "playing" | "finished"
    phase: str = "waiting"   # "waiting" | "shell_selection" | "playing" | "finished"
    players: List[Player] = field(default_factory=list)
    config: Dict[str, Any] = field(default_factory=dict)
    round: Optional[RoundInfo] = None
    chamber: Optional[Chamber] = None
    shell_selection: Optional[ShellSelection] = None
    current_turn: Optional[str] = None
    turn_phase: str = "item_phase"  # "item_phase" | "shooting_phase"
    handsaw_active: bool = False
    winner: Optional[str] = None
    game_over_reason: Optional[str] = None
    last_sub_round_loser: Optional[str] = None

    def get_player(self, player_id: str) -> Optional[Player]:
        for p in self.players:
            if p.id == player_id:
                return p
        return None

    def get_other_player(self, player_id: str) -> Optional[Player]:
        for p in self.players:
            if p.id != player_id:
                return p
        return None

    def get_opponent_id(self, player_id: str) -> Optional[str]:
        other = self.get_other_player(player_id)
        return other.id if other else None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "game_id": self.game_id,
            "status": self.status,
            "phase": self.phase,
            "players": [p.to_dict() for p in self.players],
            "config": self.config,
            "round": self.round.to_dict() if self.round else None,
            "chamber": self.chamber.to_dict() if self.chamber else None,
            "shell_selection": self.shell_selection.to_dict() if self.shell_selection else None,
            "current_turn": self.current_turn,
            "turn_phase": self.turn_phase,
            "handsaw_active": self.handsaw_active,
            "winner": self.winner,
            "game_over_reason": self.game_over_reason,
            "last_sub_round_loser": self.last_sub_round_loser,
        }

    @classmethod
    def create_empty(cls, game_id: str) -> "GameState":
        return cls(game_id=game_id)
