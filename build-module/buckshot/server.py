"""
恶魔轮盘 (Buckshot Roulette) 服务器实现

实现 GameInterface 接口，供 AIGA 后端加载使用。
"""
import random
import time
import logging
from typing import Dict, Any, List, Optional

from aiga_bricks import GameInterface
from aiga_bricks.utils import relog
from aiga_bricks.utils.markers import (
    mark_event_descriptor,
    mark_server_descriptor,
    mark_game_actions,
)

from .state import GameConfig, Player, Chamber, ShellSelection, RoundInfo, GameState
from .items import draw_items, apply_item_effect, get_emoji, get_name, get_item_pool


# ========== 调试标记注册 ==========

mark_event_descriptor({
    "sub_round_started":        ["Round", "$round_number", "Sub-round", "$sub_round_number", "Shells", "$total_shells"],
    "shell_selection_required":  ["Half:", "$half_shells", "First:", "$is_first_selector"],
    "shells_loaded":             ["Shells loaded"],
    "shot_result":              ["$shooter_id", "→", "$target", "$shell_type", "dmg:$damage"],
    "item_used":                ["$player_id", "used", "$item"],
    "sub_round_result":         ["Loser:", "$loser_id", "Winner:", "$winner_id"],
    "round_ended":              ["Round", "$round_number", "Loser:", "$loser_id"],
    "game_ended":               ["Winner:", "$winner_id", "Reason:", "$reason"],
    "chat_broadcast":           ["$sender_name", ":", "$text"],
})

mark_server_descriptor([
    ("status",           "游戏状态"),
    ("phase",            "当前阶段"),
    ("current_turn",     "当前回合玩家"),
    ("turn_phase",       "回合阶段"),
    ("winner",           "获胜者"),
    ("game_over_reason", "结束原因"),
])

mark_game_actions({
    "sub_round_started": {"round_number": 1, "sub_round_number": 1, "half_shells": 2, "total_shells": 4},
    "shot_result":       {"shooter_id": "p_xxx", "target": "opponent", "shell_type": "live", "damage": 1, "shooter_hp": 5, "target_hp": 4},
    "item_used":         {"player_id": "p_xxx", "item": "magnifier", "effect": {"type": "reveal_shell", "message": "当前膛内是实弹"}},
    "sub_round_result":  {"loser_id": "p_xxx", "winner_id": "p_yyy", "match_hp": False},
    "round_ended":       {"round_number": 1, "loser_id": "p_xxx", "loser_hp": 0},
    "game_ended":        {"winner_id": "p_xxx", "reason": "chances_depleted"},
})

logger = relog(logging.getLogger(__name__), "buckshot-server")


