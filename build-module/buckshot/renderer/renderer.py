"""
恶魔轮盘 — Renderer 实现

负责：
1. 状态分析：从 on_state_update 计算状态变更，生成结构化客户端事件
2. 事件转发：chat_broadcast / item_used 从 on_game_event 转发
3. 动作验证：预处理 AI 动作并转发到服务器
"""
import copy
from typing import Dict, Any, List, Optional, Tuple

from aiga_bricks import RendererBase
from aiga_bricks.utils.markers import (
    mark_renderer_descriptor,
    mark_client_actions,
)


# ========== 调试标记注册 ==========

mark_renderer_descriptor([
    ("is_my_turn",   "是否我方回合"),
    ("i_am_selector", "是否在选择弹药"),
])

mark_client_actions({
    "select_shells": ("game",   {"live": 1, "blank": 1}),
    "use_item":      ("game",   {"item": "magnifier"}),
    "shoot":         ("game",   {"target": "opponent"}),
    "chat_message":  ("system", {"text": "hello"}),
})

ITEM_EMOJI = {
    "magnifier": "🔍", "cigarette": "🚬", "beer": "🍺",
    "handcuffs": "🔒", "handsaw": "🪚",
    "burner_phone": "📱", "expired_medicine": "💊",
    "inverter": "🔄", "adrenaline": "💉",
}

ITEM_NAMES = {
    "magnifier": "放大镜", "cigarette": "香烟", "beer": "啤酒",
    "handcuffs": "手铐", "handsaw": "手锯",
    "burner_phone": "一次性手机", "expired_medicine": "过期药物",
    "inverter": "逆变器", "adrenaline": "肾上腺素",
}


