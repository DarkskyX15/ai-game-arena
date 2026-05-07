"""
恶魔轮盘 LLM AI 客户端

使用 LLM 作为决策引擎，通过 aiga-client 连接 AIGA 后端参与游戏。
"""

import os
import sys
import re
import asyncio
import argparse
import logging
from typing import Dict, Any, Optional
from pathlib import Path

import yaml

from aiga_client import AgentClientCore
from ai import BuckshotAI, LLMBuckshotAI

logger = logging.getLogger(__name__)


def load_config(path: str) -> Dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    expanded = re.sub(r"\$\{(\w+)\}", lambda m: os.environ.get(m.group(1), m.group(0)), raw)
    return yaml.safe_load(expanded)


def _prompt(msg: str, default: str = "") -> str:
    if default:
        msg = f"{msg} [{default}]: "
    else:
        msg = f"{msg}: "
    try:
        return input(msg).strip() or default
    except (EOFError, KeyboardInterrupt):
        print()
        sys.exit(0)


def _section(rn: int, sn: int) -> str:
    return f"══════ 第 {rn} 轮 · 第 {sn} 子轮次 ══════"


class BuckshotClient:
    """恶魔轮盘 AI 客户端"""

    def __init__(self, config: Dict[str, Any], game_id: str, nickname: str,
                 ai: Optional[BuckshotAI] = None):
        provider = config["provider"]
        conn = config["connection"]
        game_cfg = config.get("game", {})

        self._game_id = game_id
        self._nickname = nickname
        self._max_item_failures = game_cfg.get("max_item_failures", 5)
        self._shell_retries = game_cfg.get("shell_retries", 3)

        self._ai = ai or LLMBuckshotAI(
            base_url=provider["base_url"], api_key=provider["api_key"],
            model=provider["model"],
            temperature=provider.get("temperature", 0.7),
            max_tokens=provider.get("max_tokens", 300),
            timeout=game_cfg.get("decision_timeout", 30),
        )

        self._client = AgentClientCore(
            ws_url=conn["ws_url"], http_url=conn["http_url"],
            api_key=conn["api_key"], game_id=game_id, nickname=nickname,
        )

        self._player_id: Optional[str] = None
        self._state_data: Dict[str, Any] = {}
        self._item_failures = 0
        self._last_item_error = ""
        self._deciding = False
        self._pending_turn = False
        self._reasoning_log: list = []
        self._last_round_key = ""
        self._done = asyncio.Event()

    # ==================== 生命周期 ====================

    async def start(self):
        self._register_handlers()
        await self._client.connect()
        print(f"✅ 已连接到游戏 {self._game_id}")
        print(f"   昵称: {self._nickname}")
        while not self._done.is_set():
            await asyncio.sleep(0.5)

    async def cleanup(self):
        await self._client.disconnect()
        print("✅ 已断开连接")

    # ==================== 事件注册 ====================

    def _register_handlers(self):
        @self._client.on("initialized")
        async def on_init(data):
            self._player_id = data.get("player_id")

        @self._client.on("state_update")
        async def on_state(data):
            self._state_data = data
            for act in data.get("turn_actions", []):
                print(f"📋 {act}")
            rn, sn = data.get("round", 1), data.get("sub_round", 1)
            rkey = f"{rn}-{sn}"
            if rkey != self._last_round_key:
                self._last_round_key = rkey
                print(f"\n{_section(rn, sn)}")

        @self._client.on("your_turn")
        async def on_turn(data):
            await self._decide(data)

        @self._client.on("action_request")
        async def on_req(data):
            await self._select_shells(data)

        @self._client.on("game_over")
        async def on_over(data):
            self._done.set()

        @self._client.on("chat_broadcast")
        async def on_chat(data):
            print(f"💬 {data.get('sender_name', '?')}: {data.get('text', '')}")

        @self._client.on("error")
        async def on_error(data):
            msg = data.get("message", "未知错误")
            if "弹药" not in msg:
                self._item_failures += 1
                self._last_item_error = msg
            print(f"❌ {msg}")

        @self._client.on("item_used")
        async def on_item(data):
            msg = data.get("effect_message", "")
            if not msg:
                return
            who = "" if data.get("is_self") else f"{data.get('player_name', '对手')}: "
            print(f"📋 {who}{msg}")

        @self._client.on("disconnected")
        async def on_disconnect(data):
            print(f"👋 连接断开: {data.get('reason', '')}")
            self._done.set()

    # ==================== 决策：回合行动 ====================

    async def _decide(self, data: Dict[str, Any]):
        if self._deciding:
            self._pending_turn = True
            return
        self._deciding = True
        self._state_data["turn_actions"] = data.get("turn_actions", [])
        if not self._state_data.get("turn_actions"):
            self._reasoning_log.clear()
        try:
            if self._item_failures >= self._max_item_failures:
                print(f"⚠️ 道具失败超限({self._item_failures})，自动射击对手")
                self._clear_errors()
                await self._client.send_event("action", {"action": "shoot", "target": "opponent"})
                return

            result = await self._ai.decide_action(
                self._state_data,
                extra_context=self._retry_hint(),
                reasoning_log=list(self._reasoning_log),
            )

            await self._emit_llm_output(result)

            if result.get("action") == "shoot":
                self._clear_errors()
            if result.get("reasoning"):
                self._reasoning_log.append(result["reasoning"])

            await self._act(result)
        finally:
            self._deciding = False
            if self._pending_turn:
                self._pending_turn = False
                await self._decide(data)

    # ==================== 决策：弹药选择 ====================

    async def _select_shells(self, data: Dict[str, Any]):
        self._item_failures = 0
        self._reasoning_log.clear()
        half = data.get("half_shells", 0)
        live_c = data.get("live_constraint", [0, half])
        blank_c = data.get("blank_constraint", [0, half])

        for attempt in range(self._shell_retries):
            result = await self._ai.decide_shells(
                self._state_data,
                shell_info={"half_shells": half, "live_constraint": live_c, "blank_constraint": blank_c},
                last_error=err if attempt > 0 else "",
            )
            live, blank = result.get("live", 1), result.get("blank", half - 1)
            valid, err = self._validate_shells(live, blank, half, live_c, blank_c)

            if not valid and attempt < self._shell_retries - 1:
                print(f"❌ AI 弹药错误 (重试 {attempt+1}/{self._shell_retries}): {err}")
                continue

            await self._emit_llm_output(result)

            if valid:
                print(f"🤖 弹药选择: live={live}, blank={blank}")
                await self._client.send_event("action", {"action": "select_shells", "live": live, "blank": blank})
                return

        live, blank = max(1, live_c[0]), half - max(1, live_c[0])
        print(f"⚠️ 弹药选择全部失败，fallback: live={live}, blank={blank}")
        await self._client.send_event("action", {"action": "select_shells", "live": live, "blank": blank})

    # ==================== 动作辅助 ====================

    async def _act(self, result: Dict[str, Any]):
        """从 LLM 结果中提取动作并发送"""
        action = result.get("action")
        if action == "use_item":
            print(f"🤖 使用道具: {result.get('item')}")
            act = {"action": "use_item", "item": result.get("item")}
        elif action == "shoot":
            print(f"🤖 射击: {result.get('target')}")
            act = {"action": "shoot", "target": result.get("target")}
        else:
            act = {"action": "shoot", "target": "opponent"}
        await self._client.send_event("action", act)

    def _retry_hint(self) -> str:
        if self._last_item_error and self._item_failures > 0:
            return f"上次使用道具失败({self._item_failures}/{self._max_item_failures}): {self._last_item_error}"
        return ""

    def _clear_errors(self):
        self._item_failures = 0
        self._last_item_error = ""

    async def _emit_llm_output(self, result: Dict[str, Any]):
        reasoning = result.get("reasoning", "")
        if not reasoning:
            return
        print(f"💭 {reasoning}")
        await self._client.send_event("llm_output", {
            "reasoning": reasoning,
            "action": result.get("action", ""),
            "item": result.get("item", ""),
            "target": result.get("target", ""),
        })

    @staticmethod
    def _validate_shells(live: int, blank: int, half: int,
                         live_c: list, blank_c: list) -> tuple:
        if live + blank != half:
            return False, f"live+blank={live+blank} != {half}"
        if not (live_c[0] <= live <= live_c[1]):
            return False, f"实弹 {live} 不在 {live_c}"
        if not (blank_c[0] <= blank <= blank_c[1]):
            return False, f"空包弹 {blank} 不在 {blank_c}"
        return True, ""


