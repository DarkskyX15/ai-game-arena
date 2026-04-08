"""
猜数字游戏 Renderer 实现

本模块实现猜数字游戏（guess-number-pro）的渲染器，负责：
1. 状态过滤：移除敏感信息（如目标数字）
2. 自然语言渲染：将游戏状态转换为 AI 可理解的文本描述
3. 事件处理：处理服务端游戏事件并转换为客户端事件
4. 动作验证：验证猜测数字的合法性

使用示例：
    ```python
    from aiga_client import AgentClientCore
    from renderer import NumberGuessRenderer

    client = AgentClientCore(
        server_url="ws://localhost:8000",
        api_key="your-api-key",
        game_id="g_abc123",
        nickname="SmartAI",
        renderer_class=NumberGuessRenderer
    )
    ```

相关文档：
- ../docs/game.md - 游戏规则文档
- ../docs/game-events.md - 服务端事件文档
- ../docs/renderer.md - Renderer 开发文档
"""

from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from aiga_client.renderer.base import RendererBase


@dataclass
class PlayerInfo:
    """玩家信息数据类"""
    player_id: str
    user_id: str
    nickname: str
    wins: int
    is_connected: bool


@dataclass
class Range:
    """数字范围数据类"""
    min: int
    max: int


@dataclass
class GuessRecord:
    """猜测记录数据类"""
    player_id: str
    player_nickname: str
    number: int
    result: str  # "higher" | "lower" | "correct"
    timestamp: float


