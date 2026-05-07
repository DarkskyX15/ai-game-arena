# 服务器接口设计指南

> **阶段**: 3.1 接口设计  
> **目标**: 设计游戏服务器端的接口实现，基于 GameInterface  
> **产出文件**: `game-modules/{your_game}/docs/server.md`

---

## 概述

> **⚠️ 重要**: 游戏模块 **必须** 在 `__init__.py` 中暴露 `game_factory` 工厂函数，这是与 AIGA 后端集成的必要条件。

服务器接口设计是将游戏逻辑转化为代码实现的关键步骤。通过实现 `GameInterface` 抽象基类，游戏模块可以与 AIGA 平台无缝集成。

---

## GameInterface 接口概览

`GameInterface` 是 AIGA 平台定义的游戏服务器抽象基类，所有游戏模块必须继承并实现此类。

### 接口方法总览

| 方法 | 作用 | 调用时机 |
|------|------|----------|
| `setup(config)` | 设置游戏配置 | 游戏创建时，由 `GameManager.create_game()` 调用 |
| `initialize()` | 初始化游戏逻辑 | 游戏创建时（紧随 `setup` 后），由 `GameSession.start()` 调用 |
| `get_state()` | 获取当前游戏状态 | 状态同步时，由平台调用（`notify_state_changed()` 触发后自动调用） |
| `on_game_event(player_id, event_type, data)` | 处理游戏事件 (RPC) | 玩家发送事件时，由平台转发调用 |
| `on_system_event(event_type, data)` | 处理系统控制事件 (来自管理API) | 平台发送系统命令时调用（如开始游戏、强制结束等） |
| `is_game_over()` | 检查游戏是否结束 | 平台定期检查游戏状态 |
| `is_full()` | 检查游戏是否满员 | 玩家尝试加入游戏时调用 |

### 回调方法（由平台注入）

| 方法 | 作用 | 使用时机 |
|------|------|----------|
| `notify_state_changed(is_full)` | 通知平台状态已变更，触发状态同步 | 游戏状态变更后调用 |
| `emit_game_event(player_id, event_type, data)` | 向指定玩家发送游戏事件 | 需要通知玩家时调用 |

### 调用流程示例

```
游戏创建流程:
GameManager.create_game() → setup(config) → GameSession.start() → initialize()
                                                                    ↓
                                                            游戏等待玩家加入

游戏开始流程:
等待 start_game 系统事件 → on_system_event("start_game") → 游戏正式开始

游戏进行流程:
玩家发送事件 → on_game_event() → 更新状态 → notify_state_changed()
                                    ↓
                            平台调用 get_state() 获取新状态
                                    ↓
                            emit_game_event() 通知玩家事件

游戏结束流程（三种方式）:

1. 自动清理（定期）:
   is_game_over() 返回 True → 平台定期清理（60秒间隔）→ 自动销毁游戏会话

2. 强制结束（管理API）:
   管理员调用 force-end API → 发送 force_end 系统事件 → 游戏执行结束逻辑

3. 强制停止（会话关闭）:
   会话停止 → 发送 force_stop 系统事件 → 游戏执行清理逻辑
```

---

## 服务器接口文档内容要点

### 1. 类结构与模块设计

**需要明确的内容**:
- 主类的名称和继承关系？
- 需要哪些内部模块/类来支持？
- 类的属性如何组织？

**必须满足的要求**:
- **主类必须继承 `GameInterface`**，这是与 AIGA 平台集成的必要条件
- **必须在 `__init__.py` 中暴露 `game_factory` 工厂函数** - AIGA 后端通过此函数创建游戏实例
- 类名建议以游戏名称命名，如 `GuessNumberGame`、`TicTacToeGame`

**导出示例**:
```python
# __init__.py
from .game import GuessNumberGame

# AIGA 后端通过此工厂函数创建游戏实例
game_factory = GuessNumberGame

__all__ = ["GuessNumberGame", "game_factory"]
```

**内部模块建议**:
- `state.py` - 状态管理（可选，简单游戏可直接在类中管理）
- `actions.py` - 动作处理逻辑
- `types.py` - 类型定义（枚举、数据类）

**注意点**:
- 保持类的职责单一
- 复杂逻辑拆分到内部方法或模块
- 类型定义应该清晰明确

---

### 2. setup() 方法设计

**需要明确的内容**:
- 需要哪些配置项？
- 配置项的默认值是什么？
- 如何验证配置的合法性？

**关于配置字典**:
> `setup()` 接收的配置字典是符合 `game.json` 定义格式的**直接数据字典**，不包含 `game.json` 中的格式描述信息（如 `type`、`description` 等）。
>
> 例如，如果 `game.json` 中定义了 `max_players` 配置，接收到的字典将是 `{"max_players": 4}`，而不是包含格式描述的完整配置对象。

**设计要点**:
- 解析配置字典，提取游戏参数
- 初始化游戏特定的配置对象
- 验证配置合法性（如范围检查）

**推荐实践**:
- **提取单独的配置类**来管理配置项和验证逻辑
- 配置类负责：
  - 定义配置项的默认值
  - 实现配置验证逻辑（类型检查、范围检查等）
  - 提供配置项的访问方法

