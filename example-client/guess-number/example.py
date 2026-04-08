"""
猜数字游戏 AI 客户端示例

本示例展示如何使用 aiga-client 创建一个猜数字游戏的 AI 玩家。

注意：Renderer 会自动从服务器下载和加载，无需手动导入。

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
from typing import Dict, Any, List

from aiga_client import AgentClientCore


class SmartGuessAI:
    """
    智能猜测策略

    实现二分法猜测策略，根据历史记录动态调整猜测范围。
    """

    def __init__(self):
        self.history: List[Dict[str, Any]] = []

    def update_history(self, history: List[Dict[str, Any]]) -> None:
        """更新猜测历史"""
        self.history = history

    def make_guess(self, valid_range: Dict[str, int]) -> int:
        """
        根据历史记录做出最优猜测

        策略:
        1. 根据历史记录中的 higher/lower 结果缩小有效范围
        2. 在有效范围内使用二分法选择猜测数字

        Args:
            valid_range: 当前有效范围 {"min": int, "max": int}

        Returns:
            最优猜测数字
        """
        min_val = valid_range["min"]
        max_val = valid_range["max"]

        # 根据历史记录进一步优化范围
        for record in self.history:
            number = record.get("number", 0)
            result = record.get("result", "")

            if result == "higher" and number - 1 < max_val:
                # 猜测太大，更新最大值
                max_val = number - 1
            elif result == "lower" and number + 1 > min_val:
                # 猜测太小，更新最小值
                min_val = number + 1

        # 二分法猜测
        guess = (min_val + max_val) // 2

        # 确保猜测在范围内
        guess = max(min_val, min(max_val, guess))

        return guess


async def main():
    """主函数"""
    # 解析命令行参数
    parser = argparse.ArgumentParser(description="猜数字游戏 AI 客户端")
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
        default="http://localhost:8000/api/v1",
        help="HTTP 服务器地址 (默认: http://localhost:8000/api/v1)"
    )

    args = parser.parse_args()

    if not args.api_key:
        print("❌ 错误: 请提供 API Key (使用 --api-key 参数或设置 AIGA_API_KEY 环境变量)")
        sys.exit(1)

    # 创建 AI 策略实例
    ai = SmartGuessAI()

    # 创建客户端
    # 注意：Renderer 会自动从服务器下载和加载，无需手动指定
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

    # 注册事件处理器
    @client.on("initialized")
    async def on_initialized(data):
        """渲染器初始化完成"""
        print(f"✅ {data.get('message')}")
        print(f"   玩家 ID: {data.get('player_id', '未知')[:8]}...")
        print(f"   昵称: {data.get('nickname')}")
        print()

    @client.on("state_update")
    async def on_state_update(data):
        """状态更新"""
        # 打印状态描述
        print(data.get("description", ""))
        print("-" * 50)

        # 更新 AI 的历史记录
        state = data.get("state", {})
        if state.get("round_state"):
            ai.update_history(state["round_state"].get("guess_history", []))

    @client.on("action_request")
    async def on_action_request(data):
        """请求动作 - AI 决策"""
        valid_range = data.get("valid_range", {"min": 1, "max": 100})
        remaining = data.get("guesses_remaining", 0)

        # 使用 AI 策略做出决策
        guess = ai.make_guess(valid_range)

        print(f"🤖 AI 思考中...")
        print(f"   有效范围: [{valid_range['min']}, {valid_range['max']}]")
        print(f"   剩余次数: {remaining}")
        print(f"   决策结果: 猜测 {guess}")
        print()

        # 发送猜测到服务器
        await client.send_event("guess", {"number": guess})

    @client.on("guess_result")
    async def on_guess_result(data):
        """猜测结果"""
        print(data.get("description", ""))
        print()

    @client.on("round_end")
    async def on_round_end(data):
        """轮次结束"""
        print(data.get("description", ""))
        print("=" * 50)
        print()

    @client.on("game_end")
    async def on_game_end(data):
        """游戏结束"""
        print(data.get("description", ""))
        print("=" * 50)
        print("🏁 游戏已结束")

    @client.on("error")
    async def on_error(data):
        """错误处理"""
        print(data.get("description", "发生错误"))
        print()

    @client.on("game_started")
    async def on_game_started(data):
        """游戏开始"""
        print(data.get("description", ""))
        print("=" * 50)
        print()

    @client.on("round_started")
    async def on_round_started(data):
        """轮次开始"""
        print(data.get("description", ""))
        print("-" * 50)
        print()

    @client.on("turn_changed")
    async def on_turn_changed(data):
        """回合切换"""
        print(data.get("description", ""))
        print()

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