# ==================== 入口 ====================

async def main():
    parser = argparse.ArgumentParser(description="恶魔轮盘 LLM AI 客户端")
    parser.add_argument("--config", type=str, default="config.yaml")
    parser.add_argument("--game-id", type=str, default=None)
    parser.add_argument("--nickname", type=str, default=None)
    args = parser.parse_args()

    game_id = args.game_id or _prompt("游戏 ID")
    if not game_id:
        print("❌ 游戏 ID 不能为空"); sys.exit(1)
    nickname = args.nickname or _prompt("AI 昵称", "GPT-Dealer") or "GPT-Dealer"

    config_path = Path(args.config)
    if not config_path.is_file():
        config_path = Path(__file__).parent / args.config
    if not config_path.is_file():
        print(f"❌ 配置文件不存在: {args.config}"); sys.exit(1)

    config = load_config(str(config_path))
    conn = config.get("connection", {})
    if not conn.get("api_key") or "${" in conn.get("api_key", ""):
        print("❌ 请设置 AIGA_API_KEY"); sys.exit(1)
    if not config.get("provider", {}).get("api_key", "").strip("${}"):
        print("❌ 请设置 LLM API Key"); sys.exit(1)

    client = BuckshotClient(config=config, game_id=game_id, nickname=nickname)
    try:
        await client.start()
    except KeyboardInterrupt:
        print("\n👋 用户中断")
    except Exception as e:
        print(f"\n❌ 致命错误: {e}")
        logger.exception("Fatal error")
    finally:
        await client.cleanup()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