**示例**:
```python
class GameConfig:
    """游戏配置类"""
    def __init__(self, config: Dict[str, Any]):
        self.max_players = config.get("max_players", 4)
        self.max_rounds = config.get("max_rounds", 10)
        self.validate()
    
    def validate(self):
        """验证配置合法性"""
        if self.max_players < 2 or self.max_players > 8:
            raise ValueError("max_players must be between 2 and 8")

class MyGame(GameInterface):
    def setup(self, config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        try:
            self.config = GameConfig(config)  # 使用配置类
            return None  # 返回 None 表示成功
        except ValueError as e:
            # 返回字典表示失败，错误信息会被填充到外部的 details 字段
            return {"field": "max_players", "error": str(e)}
```

**注意点**:
- 配置项应该与 `game.json` 中的配置定义对应
- 提供合理的默认值
- **返回值**: 
  - 返回 `None` 表示配置成功
  - 返回 `Dict[str, Any]` 表示配置失败，返回的错误信息字典会被填充到外部的 `details` 字段中
- **不要主动抛出异常**来表示 setup 失败，应通过返回错误字典来报告错误

---

### 3. get_state() 方法设计

**需要明确的内容**:
- 返回的状态包含哪些字段？
- **返回的状态结构必须与产出的 `game_state.md` 文档中的描述完全一致**

**设计要点**:
- 返回游戏状态，该状态将作为**客户端状态**提供给所有客户端
- 根据 `game_state.md` 中的简化原则，**客户端状态可以与完整状态一致，不做过滤**
- 确保返回字典中的所有值都可以被 JSON 序列化

**关于状态过滤**:
> 参考 `game_state.md` 中的说明：为了实现简单，客户端状态可以完全与完整状态一致，不做过滤。服务器可以直接返回完整状态作为客户端状态。

**注意点**:
- 状态结构必须与 `game_state.md` 设计一致
- 返回字典中的所有值必须可以被 JSON 序列化（如复杂对象需转换为字典，枚举需转换为字符串或数值）

---

### 4. on_game_event() 方法设计（核心）

> **重要性**: ⭐⭐⭐ 这是游戏服务器的核心处理逻辑。

**需要明确的内容**:
- 支持哪些游戏事件？
- 每个事件的处理逻辑是什么？
- 如何处理事件分发？

**设计要点**:
- 使用事件分发模式（字典映射或 if-elif）处理不同类型的事件
- 验证事件合法性（是否是该玩家的回合、动作是否有效等）
- 更新游戏状态
- 触发状态同步（调用 `notify_state_changed()`）
- 发送游戏事件通知（调用 `emit_game_event()`）

**事件处理表（核心产出）**:

必须提供清晰的事件处理表，包含以下字段：

| 事件类型 | 处理方法 | 处理逻辑概述 |
|----------|----------|--------------|
| {event_type} | {方法名} | {简要说明处理步骤} |

**注意点**:
- 事件类型必须与 `game_events.md` 中定义的一致
- 处理逻辑必须与 `game_logic.md` 中的动作提取对应
- 必须验证事件合法性，防止非法操作
- 状态变更后必须调用 `notify_state_changed()` 触发同步
- 需要通知玩家的事件必须调用 `emit_game_event()`

**服务端设计范式与客户端约束**：

由于单个 WebSocket 连接中的消息顺序是可控的，服务端可以选择以下两种设计范式：

| 范式 | 服务端设计 | 客户端约束 |
|------|-----------|-----------|
| **范式1: 状态优先** | 在事件处理函数末尾，**先触发状态同步（`notify_state_changed()`），再发送游戏事件（`emit_game_event()`）** | 客户端可以混合依赖 `on_state_update` 和 `on_game_event`，因为状态更新先于游戏事件到达 |
| **范式2: 无特殊设计** | 服务端不保证状态更新与游戏事件的发送顺序 | 客户端**不能**混合依赖状态和事件。单个行为的 UI 更新来源必须二选一：<br>① **状态驱动**：从 `on_state_update` 的状态中抽取行为所需信息<br>② **事件驱动**：从 `on_game_event` 的事件数据中获取完整信息（要求事件携带完整数据） |

**推荐**：采用**范式1（状态优先）**，简化客户端逻辑，使客户端可以自由混合依赖状态和事件。

**范式2 的事件设计要求**：如果选择不做特殊设计（范式2），则游戏事件中需要包含客户端展示所需的**所有信息**，事件字段设计需要与 [game_events.md](../02-state-events/game_events.md) 同步。例如：`turn_switched` 事件需要包含 `current_player` 字段，而不是让客户端从状态中查询。