class BuckshotGame(GameInterface):
    """恶魔轮盘游戏主类"""

    def __init__(self, game_id: str) -> None:
        super().__init__(game_id)
        self.config: Optional[GameConfig] = None
        self.state: Optional[GameState] = None
        self.players: List[Player] = []

    # ==================== GameInterface 标准方法 ====================

    def setup(self, config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        try:
            self.config = GameConfig.from_dict(config)
            self.config.validate()
            return None
        except (ValueError, TypeError) as e:
            logger.error("Invalid config: %s", str(e))
            return {"field": "config", "error": str(e)}

    async def initialize(self) -> bool:
        self.state = GameState.create_empty(self.game_id)
        logger.info("Buckshot game %s initialized", self.game_id)
        return True

    def get_state(self) -> Dict[str, Any]:
        if not self.state:
            return {}
        return self.state.to_dict()

    async def on_game_event(self, player_id: str, event_type: str, data: Dict[str, Any]) -> None:
        if event_type == "select_shells":
            await self._handle_select_shells(player_id, data)
        elif event_type == "use_item":
            await self._handle_use_item(player_id, data)
        elif event_type == "shoot":
            await self._handle_shoot(player_id, data)
        elif event_type == "chat_message":
            await self._handle_chat_message(player_id, data)
        elif event_type == "llm_output":
            await self._handle_llm_output(player_id, data)

    async def on_system_event(self, event_type: str, data: Dict[str, Any]) -> Dict[str, Any]:
        handlers = {
            "add_player": self._handle_add_player,
            "start_game": self._handle_start_game,
            "kick_player": self._handle_kick_player,
            "force_end": self._handle_force_end,
            "force_stop": self._handle_force_stop,
        }
        handler = handlers.get(event_type)
        if handler:
            return await handler(data)
        return {"success": False, "message": f"Unknown system event: {event_type}"}

    def is_game_over(self) -> bool:
        return self.state is not None and self.state.status == "finished"

    def is_full(self) -> bool:
        return len(self.players) >= 2

    # ==================== 系统事件处理 ====================

    async def _handle_add_player(self, data: Dict[str, Any]) -> Dict[str, Any]:
        player_id = data.get("player_id")
        nickname = data.get("nickname", "Unknown")
        if not player_id:
            return {"success": False, "message": "player_id is required"}
        if len(self.players) >= 2:
            return {"success": False, "message": "Game is full"}
        for p in self.players:
            if p.id == player_id:
                return {"success": False, "message": "Player already exists"}

        # 分配角色
        role = "dealer" if len(self.players) == 0 else "challenger"
        player = Player(id=player_id, nickname=nickname, role=role)
        self.players.append(player)
        if self.state:
            self.state.players.append(player)
        logger.info("Player %s (%s) joined as %s", player_id, nickname, role)
        await self.notify_state_changed(True)
        return {"success": True, "message": f"Player {nickname} joined as {role}"}

    async def _handle_start_game(self, data: Dict[str, Any]) -> Dict[str, Any]:
        if not self.state or self.state.status != "waiting":
            return {"success": False, "message": "Game is not in waiting status"}
        if len(self.players) < 2:
            return {"success": False, "message": "Not enough players (need 2)"}

        # 初始化配置
        self.state.config = self.config.to_dict() if self.config else {}

        # 设置 chances 和首轮先手
        for p in self.players:
            p.chances = self.config.initial_chances

        await self._start_round(1)
        return {"success": True, "message": "Game started"}

    async def _handle_kick_player(self, data: Dict[str, Any]) -> Dict[str, Any]:
        player_id = data.get("player_id")
        if not player_id:
            return {"success": False, "message": "player_id required"}

        self.players = [p for p in self.players if p.id != player_id]
        if self.state:
            self.state.players = [p for p in self.state.players if p.id != player_id]
            # 对手自动获胜
            if self.players:
                self.state.winner = self.players[0].id
            self.state.status = "finished"
            self.state.game_over_reason = "player_kicked"
            await self.notify_state_changed(True)
            await self._emit_game_ended("player_kicked")

        return {"success": True, "message": "Player kicked"}

    async def _handle_force_end(self, data: Dict[str, Any]) -> Dict[str, Any]:
        if self.state:
            self.state.status = "finished"
            self.state.game_over_reason = "force_end"
            await self.notify_state_changed(True)
            await self._emit_game_ended("force_end")
        return {"success": True, "message": "Game force ended"}

    async def _handle_force_stop(self, data: Dict[str, Any]) -> Dict[str, Any]:
        if self.state:
            self.state.status = "finished"
            self.state.game_over_reason = "force_stop"
            await self.notify_state_changed(True)
        return {"success": True, "message": "Game force stopped"}

    # ==================== 游戏事件处理 ====================

    async def _handle_select_shells(self, player_id: str, data: Dict[str, Any]) -> None:
        ss = self.state.shell_selection
        if not ss:
            return

        # 验证阶段
        if ss.phase not in ("first_selecting", "second_selecting"):
            return

        expected_player = ss.first_selector if ss.phase == "first_selecting" else ss.second_selector
        if player_id != expected_player:
            return

        live = data.get("live", 0)
        blank = data.get("blank", 0)
        half = ss.half_shells

        # 验证总和
        if live + blank != half:
            return

        # 验证约束
        key = str(half)
        live_constraint = self.config.live_constraints.get(key, [0, half])
        blank_constraint = self.config.blank_constraints.get(key, [0, half])

        if not (live_constraint[0] <= live <= live_constraint[1]):
            return
        if not (blank_constraint[0] <= blank <= blank_constraint[1]):
            return

        # 记录选择
        ss.choices[player_id] = {"live": live, "blank": blank}

        if ss.phase == "first_selecting":
            # 第一选择人完成，轮到第二选择人
            ss.phase = "second_selecting"
            await self.notify_state_changed(True)
            await self.emit_game_event(ss.second_selector, "shell_selection_required", {
                "half_shells": half,
                "is_first_selector": False,
            })
        else:
            # 两人都完成 → 装弹
            await self._load_chamber()

    async def _handle_use_item(self, player_id: str, data: Dict[str, Any]) -> None:
        if not self.state or self.state.phase != "playing":
            return
        if self.state.current_turn != player_id:
            return

        item_id = data.get("item", "")
        player = self.state.get_player(player_id)
        if not player or item_id not in player.items:
            return

        opponent = self.state.get_other_player(player_id)
        if not opponent:
            return

        # 检查特殊限制
        if item_id == "beer" and self.state.chamber.is_empty:
            return  # 弹膛空时啤酒无效（应由装填处理）
        if item_id == "handcuffs" and opponent.is_cuffed:
            return  # 对手已被铐

        # 移除道具
        player.items.remove(item_id)

        # 应用效果
        effect = apply_item_effect(item_id, player, opponent, self.config, self.state.chamber, self)
        logger.info("Player %s used %s → %s", player_id, item_id, effect.get("type"))

        # 状态同步 + 事件
        await self.notify_state_changed(True)
        await self._emit_item_used(player_id, item_id, effect)

        # 啤酒不消耗回合，仍然道具阶段
        if item_id == "beer":
            return

        # 过期药物或肾上腺素可能导致 HP 归零
        if player.hp <= 0:
            await self._end_round(player_id)
        elif opponent.hp <= 0:
            await self._end_round(opponent.id)

    async def _handle_shoot(self, player_id: str, data: Dict[str, Any]) -> None:
        if not self.state or self.state.phase != "playing":
            return
        if self.state.current_turn != player_id:
            return

        target = data.get("target", "")
        if target not in ("self", "opponent"):
            return

        chamber = self.state.chamber
        if not chamber or chamber.is_empty:
            return

        player = self.state.get_player(player_id)
        opponent = self.state.get_other_player(player_id)
        if not player or not opponent:
            return

        # 获取当前子弹
        shell = chamber.current_shell
        chamber.current_index += 1

        # 结算
        is_target_self = (target == "self")
        damage_multiplier = 2 if self.state.handsaw_active else 1
        self.state.handsaw_active = False

        shooter_hp_before = player.hp
        target_player = player if is_target_self else opponent
        target_hp_before = target_player.hp

        if shell == "live":
            damage = 1 * damage_multiplier
            target_player.hp = max(0, target_player.hp - damage)
        else:
            damage = 0

        # 回合切换逻辑
        extra_turn = (shell == "blank" and is_target_self)
        if extra_turn:
            self.state.turn_phase = "item_phase"

        logger.info("Shoot: %s → %s, shell=%s, damage=%d, extra_turn=%s",
                     player_id, target, shell, damage, extra_turn)

        # 发送射击结果
        await self._emit_shot_result(player_id, target, shell, damage, player.hp,
                                     target_player.hp, is_target_self)

        # 检查 HP 归零 → 轮次结束
        if player.hp <= 0:
            await self._end_round(player_id)
            return
        if opponent.hp <= 0:
            await self._end_round(opponent.id)
            return

        # 检查弹药耗尽
        if chamber.is_empty:
            await self._end_sub_round()
            return

        # 回合切换
        if not extra_turn:
            await self._switch_turn()
        else:
            # extra_turn: 同一玩家继续，回合阶段已重置，通知一次
            await self.notify_state_changed(True)

    async def _handle_chat_message(self, player_id: str, data: Dict[str, Any]) -> None:
        text = (data.get("text") or "").strip()
        if not text or len(text) > 500:
            return
        sender = self.state.get_player(player_id) if self.state else None
        sender_name = sender.nickname if sender else player_id
        await self._emit_chat_broadcast(player_id, sender_name, text, int(time.time()))

    async def _handle_llm_output(self, player_id: str, data: Dict[str, Any]) -> None:
        reasoning = (data.get("reasoning") or "").strip()
        action = data.get("action", "")
        if not reasoning:
            return
        sender = self.state.get_player(player_id) if self.state else None
        sender_name = data.get("sender_name") or (sender.nickname if sender else player_id)
        for p in self.players:
            await self.emit_game_event(p.id, "llm_output", {
                "sender_id": player_id,
                "sender_name": sender_name,
                "reasoning": reasoning,
                "action": action,
                "item": data.get("item", ""),
                "target": data.get("target", ""),
            })

    # ==================== 轮次/子轮次管理 ====================

    async def _start_round(self, round_number: int) -> None:
        """开始新轮次"""
        # 设置 HP
        hp = random.randint(self.config.hp_min, self.config.hp_max)
        for p in self.players:
            p.hp = hp
            p.max_hp = hp
            p.items = []
            p.is_cuffed = False
            p.cuffed_turns_remaining = 0

        self.state.round = RoundInfo(round_number=round_number, sub_round_number=0)
        self.state.phase = "shell_selection"
        self.state.status = "playing"
        self.state.last_sub_round_loser = None

        # 确定全局先手
        if round_number == 1:
            fp = self.config.first_player
            if fp == "random":
                fp = random.choice(["dealer", "challenger"])
            for p in self.players:
                if p.role == fp:
                    self.state.last_sub_round_loser = None  # 首轮无历史
                    self.state.current_turn = p.id
                    break
        else:
            # 上一轮存活方先手（对方输了机会-1，但HP被重置了）
            # 在 _end_round 中对方 chances-1 但存活方继续
            # 这里：上一轮的 winner（存活方）先手
            # 使用 last_sub_round_loser 的反向
            pass

        logger.info("Round %d started, HP=%d", round_number, hp)
        await self._start_sub_round()

    async def _end_round(self, loser_id: str) -> None:
        """结束当前轮次"""
        loser = self.state.get_player(loser_id)
        winner = self.state.get_other_player(loser_id)

        if not loser or not winner:
            return

        loser.chances -= 1
        self.state.phase = "finished"

        logger.info("Round %d ended, loser=%s(chances:%d)", self.state.round.round_number, loser_id, loser.chances)

        await self.notify_state_changed(True)
        await self._emit_round_ended(loser_id)

        # 判定游戏结束
        if loser.chances <= 0:
            self.state.status = "finished"
            self.state.winner = winner.id
            self.state.game_over_reason = "chances_depleted"
            await self.notify_state_changed(True)
            await self._emit_game_ended("chances_depleted")
            return

        # 进入下一轮
        await self._start_round(self.state.round.round_number + 1)

    async def _start_sub_round(self) -> None:
        """开始子轮次：抽道具，设置弹药选择"""
        self.state.round.sub_round_number += 1

        # half_shells 随机
        half = random.randint(self.config.half_min_shells, self.config.half_max_shells)

        # 道具抽取（隐藏，仅自己可见）
        for p in self.players:
            p.items = draw_items(self.config.enable_extended_items,
                                 self.config.items_per_refill, p.items,
                                 self.config.max_items)

        # 确定弹药选择顺序
        # 规则：后手先选（第一选择人），先手后选（第二选择人）
        mid = self.state.round.sub_round_number
        if mid == 1:
            # 首个子轮次：按全局轮次规则
            # 首轮: 按配置的 first_player 确定先手
            # 后续轮次: 上一轮存活方先手（已在 _start_round 设置了 current_turn）
            if self.state.current_turn:
                first_mover = self.state.current_turn  # 回合先手
        else:
            # 后续子轮次：上一子轮次输家是回合先手
            if self.state.last_sub_round_loser:
                first_mover = self.state.last_sub_round_loser
            else:
                # fallback
                first_mover = self.players[0].id

        last_mover = self.state.get_opponent_id(first_mover)

        # 后手(第一选择人)先选弹药，先手(第二选择人)后选
        self.state.shell_selection = ShellSelection(
            half_shells=half,
            phase="first_selecting",
            first_selector=last_mover,
            second_selector=first_mover,
        )
        self.state.current_turn = first_mover
        self.state.turn_phase = "item_phase"
        self.state.phase = "shell_selection"

        logger.info("Sub-round %d started, half_shells=%d, first_selector=%s",
                     mid, half, last_mover)

        await self.notify_state_changed(True)

        # 广播子轮次开始
        for p in self.players:
            await self.emit_game_event(p.id, "sub_round_started", {
                "round_number": self.state.round.round_number,
                "sub_round_number": mid,
                "half_shells": half,
                "total_shells": half * 2,
            })

        # 通知第一选择人
        await self.emit_game_event(last_mover, "shell_selection_required", {
            "half_shells": half,
            "is_first_selector": True,
        })

    async def _end_sub_round(self) -> None:
        """子轮次结束：判定输家"""
        if not self.players or len(self.players) < 2:
            return

        p0 = self.players[0]
        p1 = self.players[1]

        # HP 低者为输家
        if p0.hp < p1.hp:
            loser_id, winner_id = p0.id, p1.id
        elif p1.hp < p0.hp:
            loser_id, winner_id = p1.id, p0.id
        else:
            # HP 相同，保持上次结果或默认
            if self.state.last_sub_round_loser:
                loser_id = self.state.last_sub_round_loser
            else:
                loser_id = p1.id  # 后手默认输
            winner_id = self.state.get_opponent_id(loser_id)

        self.state.last_sub_round_loser = loser_id

        logger.info("Sub-round ended, loser=%s, winner=%s", loser_id, winner_id)

        for p in self.players:
            await self.emit_game_event(p.id, "sub_round_result", {
                "loser_id": loser_id,
                "winner_id": winner_id,
                "match_hp": p0.hp == p1.hp,
            })

        # 进入下一子轮次
        await self._start_sub_round()

    async def _load_chamber(self) -> None:
        """将双方弹药选择合并，随机打乱，装入弹膛，公开道具"""
        ss = self.state.shell_selection
        if not ss:
            return

        shells = []
        for pid, choice in ss.choices.items():
            shells.extend(["live"] * choice["live"] + ["blank"] * choice["blank"])

        random.shuffle(shells)

        self.state.chamber = Chamber(
            shells=shells,
            current_index=0,
            total_shells=len(shells),
        )
        ss.phase = "done"
        self.state.phase = "playing"

        # 道具公开（由状态中 ss.phase="done" 标记）
        logger.info("Chamber loaded: %d shells, %d live, %d blank",
                     len(shells),
                     shells.count("live"),
                     shells.count("blank"))

        await self.notify_state_changed(True)
        for p in self.players:
            await self.emit_game_event(p.id, "shells_loaded", {})

    async def _switch_turn(self) -> None:
        """切换回合（考虑手铐）"""
        current = self.state.current_turn
        next_player_id = self.state.get_opponent_id(current)
        if not next_player_id:
            return

        next_player = self.state.get_player(next_player_id)

        if next_player and next_player.is_cuffed:
            # 跳过被铐玩家回合
            next_player.is_cuffed = False
            next_player.cuffed_turns_remaining = 0
            logger.info("Player %s is cuffed, skipping turn", next_player_id)

            # 继续由当前玩家操作
            self.state.turn_phase = "item_phase"
            self.state.handsaw_active = False

            await self.notify_state_changed(True)
            for p in self.players:
                await self.emit_game_event(p.id, "item_used", {
                    "player_id": current,
                    "item": "handcuffs",
                    "effect": {"type": "cuff_triggered", "message": f"{next_player.nickname} 被铐住，跳过回合"},
                })
            return

        self.state.current_turn = next_player_id
        self.state.turn_phase = "item_phase"
        self.state.handsaw_active = False
        await self.notify_state_changed(True)

    # ==================== 事件发送方法 ====================

    async def _emit_shot_result(self, shooter_id: str, target: str, shell_type: str,
                                 damage: int, shooter_hp: int, target_hp: int,
                                 is_target_self: bool) -> None:
        for p in self.players:
            await self.emit_game_event(p.id, "shot_result", {
                "shooter_id": shooter_id,
                "target": target,
                "shell_type": shell_type,
                "damage": damage,
                "shooter_hp": shooter_hp,
                "target_hp": target_hp,
            })

    async def _emit_item_used(self, player_id: str, item: str, effect: Dict[str, Any]) -> None:
        for p in self.players:
            await self.emit_game_event(p.id, "item_used", {
                "player_id": player_id,
                "item": item,
                "effect": effect,
            })

    async def _emit_round_ended(self, loser_id: str) -> None:
        for p in self.players:
            await self.emit_game_event(p.id, "round_ended", {
                "round_number": self.state.round.round_number,
                "loser_id": loser_id,
                "loser_hp": 0,
            })

    async def _emit_chat_broadcast(self, sender_id: str, sender_name: str, text: str, timestamp: int) -> None:
        for p in self.players:
            await self.emit_game_event(p.id, "chat_broadcast", {
                "sender_id": sender_id,
                "sender_name": sender_name,
                "text": text,
                "timestamp": timestamp,
            })

    async def _emit_game_ended(self, reason: str) -> None:
        for p in self.players:
            await self.emit_game_event(p.id, "game_ended", {
                "winner_id": self.state.winner,
                "reason": reason,
            })
