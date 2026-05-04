"""
恶魔轮盘 — Renderer 实现

负责：
1. 状态过滤：生成玩家特定状态视图
2. 自然语言渲染：将游戏状态转为 AI 可读文本
3. 事件处理：服务端事件转换为客户端事件
4. 动作验证：预处理 AI 动作并转发到服务器
"""
import copy
from typing import Dict, Any, List, Optional

from aiga_bricks import RendererBase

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

    async def initialize(self) -> None:
        await self.emit_client_event("initialized", {"player_id": self.player_id})

    async def cleanup(self) -> None:
        pass

    def get_filtered_state(self) -> Dict[str, Any]:
        return self._generate_player_view(self.state)

    # ==================== 状态更新 ====================

    async def on_state_update(self, is_full: bool, state: Dict[str, Any], version: int) -> None:
        view = self._generate_player_view(state)
        message = self._render_state_message(state, view)
        await self.emit_client_event("state_update", {
            "state": view,
            "message": message,
            "is_my_turn": view.get("is_my_turn", False),
            "phase": state.get("phase"),
        })

    # ==================== 服务端事件 → 客户端事件 ====================

    async def on_game_event(self, event_type: str, data: Dict[str, Any]) -> None:
        handlers = {
            "sub_round_started": self._handle_sub_round_started,
            "shell_selection_required": self._handle_shell_selection_required,
            "shells_loaded": self._handle_shells_loaded,
            "shot_result": self._handle_shot_result,
            "item_used": self._handle_item_used,
            "sub_round_result": self._handle_sub_round_result,
            "round_ended": self._handle_round_ended,
            "game_ended": self._handle_game_ended,
            "chat_broadcast": self._handle_chat_broadcast,
        }
        handler = handlers.get(event_type)
        if handler:
            await handler(data)

    async def _handle_sub_round_started(self, data: Dict[str, Any]) -> None:
        await self.emit_client_event("sub_round_started", data)

    async def _handle_shell_selection_required(self, data: Dict[str, Any]) -> None:
        half = data["half_shells"]
        config = (self.state or {}).get("config", {})
        key = str(half)
        live_range = config.get("live_constraints", {}).get(key, [0, half])
        blank_range = config.get("blank_constraints", {}).get(key, [0, half])

        await self.emit_client_event("action_request", {
            "action_type": "select_shells",
            "half_shells": half,
            "live_constraint": live_range,
            "blank_constraint": blank_range,
            "message": (
                f"请选择弹药配比：每人 {half} 发，"
                f"实弹 ∈ {live_range}，空包弹 ∈ {blank_range}"
            ),
        })

    async def _handle_shells_loaded(self, data: Dict[str, Any]) -> None:
        await self.emit_client_event("shells_loaded", {})

    async def _handle_shot_result(self, data: Dict[str, Any]) -> None:
        shooter = data.get("shooter_id", "")
        target = data.get("target", "")
        shell = data.get("shell_type", "")
        damage = data.get("damage", 0)

        shell_text = "实弹🔴" if shell == "live" else "空包弹⚪️"
        if target == "self":
            msg = f"{get_player_name(shooter, self.state)} 射击自己！{shell_text}，造成 {damage} 点伤害"
        else:
            msg = f"{get_player_name(shooter, self.state)} 射击对手！{shell_text}，造成 {damage} 点伤害"

        await self.emit_client_event("shot_result", {
            **data,
            "message": msg,
        })

    async def _handle_item_used(self, data: Dict[str, Any]) -> None:
        pid = data.get("player_id", "")
        item = data.get("item", "")
        effect = data.get("effect", {})
        name = ITEM_NAMES.get(item, item)
        emoji = ITEM_EMOJI.get(item, "❓")
        msg = effect.get("message", f"{get_player_name(pid, self.state)} 使用了 {emoji}{name}")

        await self.emit_client_event("item_used", {
            **data,
            "item_name": name,
            "item_emoji": emoji,
            "message": msg,
        })

    async def _handle_sub_round_result(self, data: Dict[str, Any]) -> None:
        await self.emit_client_event("sub_round_result", data)

    async def _handle_round_ended(self, data: Dict[str, Any]) -> None:
        loser = data.get("loser_id", "")
        msg = f"第{data.get('round_number')}轮结束！{get_player_name(loser, self.state)} 本轮失败"

        await self.emit_client_event("round_ended", {
            **data,
            "message": msg,
        })

    async def _handle_game_ended(self, data: Dict[str, Any]) -> None:
        winner = data.get("winner_id")
        reason = data.get("reason", "")
        if winner == self.player_id:
            msg = "🎉 恭喜你赢得了游戏！"
        elif winner:
            msg = f"游戏结束，{get_player_name(winner, self.state)} 获胜"
        else:
            msg = "游戏被终止"

        await self.emit_client_event("game_ended", {
            **data,
            "message": msg,
        })

    async def _handle_chat_broadcast(self, data: Dict[str, Any]) -> None:
        await self.emit_client_event("chat_broadcast", data)

    # ==================== 客户端动作处理 ====================

    async def handle_client_event(self, event_type: str, data: Dict[str, Any]) -> None:
        if event_type == "chat_message":
            text = (data.get("text") or "").strip()
            if text and len(text) <= 500:
                await self.send_game_event("chat_message", {"text": text})
            return

        if event_type != "action":
            await self.emit_client_event("error", {"message": f"Unknown event: {event_type}"})
            return

        action = data.get("action", "")

        if action == "select_shells":
            await self._handle_select_shells_action(data)
        elif action == "use_item":
            await self._handle_use_item_action(data)
        elif action == "shoot":
            await self._handle_shoot_action(data)
        else:
            await self.emit_client_event("error", {"message": f"Unknown action: {action}"})

    async def _handle_select_shells_action(self, data: Dict[str, Any]) -> None:
        live = data.get("live", 0)
        blank = data.get("blank", 0)

        ss = (self.state or {}).get("shell_selection")
        if not ss:
            return await self._error("不在弹药选择阶段")

        half = ss["half_shells"]
        config = (self.state or {}).get("config", {})
        key = str(half)

        if live + blank != half:
            return await self._error(f"弹药总数必须为 {half}")

        live_range = config.get("live_constraints", {}).get(key, [0, half])
        if not (live_range[0] <= live <= live_range[1]):
            return await self._error(f"实弹数必须在 {live_range} 内")

        blank_range = config.get("blank_constraints", {}).get(key, [0, half])
        if not (blank_range[0] <= blank <= blank_range[1]):
            return await self._error(f"空包弹数必须在 {blank_range} 内")

        await self.send_game_event("select_shells", {"live": live, "blank": blank})

    async def _handle_use_item_action(self, data: Dict[str, Any]) -> None:
        item = data.get("item", "")
        if not item:
            return await self._error("item is required")

        view = self._generate_player_view(self.state or {})
        my_items = view.get("my_player", {}).get("items", [])
        if item not in my_items:
            return await self._error(f"你没有道具: {item}")

        await self.send_game_event("use_item", {"item": item})

    async def _handle_shoot_action(self, data: Dict[str, Any]) -> None:
        target = data.get("target", "")
        if target not in ("self", "opponent"):
            return await self._error("target 必须为 'self' 或 'opponent'")

        await self.send_game_event("shoot", {"target": target})

    # ==================== 辅助方法 ====================

    def _generate_player_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        if not state:
            return {}

        view = copy.deepcopy(state)
        players = view.get("players", [])

        # 道具可见性：phase != "done" 时隐藏对手道具
        ss = state.get("shell_selection", {})
        items_revealed = (ss.get("phase") == "done") if ss else True

        my_player = None
        opponent = None
        for p in players:
            if p.get("id") == self.player_id:
                my_player = p
            else:
                opponent = p

        if opponent and not items_revealed:
            opponent["items"] = []

        view["is_my_turn"] = state.get("current_turn") == self.player_id
        view["my_player"] = my_player
        view["opponent"] = opponent

        # 弹药选择相关
        if ss and ss.get("phase") in ("first_selecting", "second_selecting"):
            first_id = ss.get("first_selector")
            second_id = ss.get("second_selector")
            if self.player_id == first_id and ss.get("phase") == "first_selecting":
                view["i_am_selector"] = True
                view["selector_role"] = "first"
            elif self.player_id == second_id and ss.get("phase") == "second_selecting":
                view["i_am_selector"] = True
                view["selector_role"] = "second"
            else:
                view["i_am_selector"] = False
                view["selector_role"] = None
        else:
            view["i_am_selector"] = False
            view["selector_role"] = None

        return view

    def _render_state_message(self, state: Dict[str, Any], view: Dict[str, Any]) -> str:
        if not state:
            return "等待游戏开始..."

        status = state.get("status")
        phase = state.get("phase")

        if status == "waiting":
            count = len(state.get("players", []))
            return f"等待游戏开始... 当前 {count}/2 名玩家"

        if status == "finished":
            winner = state.get("winner")
            if winner == self.player_id:
                return "🎉 恭喜你赢得了游戏！"
            elif winner:
                return f"游戏结束，{get_player_name(winner, state)} 获胜"
            return "游戏结束"

        rd = state.get("round") or {}
        rn = rd.get("round_number", 1)
        sn = rd.get("sub_round_number", 0)

        if phase == "shell_selection":
            ss = state.get("shell_selection") or {}
            half = ss.get("half_shells", 0)
            total = half * 2

            if view.get("i_am_selector"):
                config = state.get("config", {})
                key = str(half)
                live_r = config.get("live_constraints", {}).get(key, [0, half])
                blank_r = config.get("blank_constraints", {}).get(key, [0, half])
                return (
                    f"🔫 恶魔轮盘 — 第{rn}轮 第{sn}子轮次\n\n"
                    f"装填弹药：总弹药 {total} 发（每人选 {half} 发）\n"
                    f"你是第 {view.get('selector_role')} 选择人\n"
                    f"实弹约束: {live_r}  空包弹约束: {blank_r}\n\n"
                    f"请选择 action: select_shells"
                )
            else:
                return f"等待对手选择弹药配比..."

        # playing phase
        my = view.get("my_player") or {}
        opp = view.get("opponent") or {}
        chamber = state.get("chamber") or {}
        shells = chamber.get("shells", [])
        idx = chamber.get("current_index", 0)

        # HP bars
        my_hp_bar = "❤️" * my.get("hp", 0) + "🖤" * (my.get("max_hp", 4) - my.get("hp", 0))
        opp_hp_bar = "❤️" * opp.get("hp", 0) + "🖤" * (opp.get("max_hp", 4) - opp.get("hp", 0))
        my_items = self._render_items_list(my.get("items", []))
        opp_items = self._render_items_list(opp.get("items", []))
        chamber_disp = self._render_chamber(shells, idx)

        if view.get("is_my_turn"):
            return (
                f"🔫 恶魔轮盘 — 第{rn}轮 第{sn}子轮次\n\n"
                f"❤️ 你的生命值: {my.get('hp')}/{my.get('max_hp')}  {my_hp_bar}\n"
                f"💀 对手生命值: {opp.get('hp')}/{opp.get('max_hp')}  {opp_hp_bar}\n"
                f"⭐ 机会: 你 {my.get('chances')} | 对手 {opp.get('chances')}\n\n"
                f"📦 弹膛: {chamber_disp}  (剩余 {chamber.get('remaining', 0)} 发)\n\n"
                f"🔧 你的道具: {my_items if my_items else '无'}\n"
                f"🔧 对手道具: {opp_items if opp_items else '无'}\n\n"
                f"轮到你了 — action: use_item 或 shoot"
            )
        else:
            return (
                f"🔫 恶魔轮盘 — 第{rn}轮 第{sn}子轮次\n\n"
                f"❤️ 你的生命值: {my.get('hp')}/{my.get('max_hp')}  {my_hp_bar}\n"
                f"💀 对手生命值: {opp.get('hp')}/{opp.get('max_hp')}  {opp_hp_bar}\n\n"
                f"📦 弹膛: {chamber_disp}  (剩余 {chamber.get('remaining', 0)} 发)\n\n"
                f"等待 {get_player_name(state.get('current_turn'), state)} 行动..."
            )

    def _render_hp_bar(self, hp: int, max_hp: int) -> str:
        return "❤️" * hp + "🖤" * (max_hp - hp)

    def _render_chamber(self, shells: List[str], idx: int) -> str:
        if not shells:
            return "[空]"
        parts = []
        for i, s in enumerate(shells):
            if i < idx:
                marker = "🔴" if s == "live" else "⚪️"
            else:
                marker = "❓"
            cursor = "▼" if i == idx else ""
            parts.append(f"[{marker}]{cursor}")
        return " ".join(parts)

    def _render_items_list(self, items: List[str]) -> str:
        result = []
        for i in items:
            emoji = ITEM_EMOJI.get(i, "❓")
            name = ITEM_NAMES.get(i, i)
            result.append(f"{emoji}{name}")
        return " ".join(result)

    async def _error(self, message: str) -> None:
        await self.emit_client_event("error", {"message": message})


def get_player_name(player_id: Optional[str], state: Dict[str, Any]) -> str:
    if not player_id or not state:
        return str(player_id)
    for p in state.get("players", []):
        if p.get("id") == player_id:
            return p.get("nickname", player_id)
    return str(player_id)