> ⚠️ **常见陷阱：`notify_state_changed()` 多次调用导致重复事件**
>
> 当事件处理方法链中多个内部方法各自调用 `notify_state_changed()` 时，会导致 Renderer 收到多次 `on_state_update`，进而发射重复的客户端事件（如 `your_turn`）。
>
> **典型反例**（射击处理）:
> ```
> _handle_shoot():
>     apply_damage()
>     await notify_state_changed(True)       ← 第1次: current_turn 仍是 shooter
>     emit_shot_result(...)
>     await _switch_turn()                   ← 内部调用 notify_state_changed(True)
>         └─ set current_turn = opponent     ← 第2次: current_turn 已切换
> ```
>
> 第1次通知时 Renderer 检测到 `is_my_turn=True` → 发射 `your_turn`（此时实际已轮到对手）。
>
> **正确做法**：**仅在事件处理方法的最外层末尾调用一次 `notify_state_changed()`**，将回合切换等变更在调用之前完成：
> ```
> _handle_shoot():
>     apply_damage()
>     emit_shot_result(...)
>     await _switch_turn(inline)             ← 状态变更但不通知
>     await notify_state_changed(True)       ← 唯一一次通知，状态已完整
> ```

---

### 5. on_system_event() 方法设计

**需要明确的内容**:
- 需要处理哪些系统事件？
- 每个系统事件的处理逻辑是什么？
- 返回值如何构造？

**标准系统事件**:

| 事件 | 说明 | 典型处理 |
|------|------|----------|
| `start_game` | 开始游戏 | 验证条件，开始游戏流程 |
| `force_end` | 强制结束 | 游戏根据实际需要决定响应逻辑（如立即结束并结算、或进入收尾阶段等） |
| `add_player` | 添加玩家 | 添加玩家到游戏 |
| `kick_player` | 踢出玩家 | 移除指定玩家 |
| `player_disconnect` | 玩家断线 | 标记玩家离线，检查是否继续 |
| `force_stop` | 强制停止 | 立即停止游戏 |

**设计要点**:
- 使用事件分发模式处理不同类型的系统事件
- 返回统一的格式：`{"success": bool, "message": str}`
- 系统事件可能改变游戏的生命周期状态

**注意点**:
- 系统事件由平台触发，必须实现对应的处理逻辑
- 处理失败时返回 `success: false` 和错误信息
- `start_game` 是实际开始游戏的触发点

---

### 6. initialize() 方法设计

**需要明确的内容**:
- 需要初始化哪些内部状态？
- 初始状态的默认值是什么？
- 是否需要初始化其他内部模块（如消息总线、AI 代理等）？

**设计要点**:
- **整个服务器逻辑模块的初始化**：除了游戏状态，还可以初始化其他内部模块
- 初始化游戏内部状态（玩家列表、游戏状态等）
- 不直接开始游戏（等待 `start_game` 系统事件）
- 返回初始化是否成功

**注意点**:
- 与 `setup()` 的区别：`setup()` 接收配置，`initialize()` 初始化状态
- 初始化失败应该返回 `False`
- 初始状态应该与 `game_state.md` 中的初始状态定义一致
- 可以在此初始化游戏内部的消息总线、AI 代理、定时器等组件

---

### 7. is_game_over() 和 is_full() 方法设计

**需要明确的内容**:
- 游戏结束的条件是什么？
- 游戏满员的标准是什么？

**设计要点**:
- `is_game_over()`: 根据游戏状态判断是否结束
- `is_full()`: 根据玩家数量判断是否满员

**注意点**:
- 判断逻辑应该简单明确
- `is_game_over()` 会被平台定期调用检查游戏状态
- **`is_game_over()` 返回 `True` 后，游戏会话会被认为不再活跃，会在特定时刻被直接清除**。确保在游戏会话不再被使用时（如游戏真正结束且不需要再访问游戏数据时）才返回 `True`
- `is_full()` 用于控制玩家加入，当返回 `True` 时新玩家将无法加入游戏

---

### 8. 回调辅助方法使用

**可用的回调方法**:

| 方法 | 作用 | 使用场景 |
|------|------|----------|
| `notify_state_changed(is_full)` | 触发状态同步 | 状态变更后调用，`is_full` 参数表示是否发送全量状态（`True`=全量，`False`=增量） |
| `emit_game_event(player_id, event_type, data)` | 发送游戏事件 | 需要通知玩家时调用，`player_id` 为 `"*"` 时表示广播 |

**注意点**:
- 状态变更后**必须**调用 `notify_state_changed()` 触发同步
- 回调方法由平台注入，直接调用即可

---

## 文档撰写建议

### 结构化定义
- 先设计类结构和属性
- 然后逐个设计方法的实现逻辑
- 使用表格展示事件处理映射关系

### 与前后文档衔接
- `get_state()` 返回的状态结构**必须**与 `game_state.md` 中定义的完整状态一致
- `on_game_event()` 处理的事件类型**必须**与 `game_events.md` 中的事件定义一致
- 事件处理逻辑**必须**与 `game_logic.md` 中的动作提取对应

### 实用性优先
- 设计应该便于代码实现
- 复杂逻辑应该拆分为内部方法
- 考虑异常情况和边界条件

---

## 下一步

完成服务器接口设计后，进入 [renderer.md](./renderer.md) 进行 Renderer 设计。

---

**参考**: [GameInterface 详细文档](../../api/game-interface.md)