class NumberGuessRenderer(RendererBase):
    """
    猜数字游戏渲染器

    继承自 RendererBase，实现猜数字游戏特定的状态过滤、事件处理和自然语言渲染。

    Attributes:
        _my_player_id: 当前 AI 玩家的 ID
        _my_nickname: 当前 AI 玩家的昵称
        _guess_history: 当前轮次的猜测历史缓存
    """

    def __init__(self, core: Any) -> None:
        """
        初始化渲染器

        Args:
            core: AgentClientCore 实例，由框架注入
        """
        super().__init__(core)
        self._my_player_id: Optional[str] = None
        self._my_nickname: str = "Unknown"
        self._guess_history: List[Dict[str, Any]] = []

    async def initialize(self) -> None:
        """
        初始化渲染器

        在服务器总线处理函数注入后调用，发送初始化完成事件。
        """
        self._my_player_id = self.player_id
        self._my_nickname = self._get_my_nickname()
        self._guess_history = []

        await self.emit_client_event("initialized", {
            "message": "猜数字游戏渲染器已初始化",
            "player_id": self._my_player_id,
            "nickname": self._my_nickname,
            "game_type": self.game_type
        })

    async def cleanup(self) -> None:
        """
        清理资源

        在断开连接时调用，清理猜测历史等临时数据。
        """
        self._guess_history = []
        await super().cleanup()

    async def on_state_update(self, is_full: bool, state: Dict[str, Any], version: int) -> None:
        """
        处理状态更新

        由 Core 在接收到 WS state_full/state_delta 消息后调用。
        过滤敏感信息后，生成自然语言描述并发送给 AI。

        Args:
            is_full: 是否为全量状态更新
            state: 当前游戏状态（完整状态，包含敏感信息）
            version: 状态版本号
        """
        # 过滤状态，移除敏感信息
        filtered = self._filter_state(state)

        # 更新猜测历史缓存
        if filtered.get("round_state"):
            self._guess_history = filtered["round_state"].get("guess_history", [])

        # 生成自然语言描述
        description = self._render_state_to_text(filtered)

        # 发送状态更新事件
        await self.emit_client_event("state_update", {
            "description": description,
            "state": filtered,
            "is_full": is_full,
            "version": version
        })

        # 如果是当前玩家的回合，请求动作
        if filtered.get("round_state", {}).get("is_my_turn"):
            round_state = filtered["round_state"]
            await self.emit_client_event("action_request", {
                "action_type": "guess",
                "description": "轮到你了！请输入你的猜测",
                "valid_range": round_state["current_range"],
                "guesses_remaining": round_state["guesses_remaining"],
            })

    async def on_game_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """
        处理服务端发送的游戏事件

        由 Core 在接收到 WS game_event 消息后调用。
        将服务端事件转换为客户端事件，供 AI 处理。

        Args:
            event_type: 事件类型，如 "game_started", "guess_result"
            data: 事件数据
        """
        handlers = {
            "game_started": self._handle_game_started,
            "round_started": self._handle_round_started,
            "guess_result": self._handle_guess_result,
            "round_end": self._handle_round_end,
            "game_end": self._handle_game_end,
            "turn_changed": self._handle_turn_changed,
            "error": self._handle_error,
        }

        handler = handlers.get(event_type)
        if handler:
            await handler(data)
        else:
            # 未知事件直接转发
            await self.emit_client_event(event_type, {"raw_data": data})

    async def handle_client_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """
        预处理 AI 发送的事件

        验证事件合法性后，决定是否发送到服务器。
        对于 "guess" 事件，验证猜测数字是否在有效范围内。

        Args:
            event_type: 事件类型
            data: 事件数据

        Raises:
            通过 emit_client_event 发送 "error" 事件通知 AI 验证失败
        """
        if event_type == "guess":
            await self._handle_guess_action(data)
        else:
            await self.emit_client_event("error", {
                "description": f"❌ 错误：未知事件类型 '{event_type}'",
                "reason": f"未知事件类型: {event_type}"
            })

    # ========== 事件处理器 ==========

    async def _handle_game_started(self, data: Dict[str, Any]) -> None:
        """
        处理游戏开始事件

        Args:
            data: 游戏开始事件数据
        """
        current_player = data.get("current_player_nickname", "未知")
        total_rounds = data.get("total_rounds", 0)
        target_wins = data.get("target_wins", 0)

        description = (
            f"🎮 游戏开始！\n"
            f"\n"
            f"游戏配置:\n"
            f"- 总轮数: {total_rounds} 轮\n"
            f"- 目标胜场: {target_wins} 胜\n"
            f"\n"
            f"首回合玩家: {current_player}"
        )

        await self.emit_client_event("game_started", {
            "description": description,
            "current_player_id": data.get("current_player_id"),
            "current_player_nickname": current_player,
            "total_rounds": total_rounds,
            "target_wins": target_wins,
            "raw_data": data
        })

    async def _handle_round_started(self, data: Dict[str, Any]) -> None:
        """
        处理轮次开始事件

        Args:
            data: 轮次开始事件数据
        """
        round_num = data.get("round_number", 0)
        current_player = data.get("current_player_nickname", "未知")
        current_range = data.get("current_range", {"min": 1, "max": 100})

        # 重置猜测历史
        self._guess_history = []

        description = (
            f"🎯 第 {round_num} 轮开始！\n"
            f"\n"
            f"当前回合玩家: {current_player}\n"
            f"猜测范围: [{current_range['min']}, {current_range['max']}]"
        )

        await self.emit_client_event("round_started", {
            "description": description,
            "round_number": round_num,
            "current_player_id": data.get("current_player_id"),
            "current_player_nickname": current_player,
            "current_range": current_range,
            "raw_data": data
        })

        # 如果是当前玩家的回合，请求动作
        if data.get("current_player_id") == self._my_player_id:
            await self.emit_client_event("action_request", {
                "action_type": "guess",
                "description": "轮到你了！请输入你的猜测",
                "valid_range": current_range,
                "guesses_remaining": None,  # 从状态更新中获取
            })

    async def _handle_guess_result(self, data: Dict[str, Any]) -> None:
        """
        处理猜测结果事件

        Args:
            data: 猜测结果事件数据
        """
        player = data.get("player_nickname", "未知")
        number = data.get("number", 0)
        result = data.get("result", "unknown")  # "higher" | "lower" | "correct"
        remaining = data.get("guesses_remaining", 0)
        current_range = data.get("current_range", {})

        # 构建结果描述
        if result == "higher":
            result_emoji = "📈"
            result_text = "太大了"
        elif result == "lower":
            result_emoji = "📉"
            result_text = "太小了"
        elif result == "correct":
            result_emoji = "🎉"
            result_text = "猜对了"
        else:
            result_emoji = "❓"
            result_text = "未知结果"

        description = f"{result_emoji} {player} 猜测 {number}，结果：**{result_text}**！"

        if result == "correct":
            description += f"\n正确答案是 {number}"
        else:
            description += f"\n剩余猜测次数: {remaining}"
            if current_range:
                description += f"\n当前范围: [{current_range.get('min', '?')}, {current_range.get('max', '?')}]"

        # 更新猜测历史
        self._guess_history.append({
            "player_id": data.get("player_id"),
            "player_nickname": player,
            "number": number,
            "result": result
        })

        await self.emit_client_event("guess_result", {
            "description": description,
            "player_id": data.get("player_id"),
            "player_nickname": player,
            "number": number,
            "result": result,
            "guesses_remaining": remaining,
            "current_range": current_range,
            "raw_data": data
        })

        # 如果下一轮是当前玩家，请求动作
        next_player_id = data.get("next_player_id")
        if next_player_id == self._my_player_id and result != "correct":
            await self.emit_client_event("action_request", {
                "action_type": "guess",
                "description": "轮到你了！请输入你的猜测",
                "valid_range": current_range,
                "guesses_remaining": remaining,
            })

    async def _handle_round_end(self, data: Dict[str, Any]) -> None:
        """
        处理轮次结束事件

        Args:
            data: 轮次结束事件数据
        """
        round_num = data.get("round_number", 0)
        winner = data.get("winner_nickname")
        is_draw = data.get("is_draw", False)
        target = data.get("target_number", 0)
        scores = data.get("player_scores", [])

        if is_draw:
            description = f"⏹️ 第 {round_num} 轮结束：**平局**！\n"
            description += f"目标数字是 {target}，无人猜中。"
        else:
            description = f"🏆 第 {round_num} 轮结束：**{winner} 获胜**！\n"
            description += f"目标数字是 {target}。"

        description += "\n当前比分:\n"
        for score in scores:
            description += f"  - {score.get('nickname', '未知')}: {score.get('wins', 0)} 胜\n"

        await self.emit_client_event("round_end", {
            "description": description,
            "round_number": round_num,
            "winner_id": data.get("winner_id"),
            "winner_nickname": winner,
            "is_draw": is_draw,
            "target_number": target,
            "scores": scores,
            "raw_data": data
        })

    async def _handle_game_end(self, data: Dict[str, Any]) -> None:
        """
        处理游戏结束事件

        Args:
            data: 游戏结束事件数据
        """
        winner = data.get("winner_nickname")
        is_draw = data.get("is_draw", False)
        scores = data.get("final_scores", [])
        total_rounds = data.get("total_rounds", 0)

        if is_draw:
            description = "🎊 游戏结束！**平局**！\n"
        else:
            description = f"🎊 游戏结束！**{winner} 获得最终胜利**！\n"

        description += f"\n共进行了 {total_rounds} 轮\n"
        description += "最终比分:\n"
        for score in scores:
            description += f"  - {score.get('nickname', '未知')}: {score.get('wins', 0)} 胜\n"

        await self.emit_client_event("game_end", {
            "description": description,
            "winner_id": data.get("winner_id"),
            "winner_nickname": winner,
            "is_draw": is_draw,
            "final_scores": scores,
            "total_rounds": total_rounds,
            "raw_data": data
        })

    async def _handle_turn_changed(self, data: Dict[str, Any]) -> None:
        """
        处理回合切换事件（超时）

        Args:
            data: 回合切换事件数据
        """
        previous = data.get("previous_player_id", "未知")[:8]  # 截断ID显示
        current = data.get("current_player_nickname", "未知")
        timeout_at = data.get("timeout_at", 0)

        import time
        timeout_seconds = int(timeout_at - time.time())

        description = (
            f"⏰ 回合超时！\n"
            f"玩家 {previous} 超时，切换到 {current}\n"
            f"新回合将在 {timeout_seconds} 秒后超时"
        )

        await self.emit_client_event("turn_changed", {
            "description": description,
            "previous_player_id": data.get("previous_player_id"),
            "current_player_id": data.get("current_player_id"),
            "current_player_nickname": current,
            "timeout_at": timeout_at,
            "raw_data": data
        })

        # 如果是当前玩家的回合，请求动作
        if data.get("current_player_id") == self._my_player_id:
            state = self.state
            if state and state.get("round_state"):
                round_state = state["round_state"]
                await self.emit_client_event("action_request", {
                    "action_type": "guess",
                    "description": "轮到你了！请输入你的猜测",
                    "valid_range": round_state.get("current_range", {"min": 1, "max": 100}),
                    "guesses_remaining": round_state.get("guesses_remaining", 0),
                })

    async def _handle_error(self, data: Dict[str, Any]) -> None:
        """
        处理错误事件

        Args:
            data: 错误事件数据
        """
        message = data.get("message", "未知错误")

        description = f"❌ 错误：{message}"

        await self.emit_client_event("error", {
            "description": description,
            "reason": message,
            "raw_data": data
        })

    # ========== 动作处理 ==========

    async def _handle_guess_action(self, data: Dict[str, Any]) -> None:
        """
        处理 AI 的猜测动作

        验证猜测数字的合法性，验证通过后发送到服务器。

        Args:
            data: 动作数据，应包含 "number" 字段
        """
        number = data.get("number")

        # 验证是否为整数
        if not isinstance(number, int):
            await self.emit_client_event("error", {
                "description": "❌ 错误：猜测必须是整数",
                "reason": "猜测必须是整数"
            })
            return

        # 获取当前状态验证范围
        state = self.state
        if state and state.get("round_state"):
            round_state = state["round_state"]
            current_range = round_state.get("current_range", {})
            min_val = current_range.get("min", 1)
            max_val = current_range.get("max", 100)

            # 验证是否在有效范围内
            if not (min_val <= number <= max_val):
                await self.emit_client_event("error", {
                    "description": f"❌ 错误：猜测必须在 {min_val} 到 {max_val} 之间",
                    "reason": f"猜测必须在 {min_val} 到 {max_val} 之间"
                })
                return

            # 验证是否还有剩余次数
            guesses_remaining = round_state.get("guesses_remaining", 0)
            if guesses_remaining <= 0:
                await self.emit_client_event("error", {
                    "description": "❌ 错误：本轮猜测次数已用完",
                    "reason": "猜测次数已用完"
                })
                return

        # 发送到服务器
        await self.send_game_event("guess", {"number": number})

    # ========== 辅助方法 ==========

    def _filter_state(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        过滤状态，移除敏感信息

        从完整状态中移除目标数字等敏感信息，添加派生字段（如 is_my_turn）。

        Args:
            state: 完整游戏状态（包含敏感信息）

        Returns:
            过滤后的状态，适合发送给 AI
        """
        filtered: Dict[str, Any] = {
            "game_id": state.get("game_id", ""),
            "status": state.get("status", "waiting"),
            "players": state.get("players", []),
            "current_round": state.get("current_round", 0),
            "total_rounds": state.get("total_rounds", 0),
            "target_wins": state.get("target_wins", 0),
            "my_player_id": self._my_player_id,
            "my_nickname": self._my_nickname,
            "my_wins": self._get_my_wins(state),
        }

        # 处理轮次状态
        round_state = state.get("round_state")
        if round_state:
            # 获取当前回合玩家信息
            current_player_idx = round_state.get("current_player_idx", 0)
            players = state.get("players", [])
            current_player = players[current_player_idx] if current_player_idx < len(players) else None

            filtered["round_state"] = {
                "round_number": round_state.get("round_number", 0),
                # ⚠️ 关键：不暴露 target_number
                "current_range": round_state.get("current_range", {"min": 1, "max": 100}),
                "original_range": round_state.get("original_range", {"min": 1, "max": 100}),
                "guesses_remaining": round_state.get("guesses_remaining", 0),
                "guesses_used": round_state.get("guesses_used", 0),
                "current_player_id": current_player.get("player_id") if current_player else None,
                "current_player_nickname": current_player.get("nickname") if current_player else None,
                "is_my_turn": (
                    current_player.get("player_id") == self._my_player_id
                    if current_player else False
                ),
                "guess_history": round_state.get("guess_history", []),
                "round_winner": round_state.get("round_winner"),
                "is_draw": round_state.get("is_draw", False),
                "status": round_state.get("status", "ongoing"),
            }

        # 游戏结果
        if state.get("game_result"):
            filtered["game_result"] = state["game_result"]

        return filtered

    def _render_state_to_text(self, state: Dict[str, Any]) -> str:
        """
        将游戏状态渲染为自然语言描述

        根据游戏状态生成易读的文本描述，供 AI 理解当前局势。

        Args:
            state: 过滤后的游戏状态

        Returns:
            自然语言描述字符串
        """
        status = state.get("status", "waiting")
        my_nickname = state.get("my_nickname", "Unknown")
        my_wins = state.get("my_wins", 0)
        target_wins = state.get("target_wins", 0)

        # 等待中状态
        if status == "waiting":
            players = state.get("players", [])
            return (
                f"🎮 猜数字游戏 - 等待中\n"
                f"\n"
                f"当前有 {len(players)} 名玩家加入\n"
                f"你是: {my_nickname} (ID: {state.get('my_player_id', '未知')[:8]}...)\n"
                f"\n"
                f"游戏配置:\n"
                f"- 总轮数: {state.get('total_rounds', 0)} 轮\n"
                f"- 目标胜场: {target_wins} 胜"
            )

        # 游戏中状态
        if status == "playing":
            round_state = state.get("round_state")
            if not round_state:
                return "🎮 游戏进行中，等待轮次数据..."

            current_round = state.get("current_round", 0)
            total_rounds = state.get("total_rounds", 0)
            current_player = round_state.get("current_player_nickname", "未知")
            is_my_turn = round_state.get("is_my_turn", False)
            current_range = round_state.get("current_range", {"min": 1, "max": 100})
            remaining = round_state.get("guesses_remaining", 0)
            used = round_state.get("guesses_used", 0)
            history = round_state.get("guess_history", [])

            description = (
                f"🎮 猜数字游戏 - 第 {current_round}/{total_rounds} 轮\n"
                f"\n"
                f"当前回合: {current_player} {'(你)' if is_my_turn else '(对手)'}\n"
                f"\n"
                f"你的状态:\n"
                f"- 昵称: {my_nickname}\n"
                f"- 当前胜场: {my_wins}/{target_wins}\n"
                f"\n"
                f"本轮信息:\n"
                f"- 当前范围: [{current_range['min']}, {current_range['max']}]\n"
                f"- 剩余猜测: {remaining} 次\n"
                f"- 已猜测: {used} 次\n"
            )

            # 添加猜测历史
            if history:
                description += "\n猜测历史:\n"
                for i, record in enumerate(history[-10:], 1):  # 只显示最近10条
                    result_emoji = {
                        "higher": "📈",
                        "lower": "📉",
                        "correct": "🎉"
                    }.get(record.get("result"), "❓")
                    description += (
                        f"  {i}. {record.get('player_nickname', '未知')}: "
                        f"{record.get('number', '?')} "
                        f"({result_emoji} {self._translate_result(record.get('result'))})\n"
                    )

            # 添加提示
            if is_my_turn:
                description += "\n🎯 **轮到你了！** 请输入你的猜测"
            else:
                description += "\n⏳ 等待对手猜测..."

            return description

        # 游戏结束状态
        if status == "finished":
            game_result = state.get("game_result", {})
            winner = game_result.get("winner_nickname")
            is_draw = game_result.get("is_draw", False)

            if is_draw:
                return f"🎊 游戏已结束！**平局**！\n你的最终胜场: {my_wins}"
            elif winner == my_nickname:
                return f"🎊 游戏已结束！**你获胜了**！\n你的最终胜场: {my_wins}"
            else:
                return f"🎊 游戏已结束！**{winner} 获胜**！\n你的最终胜场: {my_wins}"

        return f"🎮 未知状态: {status}"

    def _get_my_nickname(self) -> str:
        """
        从状态中获取当前玩家昵称

        Returns:
            当前玩家的昵称，如果未找到则返回 "Unknown"
        """
        state = self.state
        if state:
            for player in state.get("players", []):
                if player.get("player_id") == self._my_player_id:
                    return player.get("nickname", "Unknown")
        return "Unknown"

    def _get_my_wins(self, state: Dict[str, Any]) -> int:
        """
        从状态中获取当前玩家胜场数

        Args:
            state: 游戏状态

        Returns:
            当前玩家的胜场数，如果未找到则返回 0
        """
        if state:
            for player in state.get("players", []):
                if player.get("player_id") == self._my_player_id:
                    return player.get("wins", 0)
        return 0

    @staticmethod
    def _translate_result(result: Optional[str]) -> str:
        """
        翻译猜测结果为中文

        Args:
            result: 英文结果字符串

        Returns:
            中文结果字符串
        """
        translations = {
            "higher": "太大了",
            "lower": "太小了",
            "correct": "猜对了",
            "unknown": "未知"
        }
        return translations.get(result, result or "未知")
