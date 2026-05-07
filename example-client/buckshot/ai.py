"""
恶魔轮盘 AI 决策接口

提供 BuckshotAI 抽象基类和基于 LLM 的参考实现。
开发者可继承 BuckshotAI 实现自定义决策逻辑。
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Tuple, Optional
import json
import re
import logging

logger = logging.getLogger(__name__)


# ==================== ABC ====================


class BuckshotAI(ABC):
    """恶魔轮盘 AI 决策抽象基类

    所有决策方法返回:
      {"reasoning": str, "action": str, ...}
    reasoning 用于控制台显示和 llm_output 广播到 Viewer。
    """

    @abstractmethod
    async def decide_shells(self, state_data: Dict[str, Any],
                            shell_info: Dict[str, Any],
                            last_error: str = "") -> Dict[str, Any]:
        """
        弹药选择阶段决策

        shell_info: {"half_shells": int, "live_constraint": [min, max], "blank_constraint": [min, max]}
        last_error: 上次校验失败原因（重试时非空）
        返回格式: {"reasoning": "...", "action": "select_shells", "live": int, "blank": int}
        """
        ...

    @abstractmethod
    async def decide_action(self, state_data: Dict[str, Any],
                            extra_context: str = "",
                            reasoning_log: list = []) -> Dict[str, Any]:
        """
        回合行动决策

        extra_context: 上次失败原因等额外上下文（重试时非空）
        reasoning_log: 本回合之前的分析记录列表
        返回格式:
          {"reasoning": "...", "action": "use_item", "item": "magnifier"}
          {"reasoning": "...", "action": "shoot", "target": "self"}
          {"reasoning": "...", "action": "shoot", "target": "opponent"}
        """
        ...

    def reset(self) -> None:
        """重置内部状态（新游戏开始时调用）"""
        pass


# ==================== LLM 实现 ====================


class LLMBuckshotAI(BuckshotAI):
    """基于 OpenAI 兼容 API 的 LLM 决策实现"""

    SYSTEM_PROMPT = """你是恶魔轮盘(Buckshot Roulette)游戏的AI玩家。根据当前游戏状态做出最优策略决策。

## 游戏规则
- 2人对战，回合制。每轮双方生命值(HP)随机4-6，每轮独立。
- 弹膛内含实弹(🔴)和空包弹(⚪️)，顺序随机打乱。
- 你的回合：道具阶段(可选,0-N次) → 射击阶段(必选,打自己或对手)
- 实弹: 对目标造成1点伤害（手锯效果下2点）
- 空包弹: 不造成伤害。空包弹打自己 → 获得额外一回合
- 一方HP归零则本轮失败，扣除1点机会。机会归零则输掉游戏。

## 弹膛显示格式
弹膛如 `[⚪️] [🔴] [❓]▼ [❓] [❓] [❓]`：
- 🔴=已发射实弹  ⚪️=已发射空包弹  ❓=未发射(未知类型)
- ▼=膛口(下一发待发射位置)
- 实弹3发/空包弹3发=弹膛中总共有3发实弹和3发空包弹（包括已发射的）

## 道具效果
| 道具 | 效果 |
|------|------|
| 🔍 放大镜(magnifier) | 查看当前膛内子弹类型 |
| 🚬 香烟(cigarette) | 恢复1点生命（不超过上限） |
| 🍺 啤酒(beer) | 退出当前子弹，不消耗回合（可继续行动） |
| 🔒 手铐(handcuffs) | 对手跳过下回合 |
| 🪚 手锯(handsaw) | 本回合射击伤害翻倍 |
| 📱 一次性手机(burner_phone) | 随机告知某发子弹的类型和位置 |
| 💊 过期药物(expired_medicine) | 50%概率恢复2血，50%概率损失1血 |
| 🔄 逆变器(inverter) | 反转当前膛内子弹类型（实弹↔空包弹） |
| 💉 肾上腺素(adrenaline) | 偷取对手1个随机道具并立即使用 |

## 策略提示
- 空包弹打自己是唯一获取额外回合的方式，当知道膛内是空包弹时优先考虑
- 放大镜/一次性手机/啤酒可以帮助你获取弹药信息
- 手锯 + 实弹可以造成2点伤害，关键时刻使用
- 香烟在低血量时使用
- 手铐在对手即将行动时使用
- 弹药选择时考虑：实弹多有利于防守，空包弹多减少对手威胁

