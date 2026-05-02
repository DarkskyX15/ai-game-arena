"""
猜数字 Pro Plus Renderer 实现

继承自 RendererBase，负责：
1. 状态过滤：生成玩家特定的状态视图
2. 自然语言渲染：将游戏状态转换为 AI 可理解的文本描述
3. 事件处理：处理服务端游戏事件并转换为客户端事件
4. 动作验证：预处理用户代码发送的客户端事件
"""
import copy
from typing import Dict, Any, List, Optional

from aiga_bricks import RendererBase
from aiga_bricks.utils.markers import (
    mark_renderer_descriptor,
    mark_client_actions,
)

# ========== 调试标记注册 ==========

mark_renderer_descriptor([
    ("is_my_turn",        "是否我方回合"),
    ("remaining_guesses", "剩余猜测次数"),
])

mark_client_actions({
    "guess": ("game",   {"guess_number": 50}),
    "ready":         ("system", {}),
    "leave":         ("system", {}),
})


class GuessNumberRenderer(RendererBase):
    """猜数字游戏 Renderer"""

    async def initialize(self) -> None:
        """
        初始化渲染器

        在服务器总线处理函数注入后调用
        """
        await self.emit_client_event("initialized", {"player_id": self.player_id})

    async def cleanup(self) -> None:
        """清理资源"""
        pass

    def get_filtered_state(self) -> Dict[str, Any]:
        """返回当前玩家的过滤后游戏状态"""
        return self._generate_player_view(self.state)

    async def on_state_update(self, is_full: bool, state: Dict[str, Any], version: int) -> None:
        """
        处理状态更新

        Args:
            is_full: 是否为全量更新
            state: 游戏状态
            version: 状态版本
        """
        # 生成玩家特定视图
        view = self._generate_player_view(state)

        # 渲染自然语言描述
        message = self._render_state_message(state, view)

        # 发送 state_update 事件
        await self.emit_client_event("state_update", {
            "state": view,
            "message": message,
            "is_my_turn": view.get("is_my_turn", False),
            "remaining_guesses": view.get("remaining_guesses", 0),
            "valid_range": view.get("valid_range", [1, 100])
        })

    async def on_game_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """
        处理服务端游戏事件

        Args:
            event_type: 事件类型
            data: 事件数据
        """
        handlers = {
            "round_started": self._handle_round_started,
            "guess_result": self._handle_guess_result,
            "turn_switched": self._handle_turn_switched,
            "round_ended": self._handle_round_ended,
            "game_ended": self._handle_game_ended,
        }

        handler = handlers.get(event_type)
        if handler:
            await handler(data)

    async def handle_client_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """
        处理客户端事件（用户代码发送）

        Args:
            event_type: 事件类型
            data: 事件数据
        """
        if event_type == "action":
            action = data.get("action")

            if action == "guess":
                await self._handle_guess_action(data)
            else:
                await self.emit_client_event("error", {"message": f"未知动作: {action}"})
        else:
            await self.emit_client_event("error", {"message": f"未知事件类型: {event_type}"})

    # ==================== 事件处理方法 ====================

    async def _handle_round_started(self, data: Dict[str, Any]) -> None:
        """处理轮次开始事件"""
        await self.emit_client_event("round_started", {
            "round_number": data["round_number"],
            "min_number": data["min_number"],
            "max_number": data["max_number"],
            "first_player": data["first_player"],
            "first_player_nickname": self._get_player_nickname(data["first_player"])
        })

    async def _handle_guess_result(self, data: Dict[str, Any]) -> None:
        """处理猜测结果事件"""
        result_messages = {
            "too_low": f"猜测 {data['guess_number']} 太小了",
            "too_high": f"猜测 {data['guess_number']} 太大了",
            "correct": f"🎉 猜中了！答案是 {data['guess_number']}"
        }

        await self.emit_client_event("guess_result", {
            "player_id": data["player_id"],
            "player_nickname": self._get_player_nickname(data["player_id"]),
            "guess_number": data["guess_number"],
            "result": data["result"],
            "message": result_messages.get(data["result"], "未知结果")
        })

    async def _handle_turn_switched(self, data: Dict[str, Any]) -> None:
        """处理回合切换事件"""
        if data["current_player"] == self.player_id:
            # 轮到当前玩家，发送 your_turn 事件
            view = self._generate_player_view(self.state)
            current_round = self._get_current_round(self.state)

            await self.emit_client_event("your_turn", {
                "valid_range": view.get("valid_range", [1, 100]),
                "remaining_guesses": view.get("remaining_guesses", 0),
                "hint": f"请猜测一个 {view['valid_range'][0]} 到 {view['valid_range'][1]} 之间的数字",
                "guess_history": current_round.get("guess_history", []) if current_round else []
            })

    async def _handle_round_ended(self, data: Dict[str, Any]) -> None:
        """处理轮次结束事件"""
        winner_nickname = None
        if data.get("winner"):
            winner_nickname = self._get_player_nickname(data["winner"])

        # 获取当前比分
        scores = {}
        state = self.state or {}
        for player in state.get("players", []):
            scores[player["id"]] = player.get("wins", 0)

        await self.emit_client_event("round_ended", {
            "round_number": data["round_number"],
            "winner": data["winner"],
            "winner_nickname": winner_nickname,
            "target_number": data["target_number"],
            "scores": scores
        })

    async def _handle_game_ended(self, data: Dict[str, Any]) -> None:
        """处理游戏结束事件"""
        winner_nickname = None
        if data.get("winner"):
            winner_nickname = self._get_player_nickname(data["winner"])

        await self.emit_client_event("game_ended", {
            "winner": data["winner"],
            "winner_nickname": winner_nickname,
            "final_scores": data["final_scores"],
            "reason": data["reason"]
        })

    async def _handle_guess_action(self, data: Dict[str, Any]) -> None:
        """处理猜测动作"""
        guess_number = data.get("guess_number")

        # 验证是否轮到当前玩家
        current_round = self._get_current_round(self.state)
        if not current_round or current_round.get("current_player") != self.player_id:
            await self.emit_client_event("error", {"message": "还未轮到你"})
            return

        # 验证猜测数字
        view = self._generate_player_view(self.state)
        valid_range = view.get("valid_range", [1, 100])

        if not isinstance(guess_number, int) or guess_number < valid_range[0] or guess_number > valid_range[1]:
            await self.emit_client_event("error", {
                "message": f"猜测数字必须在 {valid_range[0]} 到 {valid_range[1]} 之间"
            })
            return

        # 发送 game_event 到服务器
        await self.send_game_event("guess", {"guess_number": guess_number})

    # ==================== 辅助方法 ====================

    def _generate_player_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """生成玩家特定视图"""
        if not state:
            return {}

        view = copy.deepcopy(state)

        # 获取当前轮次
        current_round = self._get_current_round(state)
        if not current_round:
            return view

        # 添加计算属性
        view["is_my_turn"] = current_round.get("current_player") == self.player_id
        view["my_wins"] = self._get_player_wins(state, self.player_id)
        view["opponent_wins"] = self._get_opponent_wins(state, self.player_id)
        view["remaining_guesses"] = state.get("config", {}).get("max_guesses", 20) - current_round.get("guess_count", 0)
        view["valid_range"] = self._calculate_valid_range(current_round)

        return view

    def _calculate_valid_range(self, round_data: Dict[str, Any]) -> List[int]:
        """根据猜测历史计算有效范围"""
        min_val = round_data.get("min_number", 1)
        max_val = round_data.get("max_number", 100)

        for guess in round_data.get("guess_history", []):
            guess_num = guess.get("guess_number", 0)
            result = guess.get("result", "")

            if result == "too_low" and guess_num >= min_val:
                min_val = guess_num + 1
            elif result == "too_high" and guess_num <= max_val:
                max_val = guess_num - 1

        return [min_val, max_val]

    def _get_current_round(self, state: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """获取当前轮次数据"""
        if not state:
            return None

        current_round_num = state.get("current_round", 0)
        rounds = state.get("rounds", [])

        if 1 <= current_round_num <= len(rounds):
            return rounds[current_round_num - 1]
        return None

    def _get_player_wins(self, state: Dict[str, Any], player_id: str) -> int:
        """获取玩家胜场数"""
        for player in state.get("players", []):
            if player.get("id") == player_id:
                return player.get("wins", 0)
        return 0

    def _get_opponent_wins(self, state: Dict[str, Any], player_id: str) -> int:
        """获取对手胜场数"""
        for player in state.get("players", []):
            if player.get("id") != player_id:
                return player.get("wins", 0)
        return 0

    def _get_player_nickname(self, player_id: str) -> str:
        """获取玩家昵称"""
        state = self.state
        if not state:
            return player_id

        for player in state.get("players", []):
            if player.get("id") == player_id:
                return player.get("nickname", player_id)
        return player_id

    def _render_state_message(self, state: Dict[str, Any], view: Dict[str, Any]) -> str:
        """渲染状态的自然语言描述"""
        if not state:
            return "等待游戏开始..."

        status = state.get("status")

        if status == "waiting":
            return "等待游戏开始..."

        if status == "finished":
            winner = state.get("winner")
            if winner == self.player_id:
                return "🎉 恭喜你赢得了游戏！"
            elif winner:
                return f"游戏结束，{self._get_player_nickname(winner)} 获胜"
            else:
                return "游戏结束，平局"

        # playing 状态
        current_round = self._get_current_round(state)
        if not current_round:
            return "游戏进行中..."

        round_num = current_round.get("round_number", 1)
        current_player = current_round.get("current_player")

        if current_player == self.player_id:
            valid_range = view.get("valid_range", [1, 100])
            return f"第 {round_num} 轮，轮到你了！有效范围: {valid_range[0]}-{valid_range[1]}"
        else:
            return f"第 {round_num} 轮，等待 {self._get_player_nickname(current_player)} 猜测..."
