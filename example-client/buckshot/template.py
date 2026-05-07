"""
自定义 AI 模板 — DummyAI

这是一个最小可运行的 AI 实现，始终输出固定动作。
开发者可基于此模板实现自己的策略。

使用方法:
    1. 复制本文件，实现你的 BuckshotAI 子类
    2. 在 client.py 的 BuckshotClient 构造时传入 ai=YourAI()
"""

import asyncio
from typing import Dict, Any

from ai import BuckshotAI


class DummyAI(BuckshotAI):
    """DummyAI — 始终执行固定策略"""

    async def decide_shells(self, state_data: Dict[str, Any],
                            shell_info: Dict[str, Any],
                            last_error: str = "") -> Dict[str, Any]:
        return {
            "reasoning": f"固定策略：平衡攻防，1实弹{shell_info['half_shells']-1}空包弹",
            "action": "select_shells",
            "live": 1,
            "blank": shell_info["half_shells"] - 1,
        }

    async def decide_action(self, state_data: Dict[str, Any],
                            extra_context: str = "",
                            reasoning_log: list = []) -> Dict[str, Any]:
        return {
            "reasoning": "固定策略：直接射击对手",
            "action": "shoot",
            "target": "opponent",
        }


# ==================== 主入口（独立运行测试） ====================

async def main():
    ai = DummyAI()
    print("=== DummyAI 接口测试 ===\n")

    result = await ai.decide_shells({})
    print(f"decide_shells: {result}")
    assert result["action"] == "select_shells"

    result = await ai.decide_action({})
    print(f"decide_action: {result}")
    assert result["action"] == "shoot"

    print("\n✅ 所有测试通过")


if __name__ == "__main__":
    asyncio.run(main())
