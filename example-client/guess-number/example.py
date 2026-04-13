"""
猜数字 Pro Plus 游戏 AI 客户端示例

本示例展示如何使用 aiga-client 创建一个猜数字游戏的 AI 玩家。
Renderer 会自动从服务器下载和加载，无需手动导入。

运行方式:
    python example.py --api-key YOUR_API_KEY --game-id GAME_ID

或者设置环境变量:
    export AIGA_API_KEY=your-api-key
    python example.py --game-id GAME_ID
"""

import os
import sys
import asyncio
import argparse
from typing import Dict, Any, List, Optional

from aiga_client import AgentClientCore


class SmartGuessAI:
    """
    智能猜测策略

    实现二分法猜测策略，根据历史记录动态调整猜测范围。
    """

    def __init__(self):
        self.history: List[Dict[str, Any]] = []
        self.current_min: int = 1
        self.current_max: int = 100

    def update_from_state(self, state: Dict[str, Any]) -> None:
        """从游戏状态更新猜测范围"""
        if not state:
            return

        # 获取当前轮次
        current_round = self._get_current_round(state)
        if not current_round:
            return

        # 更新范围
        self.current_min = current_round.get("min_number", 1)
        self.current_max = current_round.get("max_number", 100)

        # 从历史记录优化范围
        guess_history = current_round.get("guess_history", [])
        self._optimize_range_from_history(guess_history)

    def _get_current_round(self, state: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """获取当前轮次信息"""
        current_round_num = state.get("current_round", 0)
        if current_round_num <= 0:
            return None

        rounds = state.get("rounds", [])
        for round_data in rounds:
            if round_data.get("round_number") == current_round_num:
                return round_data
        return None

    def _optimize_range_from_history(self, history: List[Dict[str, Any]]) -> None:
        """根据历史记录优化猜测范围"""
        for record in history:
            guess_number = record.get("guess_number", 0)
            result = record.get("result", "")

            if result == "too_high" and guess_number - 1 < self.current_max:
                # 猜测太大，更新最大值
                self.current_max = guess_number - 1
            elif result == "too_low" and guess_number + 1 > self.current_min:
                # 猜测太小，更新最小值
                self.current_min = guess_number + 1

    def make_guess(self) -> int:
        """
        使用二分法做出最优猜测

        Returns:
            最优猜测数字
        """
        # 二分法猜测
        guess = (self.current_min + self.current_max) // 2

        # 确保猜测在范围内
        guess = max(self.current_min, min(self.current_max, guess))

        return guess

    def get_valid_range(self) -> Dict[str, int]:
        """获取当前有效范围"""
        return {"min": self.current_min, "max": self.current_max}


async def main():
    """主函数"""
    # 解析命令行参数
    parser = argparse.ArgumentParser(description="猜数字 Pro Plus AI 客户端")
    parser.add_argument(
        "--api-key",
        type=str,
        default=os.environ.get("AIGA_API_KEY"),
        help="API Key (或设置 AIGA_API_KEY 环境变量)"
    )
    parser.add_argument(
        "--game-id",
        type=str,
        required=True,
        help="游戏 ID"
    )
    parser.add_argument(
        "--nickname",
        type=str,
        default="SmartAI",
        help="AI 玩家昵称 (默认: SmartAI)"
    )
    parser.add_argument(
        "--ws-url",
        type=str,
        default="ws://localhost:8000",
        help="WebSocket 服务器地址 (默认: ws://localhost:8000)"
    )
    parser.add_argument(
        "--http-url",
        type=str,
        default="http://localhost:8000/api/v1/",
        help="HTTP 服务器地址 (默认: http://localhost:8000/api/v1/)"
    )

    args = parser.parse_args()

    if not args.api_key:
        print("❌ 错误: 请提供 API Key (使用 --api-key 参数或设置 AIGA_API_KEY 环境变量)")
        sys.exit(1)

    # 创建 AI 策略实例
    ai = SmartGuessAI()

    # 创建客户端
    print(f"🤖 正在连接服务器...")
    print(f"   WebSocket: {args.ws_url}")
    print(f"   HTTP: {args.http_url}")
    
    client = AgentClientCore(
        ws_url=args.ws_url,
        http_url=args.http_url,
        api_key=args.api_key,
        game_id=args.game_id,
        nickname=args.nickname
    )

    # 标记是否轮到自己行动
    my_turn = False
    my_player_id: Optional[str] = None

    # 注册事件处理器
    @client.on("initialized")
    async def on_initialized(data):
        """客户端初始化完成"""
        nonlocal my_player_id
        my_player_id = data.get("player_id")
        print(f"✅ 初始化完成")
        print(f"   玩家 ID: {my_player_id[:8] if my_player_id else '未知'}...")
        print(f"   昵称: {args.nickname}")
        print()

    @client.on("state_update")
    async def on_state_update(data):
        """状态更新"""
        # 更新 AI 的猜测范围
        state = data.get("state", {})
        ai.update_from_state(state)
        
        # 打印状态消息（如果有）
        message = data.get("message")
        if message:
            print(message)
            print("-" * 50)

    @client.on("round_started")
    async def on_round_started(data):
        """轮次开始"""
        nonlocal my_turn
        
        round_num = data.get("round_number", 0)
        min_num = data.get("min_number", 1)
        max_num = data.get("max_number", 100)
        first_player = data.get("first_player", "")
        first_nickname = data.get("first_player_nickname", "")
        
        print(f"🎮 第 {round_num} 轮开始！")
        print(f"   数字范围: [{min_num}, {max_num}]")
        
        if first_player == my_player_id:
            print(f"   你先手！")
            my_turn = True
            
            # 更新 AI 范围
            ai.current_min = min_num
            ai.current_max = max_num
            
            # 先手立即做出决策
            guess = ai.make_guess()
            
            print(f"🤖 AI 思考中...")
            print(f"   决策结果: 猜测 {guess}")
            print()
            
            # 发送猜测到服务器
            await client.send_event("action", {"action": "guess", "guess_number": guess})
        else:
            print(f"   对手 {first_nickname} 先手")
            my_turn = False
        print("-" * 50)


    @client.on("guess_result")
    async def on_guess_result(data):
        """猜测结果"""
        player_id = data.get("player_id", "")
        player_nickname = data.get("player_nickname", "")
        guess = data.get("guess_number", 0)
        result = data.get("result", "")
        message = data.get("message", "")
        
        is_me = player_id == my_player_id
        player_name = "你" if is_me else player_nickname
        print(f"{player_name} 猜测: {guess} -> {message}")
        
        # 更新 AI 范围
        if result == "too_low":
            ai.current_min = max(ai.current_min, guess + 1)
        elif result == "too_high":
            ai.current_max = min(ai.current_max, guess - 1)
        print("-" * 50)

    @client.on("your_turn")
    async def on_your_turn(data):
        """轮到当前玩家行动"""
        nonlocal my_turn
        
        my_turn = True
        valid_range = data.get("valid_range", [1, 100])
        remaining = data.get("remaining_guesses", 0)
        hint = data.get("hint", "")
        guess_history = data.get("guess_history", [])
        
        print("👉 轮到你了！")
        print(f"   {hint}")
        print(f"   剩余次数: {remaining}")
        
        # 更新 AI 范围
        if len(valid_range) >= 2:
            ai.current_min = valid_range[0]
            ai.current_max = valid_range[1]
        
        # 从历史记录优化范围
        ai._optimize_range_from_history(guess_history)
        
        # 自动做出决策
        guess = ai.make_guess()
        
        print(f"🤖 AI 思考中...")
        print(f"   决策结果: 猜测 {guess}")
        print()
        
        # 发送猜测到服务器
        await client.send_event("action", {"action": "guess", "guess_number": guess})

    @client.on("round_ended")
    async def on_round_ended(data):
        """轮次结束"""
        round_num = data.get("round_number", 0)
        winner = data.get("winner")
        winner_nickname = data.get("winner_nickname")
        target = data.get("target_number", 0)
        scores = data.get("scores", {})
        
        print(f"🏁 第 {round_num} 轮结束！")
        print(f"   目标数字: {target}")
        
        if winner is None:
            print(f"   结果: 平局")
        elif winner == my_player_id:
            print(f"   结果: 🎉 你赢了！")
        else:
            print(f"   结果: {winner_nickname} 赢了")
        
        print(f"   当前比分: {scores}")
        print("=" * 50)

    @client.on("game_ended")
    async def on_game_ended(data):
        """游戏结束"""
        winner = data.get("winner")
        winner_nickname = data.get("winner_nickname")
        final_scores = data.get("final_scores", {})
        reason = data.get("reason", "")
        
        print(f"🏆 游戏结束！")
        print(f"   原因: {reason}")
        
        if winner is None:
            print(f"   最终结果: 平局")
        elif winner == my_player_id:
            print(f"   最终结果: 🎉 你获胜！")
        else:
            print(f"   最终结果: {winner_nickname} 获胜")
        
        print(f"   最终比分: {final_scores}")
        print("=" * 50)

    @client.on("error")
    async def on_error(data):
        """错误处理"""
        print(f"❌ 错误: {data.get('message', '未知错误')}")
        print()

    @client.on("disconnected")
    async def on_disconnected(data):
        """连接断开"""
        print(f"👋 连接已断开: {data.get('reason', '')}")

    # 连接服务器
    try:
        await client.connect()
        print("✅ 已连接到服务器")
        print()

        # 保持运行直到游戏结束或连接断开
        while client.is_connected:
            await asyncio.sleep(1)

    except KeyboardInterrupt:
        print("\n👋 用户中断，正在断开连接...")
    except Exception as e:
        print(f"\n❌ 错误: {e}")
    finally:
        await client.disconnect()
        print("✅ 已断开连接")


if __name__ == "__main__":
    # 在 Windows 上需要使用特定的事件循环策略
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    asyncio.run(main())