class BuckshotRenderer(RendererBase):
    """恶魔轮盘 Renderer"""

    # ==================== 生命周期 ====================

    async def initialize(self) -> None:
        self._prev_view: Dict[str, Any] = {}
        self._announced_game_over = False
        self._player_name: Optional[str] = None
        self._turn_actions: List[str] = []
        await self.emit_client_event("initialized", {"player_id": self.player_id})

    async def cleanup(self) -> None:
        pass

    def get_filtered_state(self) -> Dict[str, Any]:
        return self._generate_player_view(self.state)

    # ==================== 状态 → 事件 ====================

    async def on_state_update(self, is_full: bool, state: Dict[str, Any], version: int) -> None:
        if not state:
            return

        view = self._generate_player_view(state)
        status = state.get("status", "")
        phase = state.get("phase", "")
        is_my_turn = view.get("is_my_turn", False)

        my = view.get("my_player") or {}
        self._player_name = my.get("nickname") or self._player_name

        # 推断本回合操作（对比前后状态 → 道具效果）
        new_actions = self._infer_turn_actions(self._prev_view, view)
        if new_actions:
            self._turn_actions.extend(new_actions)

        # 构建变更摘要（纯函数，无副作用）
        change_summary = self._build_change_summary(self._prev_view, view)

        # 按需清空 _turn_actions
        if phase == "shell_selection":
            self._turn_actions.clear()
        elif phase == "playing" and not is_my_turn:
            self._turn_actions.clear()

        # 统一发射状态
        await self._emit_state_update(state, view, change_summary)

        # 检测状态转换 → 发射阶段事件
        prev_status = self._prev_view.get("status")
        if status == "finished" and prev_status != "finished" and not self._announced_game_over:
            await self._emit_game_over(state, view)
            self._announced_game_over = True

        elif phase == "shell_selection":
            if view.get("i_am_selector"):
                await self._emit_action_request(state)

        elif phase == "playing":
            self._announced_game_over = False
            if is_my_turn:
                await self._emit_your_turn(view)

        self._prev_view = view

    # ==================== 游戏事件 → 客户端事件 ====================

    async def on_game_event(self, event_type: str, data: Dict[str, Any]) -> None:
        if event_type == "chat_broadcast":
            await self.emit_client_event("chat_broadcast", {
                "sender_name": data.get("sender_name", data.get("sender_id", "?")),
                "sender_id": data.get("sender_id", ""),
                "text": data.get("text", ""),
            })
        elif event_type == "item_used":
            pid = data.get("player_id", "")
            item = data.get("item", "")
            effect = data.get("effect", {})
            await self.emit_client_event("item_used", {
                "player_name": get_player_name(pid, self.state),
                "item": item,
                "item_name": ITEM_NAMES.get(item, item),
                "item_emoji": ITEM_EMOJI.get(item, "❓"),
                "effect_message": effect.get("message", ""),
                "is_self": pid == self.player_id,
            })

    # ==================== 事件构造 ====================

    async def _emit_state_update(self, state: Dict[str, Any], view: Dict[str, Any], change_summary: str) -> None:
        my = view.get("my_player") or {}
        opp = view.get("opponent") or {}
        shells = (state.get("chamber") or {}).get("shells", [])
        idx = (state.get("chamber") or {}).get("current_index", 0)
        rd = state.get("round") or {}

        await self.emit_client_event("state_update", {
            "phase": state.get("phase"),
            "status": state.get("status"),
            "is_my_turn": view.get("is_my_turn"),
            "round": rd.get("round_number", 1),
            "sub_round": rd.get("sub_round_number", 0),
            "my": {"hp": my.get("hp"), "max_hp": my.get("max_hp"),
                   "chances": my.get("chances"), "items": my.get("items", [])},
            "opponent": {"hp": opp.get("hp"), "max_hp": opp.get("max_hp"),
                         "chances": opp.get("chances"), "items": opp.get("items", [])},
            "chamber": self._build_chamber_payload(state, shells, idx),
            "change_summary": change_summary,
            "turn_actions": list(self._turn_actions),
        })

    async def _emit_your_turn(self, view: Dict[str, Any]) -> None:
        my = view.get("my_player") or {}
        opp = view.get("opponent") or {}
        await self.emit_client_event("your_turn", {
            "my_items": my.get("items", []),
            "my_hp": my.get("hp", 0),
            "my_max_hp": my.get("max_hp", 0),
            "opp_hp": opp.get("hp", 0),
            "opp_max_hp": opp.get("max_hp", 0),
            "turn_actions": list(self._turn_actions),
        })

    async def _emit_action_request(self, state: Dict[str, Any]) -> None:
        ss = state.get("shell_selection") or {}
        half = ss.get("half_shells", 0)
        config = state.get("config", {})
        key = str(half)
        live_r = config.get("live_constraints", {}).get(key, [0, half])
        blank_r = config.get("blank_constraints", {}).get(key, [0, half])
        await self.emit_client_event("action_request", {
            "half_shells": half,
            "live_constraint": live_r,
            "blank_constraint": blank_r,
            "message": f"请选择弹药配比：每人 {half} 发，实弹 ∈ {live_r}，空包弹 ∈ {blank_r}",
        })

    async def _emit_game_over(self, state: Dict[str, Any], view: Dict[str, Any]) -> None:
        winner = state.get("winner")
        if winner is None:
            msg = "游戏被终止"
        elif winner == self.player_id:
            msg = "🎉 恭喜你赢得了游戏！"
        else:
            msg = f"游戏结束，{get_player_name(winner, state)} 获胜"
        await self.emit_client_event("game_over", {
            "winner": winner,
            "is_me": winner == self.player_id,
            "reason": state.get("game_over_reason", ""),
            "message": msg,
        })

    # ==================== 客户端动作处理 ====================

    async def handle_client_event(self, event_type: str, data: Dict[str, Any]) -> None:
        if event_type == "chat_message":
            text = (data.get("text") or "").strip()
            if text and len(text) <= 500:
                await self.send_game_event("chat_message", {"text": text})
            return

        if event_type == "llm_output":
            reasoning = (data.get("reasoning") or "").strip()
            if reasoning:
                await self.send_game_event("llm_output", {
                    "sender_id": self.player_id,
                    "sender_name": self._player_name or self.player_id,
                    "reasoning": reasoning,
                    "action": data.get("action", ""),
                    "item": data.get("item", ""),
                    "target": data.get("target", ""),
                })
            return

        if event_type != "action":
            await self._error("Unknown event: " + event_type)
            return

        action = data.get("action", "")
        if action == "select_shells":
            await self._handle_select_shells(data)
        elif action == "use_item":
            await self._handle_use_item(data)
        elif action == "shoot":
            await self._handle_shoot(data)
        else:
            await self._error("Unknown action: " + action)

    async def _handle_select_shells(self, data: Dict[str, Any]) -> None:
        ss = (self.state or {}).get("shell_selection")
        if not ss:
            return await self._error("不在弹药选择阶段")
        half = ss["half_shells"]
        live, blank = data.get("live", 0), data.get("blank", 0)
        if live + blank != half:
            return await self._error(f"弹药总数必须为 {half}")
        config = (self.state or {}).get("config", {})
        key = str(half)
        live_r = config.get("live_constraints", {}).get(key, [0, half])
        blank_r = config.get("blank_constraints", {}).get(key, [0, half])
        if not (live_r[0] <= live <= live_r[1]):
            return await self._error(f"实弹数必须在 {live_r} 内")
        if not (blank_r[0] <= blank <= blank_r[1]):
            return await self._error(f"空包弹数必须在 {blank_r} 内")
        await self.send_game_event("select_shells", {"live": live, "blank": blank})

    async def _handle_use_item(self, data: Dict[str, Any]) -> None:
        item = data.get("item", "")
        state = self.state or {}
        view = self._generate_player_view(state)
        ok, err = self._validate_use_item(item, state, view)
        if not ok:
            await self._error(err)
            if view.get("is_my_turn"):
                await self._emit_your_turn(view)
            return
        await self.send_game_event("use_item", {"item": item})

    async def _handle_shoot(self, data: Dict[str, Any]) -> None:
        target = data.get("target", "")
        if target not in ("self", "opponent"):
            return await self._error("target 必须为 'self' 或 'opponent'")
        await self.send_game_event("shoot", {"target": target})

    # ==================== 动作校验（纯函数） ====================

    @staticmethod
    def _validate_use_item(item: str, state: Dict[str, Any], view: Dict[str, Any]) -> Tuple[bool, str]:
        if not item:
            return False, "item is required"
        if state.get("phase") != "playing":
            return False, "不在行动阶段"
        if not view.get("is_my_turn"):
            return False, "不是你的回合"
        my_items = view.get("my_player", {}).get("items", [])
        if item not in my_items:
            return False, f"你没有道具: {item}"
        chamber = state.get("chamber") or {}
        if item == "beer" and chamber.get("remaining", 0) <= 0:
            return False, "弹膛为空，无法使用啤酒"
        opponent = view.get("opponent") or {}
        if item == "handcuffs" and opponent.get("is_cuffed", False):
            return False, "对手已被铐住"
        my_player = view.get("my_player") or {}
        if item == "cigarette" and my_player.get("hp", 0) >= my_player.get("max_hp", 0):
            return False, "生命值已满，无法使用香烟"
        if item == "adrenaline" and not opponent.get("items"):
            return False, "对手没有道具"
        return True, ""

    # ==================== 状态分析 ====================

    def _generate_player_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        if not state:
            return {}
        view = copy.deepcopy(state)
        ss = state.get("shell_selection", {})
        items_revealed = ss.get("phase") == "done" if ss else True
        my_player, opponent = None, None
        for p in view.get("players", []):
            if p.get("id") == self.player_id:
                my_player = p
            else:
                opponent = p
        if opponent and not items_revealed:
            opponent["items"] = []
        view["is_my_turn"] = state.get("current_turn") == self.player_id
        view["my_player"] = my_player
        view["opponent"] = opponent
        if ss and ss.get("phase") in ("first_selecting", "second_selecting"):
            first_id, second_id = ss.get("first_selector"), ss.get("second_selector")
            if self.player_id == first_id and ss.get("phase") == "first_selecting":
                view["i_am_selector"], view["selector_role"] = True, "first"
            elif self.player_id == second_id and ss.get("phase") == "second_selecting":
                view["i_am_selector"], view["selector_role"] = True, "second"
            else:
                view["i_am_selector"], view["selector_role"] = False, None
        else:
            view["i_am_selector"], view["selector_role"] = False, None
        return view

    def _infer_turn_actions(self, prev: Dict[str, Any], curr: Dict[str, Any]) -> List[str]:
        """从前后状态对比推断本回合操作列表（纯函数）"""
        if not prev:
            return []
        my = curr.get("my_player") or {}
        prev_my = prev.get("my_player") or {}
        removed = set(prev_my.get("items", [])) - set(my.get("items", []))

        chamber = curr.get("chamber") or {}
        prev_chamber = prev.get("chamber") or {}
        shells = chamber.get("shells", [])
        prev_shells = prev_chamber.get("shells", [])
        idx = chamber.get("current_index", 0)
        prev_idx = prev_chamber.get("current_index", 0)
        opp = curr.get("opponent") or {}
        my_hp = my.get("hp", 0)
        prev_my_hp = prev_my.get("hp", 0)

        actions: List[str] = []
        for item_id in sorted(removed):
            emoji = ITEM_EMOJI.get(item_id, "❓")
            name = ITEM_NAMES.get(item_id, item_id)
            entry = ""
            if item_id == "magnifier" and idx < len(shells):
                s = shells[idx]
                entry = f"{emoji}{name}: 当前膛内是{'实弹🔴' if s == 'live' else '空包弹⚪️'}"
            elif item_id == "cigarette":
                heal = my_hp - prev_my_hp if my_hp > prev_my_hp else 1
                entry = f"{emoji}{name}: 恢复了{heal}点生命({my_hp}/{my.get('max_hp')})"
            elif item_id == "beer" and prev_idx < len(prev_shells):
                ejected = prev_shells[prev_idx]
                entry = f"{emoji}{name}: 退出了一发{'实弹🔴' if ejected == 'live' else '空包弹⚪️'}"
            elif item_id == "handcuffs" and opp.get("is_cuffed"):
                entry = f"{emoji}{name}: 铐住了{opp.get('nickname', '对手')}"
            elif item_id == "handsaw":
                entry = f"{emoji}{name}: 已激活，本回合伤害翻倍"
            elif item_id == "burner_phone":
                entry = f"{emoji}{name}: 随机查看了弹膛"
            elif item_id == "expired_medicine":
                diff = my_hp - prev_my_hp
                label = f"恢复了{diff}点" if diff > 0 else f"损失了{abs(diff)}点"
                entry = f"{emoji}{name}: {label}生命({my_hp}/{my.get('max_hp')})"
            elif item_id == "inverter" and idx < len(shells) and idx < len(prev_shells):
                old, new = prev_shells[idx], shells[idx]
                entry = f"{emoji}{name}: 子弹已反转({'实弹🔴→空包弹⚪️' if old == 'live' else '空包弹⚪️→实弹🔴'})"
            elif item_id == "adrenaline":
                entry = f"{emoji}{name}: 偷取并使用了对手道具"
            if entry:
                actions.append(entry)
        return actions

    def _build_change_summary(self, prev: Dict[str, Any], curr: Dict[str, Any]) -> str:
        """构建变更摘要文本（纯函数）"""
        if not prev:
            return "游戏开始"
        parts: List[str] = []
        my = curr.get("my_player") or {}
        prev_my = prev.get("my_player") or {}
        my_hp, prev_my_hp = my.get("hp", 0), prev_my.get("hp", 0)
        if my_hp < prev_my_hp:
            parts.append(f"你受到 {prev_my_hp - my_hp} 点伤害")
        elif my_hp > prev_my_hp:
            parts.append(f"你恢复了 {my_hp - prev_my_hp} 点生命")

        opp = curr.get("opponent") or {}
        prev_opp = prev.get("opponent") or {}
        opp_hp, prev_opp_hp = opp.get("hp", 0), prev_opp.get("hp", 0)
        if opp_hp < prev_opp_hp:
            parts.append(f"对手受到 {prev_opp_hp - opp_hp} 点伤害")

        removed = set(prev_my.get("items", [])) - set(my.get("items", []))
        added = set(my.get("items", [])) - set(prev_my.get("items", []))
        if removed:
            names = [f"{ITEM_EMOJI.get(x, '')}{ITEM_NAMES.get(x, x)}" for x in removed]
            parts.append(f"使用了 {' '.join(names)}")
        if added:
            names = [f"{ITEM_EMOJI.get(x, '')}{ITEM_NAMES.get(x, x)}" for x in added]
            parts.append(f"获得 {' '.join(names)}")

        chamber = curr.get("chamber") or {}
        prev_chamber = prev.get("chamber") or {}
        if chamber.get("remaining", 0) < prev_chamber.get("remaining", 0):
            parts.append(f"弹膛推进，剩余 {chamber['remaining']} 发")

        phase = curr.get("phase", "")
        if phase != prev.get("phase") and phase == "shell_selection":
            rd = curr.get("round") or {}
            parts.insert(0, f"第{rd.get('round_number', 1)}轮第{curr.get('sub_round', 1)}子轮次")

        return " | ".join(parts) if parts else "状态更新"

    # ==================== 渲染辅助 ====================

    def _build_chamber_payload(self, state: Dict[str, Any], shells: List[str], idx: int) -> Dict[str, Any]:
        if state.get("phase") == "shell_selection":
            return {"total_live": 0, "total_blank": 0,
                    "remaining": 0, "total": 0, "display": "装填中..."}
        return {"remaining": len(shells) - idx,
                "total": len(shells),
                "total_live": shells.count("live"),
                "total_blank": shells.count("blank"),
                "display": self._render_chamber(shells, idx)}

    def _render_chamber(self, shells: List[str], idx: int) -> str:
        if not shells:
            return "[空]"
        parts = []
        for i, s in enumerate(shells):
            marker = ("🔴" if s == "live" else "⚪️") if i < idx else "❓"
            cursor = "▼" if i == idx else ""
            parts.append(f"[{marker}]{cursor}")
        return " ".join(parts)

    async def _error(self, message: str) -> None:
        await self.emit_client_event("error", {"message": message})


# ==================== 模块级工具 ====================

def get_player_name(player_id: Optional[str], state: Dict[str, Any]) -> str:
    if not player_id or not state:
        return str(player_id)
    for p in state.get("players", []):
        if p.get("id") == player_id:
            return p.get("nickname", player_id)
    return str(player_id)