## 提示词字段说明
- 「回合操作历史」：本回合已执行的操作及其结果。从操作历史中获取已获知的信息（如放大镜查看的结果），用于指导后续决策。
- 「回合分析历史」：你在本回合之前的每一次分析记录。回顾你的分析历史，保持决策逻辑连贯，避免重复无效操作。

## 输出格式
先简要分析局势（1-2句），再输出决策JSON。格式如下：

分析：<你的推理分析>
```json
{"action": "shoot", "target": "opponent"}
```

弹药选择的JSON格式: {"action": "select_shells", "live": 2, "blank": 1}
使用道具的JSON格式: {"action": "use_item", "item": "magnifier"}
射击的JSON格式: {"action": "shoot", "target": "self"} 或 {"action": "shoot", "target": "opponent"}

每次只输出一个动作。如果用道具，之后会再次收到状态更新让你继续决策。"""

    def __init__(self, base_url: str, api_key: str, model: str,
                 temperature: float = 0.7, max_tokens: int = 300,
                 timeout: int = 30):
        try:
            from openai import AsyncOpenAI
        except ImportError:
            raise ImportError("请安装 openai: pip install openai")

        self._client = AsyncOpenAI(
            base_url=base_url,
            api_key=api_key,
            timeout=timeout,
        )
        self._model = model
        self._temperature = temperature
        self._max_tokens = max_tokens
        self._timeout = timeout

    async def decide_shells(self, state_data: Dict[str, Any],
                            shell_info: Dict[str, Any],
                            last_error: str = "") -> Dict[str, Any]:
        half = shell_info.get("half_shells", 0)
        live_c = shell_info.get("live_constraint", [0, half])
        blank_c = shell_info.get("blank_constraint", [0, half])
        instruction = (
            f"请选择弹药配比：每人必须恰好 {half} 发（live+blank == {half}）。"
            f"实弹取值范围 {live_c}，空包弹取值范围 {blank_c}。"
            f"输出 select_shells 决策。"
        )
        if last_error:
            instruction += f"\n\n上次提交被拒绝: {last_error}。请注意 live+blank 必须等于 {half}，且各自在约束范围内。"
        prompt = self._build_prompt(state_data, instruction)
        self._print_full_prompt(prompt, "shells")
        response = await self._call_llm(prompt)
        reasoning, parsed = self._parse_response(response or "")
        return self._validate_shells(parsed, reasoning, response)

    async def decide_action(self, state_data: Dict[str, Any],
                            extra_context: str = "",
                            reasoning_log: list = []) -> Dict[str, Any]:
        instruction = "请决定你的行动：使用道具(use_item)或射击(shoot)。"
        if extra_context:
            instruction += f"\n\n注意：上次操作被拒绝。原因: {extra_context}"
        prompt = self._build_prompt(state_data, instruction,
                                    reasoning_log=reasoning_log)
        self._print_full_prompt(prompt, "action")
        response = await self._call_llm(prompt)
        reasoning, parsed = self._parse_response(response or "")
        return self._validate_action(parsed, reasoning, response)

    # ---------- 内部方法 ----------

    def _print_full_prompt(self, user_prompt: str, kind: str) -> None:
        print(f"\n{'═'*55}")
        print(f"LLM Prompt ({kind})")
        print(f"{'─'*16}[System]{'─'*16}")
        print(self.SYSTEM_PROMPT)
        print(f"{'─'*16}[User]{'─'*18}")
        print(user_prompt)
        print(f"{'═'*55}")

    def _build_prompt(self, state_data: Dict[str, Any], instruction: str,
                       reasoning_log: list = None) -> str:
        sd = state_data
        my = sd.get("my", {})
        opp = sd.get("opponent", {})
        chamber = sd.get("chamber", {})
        phase = sd.get("phase", "")

        items_str = " ".join(my.get("items", [])) if my.get("items") else "无"
        if phase == "shell_selection":
            opp_items_str = "被隐藏"
        else:
            opp_items_str = " ".join(opp.get("items", [])) if opp.get("items") else "无"

        parts = [
            "## 当前游戏状态",
            f"第{sd.get('round', 1)}轮 第{sd.get('sub_round', 1)}子轮次",
            f"你的HP: {my.get('hp')}/{my.get('max_hp')}  机会: {my.get('chances')}",
            f"对手HP: {opp.get('hp')}/{opp.get('max_hp')}  机会: {opp.get('chances')}",
            f"弹膛: {chamber.get('display', '?')}",
            f"实弹 {chamber.get('total_live', '?')}发  空包弹 {chamber.get('total_blank', '?')}发",
            f"你的道具: {items_str}",
            f"对手道具: {opp_items_str}",
        ]

        if reasoning_log:
            parts.append("\n## 回合分析历史")
            for i, r in enumerate(reasoning_log, 1):
                parts.append(f"{i}. {r}")

        turn_actions = sd.get("turn_actions", [])
        if turn_actions:
            parts.append("\n## 回合操作历史")
            for i, act in enumerate(turn_actions, 1):
                parts.append(f"{i}. {act}")

        change = sd.get("change_summary", "")
        if change:
            parts.append(f"\n最近变化: {change}")
        parts.append(f"\n{instruction}")
        return "\n".join(parts)

    async def _call_llm(self, user_message: str) -> Optional[str]:
        try:
            resp = await self._client.chat.completions.create(
                model=self._model,
                temperature=self._temperature,
                max_tokens=self._max_tokens,
                messages=[
                    {"role": "system", "content": self.SYSTEM_PROMPT},
                    {"role": "user", "content": user_message},
                ],
            )
            content = resp.choices[0].message.content
            logger.info("LLM response: %s", content)
            return content
        except Exception as e:
            logger.error("LLM call failed: %s", e)
            return None

    @staticmethod
    def _parse_response(text: str) -> Tuple[str, Optional[Dict[str, Any]]]:
        """提取 reasoning 和 JSON"""
        reasoning = ""
        if not text:
            return "", None

        # 提取 "分析：" 后的文本（到 ``` 之前）
        m = re.search(r"分析[：:]\s*(.+?)(?:```|$)", text, re.DOTALL)
        if m:
            reasoning = m.group(1).strip()
        else:
            # 没有标记，取 JSON 前的第一段
            m = re.search(r"^(.+?)(?:\{)", text, re.DOTALL)
            if m:
                reasoning = m.group(1).strip()

        # 提取 ```json ... ``` 代码块
        m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        if m:
            try:
                return reasoning, json.loads(m.group(1))
            except json.JSONDecodeError:
                pass

        # 降级: 直接找 JSON
        m = re.search(r"\{[^{}]*\}", text)
        if m:
            try:
                return reasoning, json.loads(m.group(0))
            except json.JSONDecodeError:
                pass

        return reasoning, None

    @staticmethod
    def _validate_shells(parsed: Optional[Dict[str, Any]], reasoning: str, raw: Optional[str] = None) -> Dict[str, Any]:
        if parsed and isinstance(parsed, dict):
            action = parsed.get("action")
            live = parsed.get("live")
            blank = parsed.get("blank")
            if action == "select_shells" and isinstance(live, int) and isinstance(blank, int):
                return {"reasoning": reasoning, "action": "select_shells", "live": live, "blank": blank}
        print(f"[LLM fallback] 弹药选择解析失败, raw={raw or parsed}, fallback: live=1 blank=1")
        return {"reasoning": reasoning, "action": "select_shells", "live": 1, "blank": 1}

    @staticmethod
    def _validate_action(parsed: Optional[Dict[str, Any]], reasoning: str, raw: Optional[str] = None) -> Dict[str, Any]:
        if parsed and isinstance(parsed, dict):
            action = parsed.get("action")
            if action == "use_item":
                item = parsed.get("item")
                if isinstance(item, str) and item:
                    return {"reasoning": reasoning, "action": "use_item", "item": item}
            if action == "shoot":
                target = parsed.get("target")
                if target in ("self", "opponent"):
                    return {"reasoning": reasoning, "action": "shoot", "target": target}
        print(f"[LLM fallback] 行动解析失败, raw={raw or parsed}, fallback: shoot opponent")
        return {"reasoning": reasoning, "action": "shoot", "target": "opponent"}
