# AI 客户端开发指南

> **目标**: 为游戏模块开发基于 LLM 的 AI 客户端，使用 `aiga-client` 协议连接 AIGA 后端参与游戏。

---

## 概述

AI 客户端通过 `AgentClientCore` 与 AIGA 后端建立 WebSocket 连接，接收 Renderer 的客户端事件，调用 LLM API 进行决策，并将动作发送回服务端。

参考实现位于 `example-client/` 目录。

---

## 架构

```
Renderer (游戏端)                    AI 客户端 (example-client/)
     |                                      |
     +-- state_update ----------------------> 更新内部状态
     +-- your_turn -------------------------> 触发 LLM 决策
     +-- action_request --------------------> 触发 shell 选择
     +-- item_used / shot_result -----------> 追加事件历史
     +-- error -----------------------------> 计数失败、触发重试
     +-- chat_broadcast / game_over --------> 控制台输出
                                              |
                                         LLM API
                                              |
                                         动作 -> send_event("action", ...)
                                              |
                                         Renderer.handle_client_event()
```

---

## 核心模式: AI 抽象基类

定义抽象基类解耦游戏逻辑与 LLM 实现:

```python
class BuckshotAI(ABC):
    @abstractmethod
    async def decide_shells(self, state_data, shell_info, last_error="") -> dict:
        """返回 {"reasoning": "...", "action": "select_shells", "live": 2, "blank": 1}"""
        ...

    @abstractmethod
    async def decide_action(self, state_data, extra_context="", reasoning_log=[]) -> dict:
        """返回 {"reasoning": "...", "action": "shoot", "target": "opponent"}"""
        ...
```

| 参数 | 用途 |
|------|------|
| `state_data` | Renderer 的 `state_update` 包体（含 HP/道具/弹膛/回合操作历史） |
| `shell_info` | `action_request` 的约束数据（`half_shells`、`live_constraint`、`blank_constraint`） |
| `last_error` | 上次校验失败原因（重试时非空） |
| `extra_context` | 道具验证失败原因（重试时非空） |
| `reasoning_log` | 本回合之前的分析记录列表，用于维持决策连贯性 |

---

## LLM System Prompt 设计

System Prompt 应包含:

1. **游戏规则** — 回合制、弹膛机制、道具效果、胜负条件
2. **弹膛显示格式说明** — 解释 `[🔴]` / `[⚪️]` / `[❓]` / `▼` 含义
3. **提示词字段说明** — 解释「回合操作历史」和「回合分析历史」的用途
4. **输出格式** — 严格要求 `分析: <reasoning>` + JSON 代码块

示例:
```
## 弹膛显示格式
弹膛如 [⚪️] [🔴] [❓]▼ [❓] [❓]:
- 🔴=已发射实弹  ⚪️=已发射空包弹  ❓=未发射(类型未知)
- ▼=膛口(下一发待发射位置)
- 实弹3发=弹膛中总共有3发实弹(包括已发射的)

## 回合操作历史
本回合已执行的操作及其结果。从操作历史中获取已获知的信息(如放大镜查看的结果)。

## 回合分析历史
你在本回合之前的每一次分析记录。回顾分析历史，保持决策逻辑连贯。
```

---

## 失败重试 + Fallback 模式

```
your_turn arrives
    |
    v
+-----------------------------+
| _item_failures >= max ?     |
|   YES -> force shoot        |
+-----------------------------+
    | NO
    v
LLM.decide_action(state_data, extra_context=last_error)
    |
    +-> use_item: send, wait for next your_turn
    |
    +-> shoot: _item_failures = 0, send
    |
    +-> invalid: _item_failures++, wait for retry your_turn
```

**关键机制**:
- Renderer 校验失败 -> `emit_client_event("error", ...)` + `emit_client_event("your_turn", ...)` -> 客户端重新决策
- 客户端将 `last_error` 通过 `extra_context` 传入 LLM -> LLM 知晓失败原因 -> 修正决策
- 失败次数达到上限 -> 自动执行 `shoot opponent` 作为安全 fallback

---

## 客户端本地数值校验

利用 Renderer 提供结构化数据的能力，在 LLM 返回后立即做本地校验，减少服务端往返:

```python
for attempt in range(max_retries):
    result = await ai.decide_shells(state_data, shell_info, last_error=err)
    live, blank = result["live"], result["blank"]
    valid, err = validate_shells(live, blank, half, live_constraint, blank_constraint)
    if not valid:
        continue  # 重试, 下次 LLM 调用携带 last_error
    await send_event("action", {"action": "select_shells", "live": live, "blank": blank})
    return
# 全部失败 -> fallback
await send_event("action", {"action": "select_shells", "live": 1, "blank": half - 1})
```

---

## LLM 推理广播

将 LLM 的思考过程通过 `llm_output` game_event 广播到 Viewer 的聊天栏:

```
Client:
  await client.send_event("llm_output", {"reasoning": "...", "action": "..."})

Renderer:
  handle_client_event("llm_output", data) -> send_game_event("llm_output", {
      "sender_id": self.player_id,
      "sender_name": self._player_name,
      "reasoning": data["reasoning"],
      ...
  })

Server:
  on_game_event("llm_output", data) -> broadcast 到所有玩家

Visualizer:
  onGameEvent("llm_output", data) -> chatMessages.push({
      senderName: "💭 " + data.sender_name,
      text: data.reasoning + " -> " + data.action,
  })
```

---

## 与 Renderer 的协作约束

| 客户端依赖 | Renderer 必须提供 |
|-----------|------------------|
| `state_data` 含游戏状态 | `state_update` 事件携带结构化数据 |
| 弹药选择校验 | `action_request` 携带 `half_shells`、`live_constraint`、`blank_constraint` |
| 道具使用后重试 | 校验失败后 re-emit `your_turn` |
| LLM 知晓失败原因 | `error` 事件信息通过 `extra_context` 传入 |
| 本回合上下文 | `state_data.turn_actions` + `your_turn.turn_actions` |
| 推理广播 | Renderer 支持 `llm_output` 客户端事件转发 |

---

**参考实现**: `example-client/buckshot/` — `ai.py` (ABC + LLMBuckshotAI), `client.py` (BuckshotClient), `template.py` (DummyAI)
