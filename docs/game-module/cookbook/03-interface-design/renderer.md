# Renderer 设计指南

> **阶段**: 3.2 接口设计  
> **目标**: 设计 Python Renderer，负责状态过滤和自然语言渲染  
> **产出文件**: `game-modules/{your_game}/docs/renderer.md`

---

## 概述

> **⚠️ 重要**: Renderer **必须**继承 `RendererBase` 基类，这是与 AIGA 客户端集成的必要条件。禁止重写 `__init__` 方法，初始化逻辑应在 `initialize()` 方法中实现。

Renderer 是 AIGA 客户端的核心组件，作为游戏逻辑与用户代码之间的桥梁，负责：
1. **状态过滤**: 在渲染自然语言时移除敏感信息，生成玩家特定的状态视图
2. **自然语言渲染**: 将游戏状态转换为 AI 可理解的文本描述
3. **事件处理**: 处理服务端游戏事件并选择性转换为客户端事件
4. **动作验证**: 预处理用户代码发送的客户端事件，验证后转换为 game_event 发送至服务器

### 核心工作流程

```
┌─────────────────┐     客户端事件      ┌─────────────────┐
│   用户代码       │ ◄────────────────► │    Renderer     │
│  (AI Agent)     │                    │  (继承RendererBase)│
└─────────────────┘                    └────────┬────────┘
                                                │
                                                │ game_event
                                                ▼
┌─────────────────┐     服务端事件      ┌─────────────────┐
│   AIGA 客户端    │ ◄────────────────► │    游戏服务器    │
│   (WebSocket)   │                    │   (GameInterface)│
└─────────────────┘                    └─────────────────┘
```

**说明**:
- Renderer 通过 `emit_client_event()` 向用户代码发送客户端事件
- 用户代码通过客户端事件与 Renderer 交互
- Renderer 通过 `send_game_event()` 向服务器发送 game_event
- Renderer 通过 `on_state_update()` 和 `on_game_event()` 接收服务器消息

---

## RendererBase 接口概览

`RendererBase` 是 AIGA 客户端定义的渲染器抽象基类，所有游戏特定的 Renderer 都需要继承此类。

### 接口源码

[base.py](../../../python-package/aiga-client/src/aiga_client/renderer/base.py)

```python
class RendererBase(ABC):
    """渲染器基类 - 所有游戏特定的 Renderer 都需要继承此类"""
    
    def __init__(self, core: "AgentClientCore"):
        self._core = core
        self._emit_client_event: Optional[Callable] = None
        self._send_game_event: Optional[Callable] = None
```

### 必须实现的方法

| 方法 | 作用 | 调用时机 |
|------|------|----------|
| `on_state_update(is_full, state, version)` | 处理状态更新 | 接收到 WS state_full/state_delta 消息时 |
| `on_game_event(event_type, data)` | 处理服务端 game_event | 接收到 WS game_event 消息时 |
| `handle_client_event(event_type, data)` | 预处理客户端事件 | 用户程序发送事件时 |

### 可选重写的方法

| 方法 | 作用 | 调用时机 |
|------|------|----------|
| `initialize()` | 初始化渲染器 | Renderer 创建后 |
| `cleanup()` | 清理资源 | Renderer 销毁前 |

### 辅助方法

| 方法 | 作用 |
|------|------|
| `emit_client_event(event_type, data)` | 向用户代码发布事件 |
| `send_game_event(event_type, data)` | 向服务器发送 game_event |

### 属性访问

| 属性 | 说明 |
|------|------|
| `core` | Core 实例 |
| `state` | 当前游戏状态 |
| `player_id` | 当前玩家 ID |
| `game_type` | 游戏类型 |

---

## Renderer 文档内容要点

### 1. 类结构设计

**需要明确的内容**:
- Renderer 类的名称和继承关系？
- 需要哪些内部属性来维护状态？
- 通过 `ExportRenderer` 导出的具体类是？
- 是否需要额外的辅助类来封装特定功能？

**必须满足的要求**:
- **主类必须继承 `RendererBase`**，这是与 AIGA 客户端集成的必要条件
- **禁止重写 `__init__` 方法** - `RendererBase` 的 `__init__` 已经初始化了必要属性（`core`, `state`, `player_id` 等），重写可能导致初始化失败。如有自定义初始化需求，请在 `initialize()` 方法中实现
- **必须通过 `ExportRenderer` 导出** - AIGA 客户端通过 `ExportRenderer` 名称加载 Renderer 类，必须在 `__init__.py` 中导出此名称
- 类名建议以游戏名称命名，如 `GuessNumberRenderer`

**导出示例**:
```python
# renderer/__init__.py
from .renderer import GuessNumberRenderer

# AIGA 客户端通过此名称加载 Renderer
ExportRenderer = GuessNumberRenderer

__all__ = ["ExportRenderer", "GuessNumberRenderer"]
```

**推荐设计**:
- **状态过滤类**（可选）: 将状态过滤逻辑封装为独立的类，如 `StateFilter`，使代码结构更清晰
- **自然语言渲染类**（可选）: 将文本模板和渲染逻辑封装为独立的类，如 `NaturalLanguageRenderer`，便于维护和复用

**注意点**:
- 保持类的职责单一
- 复杂逻辑拆分为内部方法或独立类
- 辅助类设计应便于单元测试

---

### 2. 客户端事件设计

> **重要性**: ⭐⭐⭐ 客户端事件是 Renderer 与用户代码交互的核心机制，必须在设计初期就明确定义。

**概述**:
客户端事件是 Renderer 与用户代码之间的通信机制。Renderer 通过客户端事件将游戏状态和变化通知用户代码，用户代码通过发送事件与 Renderer 交互，以此形成参与游戏逻辑的闭环。

**重要原则**:
- **客户端事件由 Renderer 自行定义**，没有强制要求的事件类型
- 事件名称、格式和功能完全由游戏需求决定
- 客户端事件与服务器发送的 `game_event` 是相互独立的系统

**需要明确的内容**:
- 需要定义哪些客户端事件？
- 每个事件的传递方向是什么（Renderer → 用户代码 / 用户代码 → Renderer）？
- 事件的数据格式如何设计？
- 客户端事件与服务器 `game_event` 之间是否存在联系？

**客户端事件表（核心产出）**:

必须提供清晰的客户端事件表，包含以下字段：

| 事件名称 | 传递方向 | 数据格式 | 功能说明 | 与 server game_event 的联系 |
|----------|----------|----------|----------|----------------------------|
| {event_name} | Renderer → 用户代码 / 用户代码 → Renderer | {数据字段} | {功能描述} | {关联的 game_event 或无} |

**事件数据格式说明**:

客户端事件的数据格式建议使用字典结构，包含以下常用字段：

```python
{
    "event_type": "state_update",      # 事件类型（与事件名称一致）
    "data": {                           # 事件数据负载
        "state": {...},                 # 过滤后的游戏状态（可选）
        "message": "自然语言描述",       # 渲染后的文本（可选）
        "timestamp": 1234567890,        # 时间戳（可选）
        # 其他自定义字段...
    }
}
```

**注意**: 事件格式完全由 Renderer 自行定义，上述仅为参考建议。设计时应考虑用户代码（AI Agent）的处理便利性。

**常见客户端事件类型（参考）**:

| 事件名称 | 传递方向 | 功能 |
|----------|----------|------|
| `state_update` | Renderer → 用户代码 | 通知状态更新 |
| `action_request` | Renderer → 用户代码 | 请求用户执行动作 |
| `game_event` | Renderer → 用户代码 | 转发或转换后的游戏事件 |
| `error` | Renderer → 用户代码 | 报告错误信息 |
| `action` | 用户代码 → Renderer | 用户执行的动作 |
| `initialized` | Renderer → 用户代码 | 渲染器初始化完成 |

**注意点**:
- 客户端事件名称应具有描述性，便于用户代码理解
- 事件数据格式应保持一致，便于用户代码处理
- 考虑提供事件类型常量或枚举，避免硬编码
- 文档中应清晰说明每个事件的使用场景和示例

---

### 3. on_state_update() 方法设计

**需要明确的内容**:
- 需要向用户代码发布哪些客户端事件？
- 是否需要在此方法中执行其他逻辑？

**设计要点**:
- 向用户代码发布客户端事件（如 `state_update` 等，事件名称和格式由 Renderer 自行定义）
- 根据游戏需求执行其他必要的逻辑

**注意点**:
- **自然语言渲染不与该方法绑定** - 通过 `self.state` 属性，Renderer 可以在任何时刻将游戏状态渲染为自然语言
- `on_state_update` 与 `on_game_event` 一样，仅作为可选的接收服务器消息的位置，但即使不做特殊处理也必须实现该方法
- **状态更新由 Client 代码自动处理**，Renderer 无法对状态做出过滤，状态过滤期待在渲染为自然语言时完成
- `is_full` 参数表示是否为全量状态更新
- 状态版本号可用于检测状态一致性
- 客户端事件（发送至用户代码的事件）由 Renderer 自行定义，没有强制要求的事件类型

---

### 4. on_game_event() 方法设计

**需要明确的内容**:
- 需要处理哪些服务端事件？
- 哪些服务端事件需要转换为客户端事件？
- 如何处理不需要转发的事件？

**设计要点**:
- 使用事件分发模式（字典映射或 if-elif）处理不同类型的事件
- **选择性转换** - 仅将需要通知用户代码的服务端事件转换为客户端事件
- 处理游戏特定的事件逻辑（如内部状态更新、触发渲染等）

**事件处理表（核心产出）**:

必须提供清晰的事件处理表，包含以下字段：

| 事件类型 | 处理方法 | 转换说明 |
|----------|----------|----------|
| {event_type} | {方法名} | {简要说明转换逻辑，或标注"不转发"} |

**注意点**:
- 事件类型必须与 `game_events.md` 中定义的一致
- **并非所有服务端事件都必须转换为客户端事件** - 仅当用户代码需要知道该事件时才进行转换
- 对于不需要转发的事件，可以在 Renderer 内部处理（如更新内部状态、触发重新渲染等）
- 未知事件可以选择直接转发或忽略
- 考虑事件处理的顺序和依赖关系

**Renderer 设计范式与客户端约束**：

由于单个 WebSocket 连接中的消息顺序是可控的，客户端（Renderer/Visualizer）的设计取决于服务端选择的设计范式：

| 范式 | 服务端设计 | Renderer 约束 |
|------|-----------|---------------|
| **范式1: 状态优先** | 在事件处理函数末尾，**先触发状态同步（`notify_state_changed()`），再发送游戏事件（`emit_game_event()`）** | Renderer 可以混合依赖 `on_state_update` 和 `on_game_event`，因为状态更新先于游戏事件到达 |
| **范式2: 无特殊设计** | 服务端不保证状态更新与游戏事件的发送顺序 | Renderer **不能**混合依赖状态和事件。单个行为的客户端事件来源必须二选一：<br>① **状态驱动**：从 `on_state_update` 的状态中抽取行为所需信息<br>② **事件驱动**：从 `on_game_event` 的事件数据中获取完整信息（要求事件携带完整数据） |

**服务端范式1 下 Renderer 实现建议**：由于状态更新先于游戏事件到达，Renderer 可以自由选择以下任一方式：
- 在 `on_state_update` 中根据 `self.state` 生成客户端事件
- 在 `on_game_event` 中直接使用事件数据生成客户端事件
- **可以混合依赖**：在 `on_game_event` 中读取 `self.state` 来生成客户端事件

**服务端范式2 下 Renderer 实现建议**：
- 对于方式1（状态驱动）：在 `on_state_update` 中根据 `self.state` 生成客户端事件
- 对于方式2（事件驱动）：在 `on_game_event` 中直接使用事件数据生成客户端事件
- **避免混合依赖**：不要在 `on_game_event` 中读取 `self.state` 来生成客户端事件

**参考**：具体设计范式见 [server.md](./server.md) 中的详细说明。

---

### 5. handle_client_event() 方法设计

> **注意**: 客户端动作与客户端事件等价，复用 [2. 客户端事件设计](#2-客户端事件设计) 中的设计。

**需要明确的内容**:
- 支持哪些客户端事件（动作）？
- 如何验证事件合法性？
- 验证失败时如何反馈错误？
- 哪些客户端事件需要转换为 `game_event`？
- 哪些客户端事件仅在本地处理？

**设计要点**:
- 验证客户端事件合法性（如数字范围、是否轮到该玩家等）
- 预处理事件数据
- **选择性转换** - 根据事件功能决定是否需要转换为 `game_event` 发送至服务器
- 对于仅在本地处理的事件，直接执行相应逻辑（如更新 UI、触发渲染等）
- 验证失败时发送错误通知

**动作处理表（核心产出）**:

必须提供清晰的动作处理表，包含以下字段：

| 客户端事件 | 处理方法 | 验证逻辑 | 处理方式 | 转换后的 game_event | 错误反馈 |
|------------|----------|----------|----------|---------------------|----------|
| {event_type} | {方法名} | {验证规则} | 发送至服务器/本地处理 | {对应的 game_event 或 "-"} | {错误信息} |

**注意点**:
- **客户端动作与客户端事件等价**，使用 [2. 客户端事件设计](#2-客户端事件设计) 中定义的客户端事件
- **并非所有客户端事件都需要转换为 `game_event`** - 以事件的具体功能为准
- 发送至服务器的 `game_event` 必须符合 `game_events.md` 中定义的事件格式和要求
- 仅在本地处理的事件（如查询操作、UI 更新等）不需要发送到服务器
- 验证失败时应通过 `emit_client_event("error", ...)` 反馈给用户
- 验证通过后，根据事件功能决定是调用 `send_game_event()` 发送转换后的 `game_event`，还是在本地执行相应逻辑

---

### 6. initialize() 和 cleanup() 方法设计

**需要明确的内容**:
- 需要初始化哪些内部状态？
- 需要清理哪些资源？
- 是否需要启动并发操作（如计时器、轮询等）？

**设计要点**:
- `initialize()`: 初始化渲染器状态，发送初始化完成事件
- `cleanup()`: 清理临时数据，释放资源
- **并发操作管理**: 在 `initialize()` 中启动独立的协程（如计时器、状态轮询等），在 `cleanup()` 中进行清理

**注意点**:
- `initialize()` 在服务器总线处理函数注入后被调用
- 可以在此初始化玩家信息、历史记录等
- `cleanup()` 在 Renderer 销毁前被调用
- **确保并发操作正确清理**: 在 `cleanup()` 中停止所有在 `initialize()` 中启动的协程、计时器等，避免资源泄漏

---

### 7. 状态过滤设计

**需要明确的内容**:
- 当前 `player_id` 不需要/不能知道哪些信息？
- 不同游戏阶段的过滤规则是否不同？

**设计要点**:
- **以当前 `player_id` 为视角** - 移除该玩家不应该看到的信息
- **简化处理** - 主要考虑移除敏感信息，如目标数字、隐藏卡牌、其他玩家的私有信息等
- 状态过滤操作应该符合 `game_state.md` 中定义的游戏状态结构

**注意点**:
- 过滤逻辑应与 `game_state.md` 中的状态定义对应
- 考虑不同游戏阶段的过滤规则可能不同
- 过滤操作不应修改原始状态对象

**常见过滤策略（参考）**:

| 信息类型 | 过滤策略 | 示例 |
|----------|----------|------|
| 隐藏信息 | 完全移除 | 目标数字、隐藏卡牌 |
| 其他玩家私有信息 | 移除或脱敏 | 其他玩家的手牌、私有资源 |
| 当前玩家信息 | 完整保留 | 当前玩家的手牌、得分 |
| 公共信息 | 完整保留 | 游戏轮次、公共牌堆 |
| 敏感状态 | 部分隐藏 | 只显示范围而非具体值 |

**过滤实现建议**:
- 创建状态的深拷贝后再进行过滤
- 使用辅助函数封装常见过滤逻辑
- 考虑将过滤逻辑封装到独立的 `StateFilter` 类中（见第 1 节推荐设计）

---

### 8. 自然语言渲染设计

> **关联提示**: 渲染好的自然语言一般随着特定的客户端事件发送给用户代码，因此设计客户端事件与自然语言渲染时，需要综合考虑。

**需要明确的内容**:
- 需要定义哪些文本模板？
- 每个模板需要哪些格式化参数？
- 哪些客户端事件需要携带自然语言描述？

**文本模板设计（核心产出）**:

必须提供清晰的文本模板定义，包含以下信息：
- 模板名称
- 使用场景
- 文本模板内容（使用 `{param}` 标记参数）
- 格式化参数说明
- 对应客户端事件

**呈现形式**:
- 若模板简短且格式简单，可使用表格形式（见下方示例）
- **若模板过长或格式复杂，可直接作为文档正文的一部分**，使用段落、代码块等形式详细描述

**表格形式示例**（适用于简单模板）：

| 模板名称 | 使用场景 | 文本模板 | 格式化参数 | 对应客户端事件 |
|----------|----------|----------|------------|----------------|
| `game_start` | 游戏开始时 | 游戏开始！目标数字范围是 {min} 到 {max}。 | `min`: 最小值<br>`max`: 最大值 | `game_started` |
| `your_turn` | 轮到当前玩家时 | 轮到你了！当前范围：{current_min} - {current_max} | `current_min`: 当前最小值<br>`current_max`: 当前最大值 | `action_request` |
| `guess_result` | 猜测结果反馈 | 你猜了 {guess}，结果是 {result}！ | `guess`: 猜测的数字<br>`result`: 结果（太大/太小/正确） | `guess_made` |
| `game_over` | 游戏结束时 | 游戏结束！{winner} 获胜，答案是 {answer}。 | `winner`: 获胜者<br>`answer`: 正确答案 | `game_ended` |

**正文形式示例**（适用于复杂模板）：

```markdown
### 模板：game_state_update

**使用场景**: 每次状态更新时发送给玩家

**对应客户端事件**: `state_update`

**文本模板**:

```
🎮 游戏状态更新

当前回合: 第 {round} 轮
轮到玩家: {current_player}
你的位置: {player_position}

📊 你的手牌:
{player_hand}

🗺️ 地图状态:
{map_state}

⏱️ 剩余时间: {remaining_time} 秒
```

**格式化参数**:
- `round`: 当前回合数（整数）
- `current_player`: 当前行动玩家名称（字符串）
- `player_position`: 当前玩家位置（字符串，如 "A1"）
- `player_hand`: 玩家手牌列表（字符串，多行显示）
- `map_state`: 地图状态描述（字符串，多行显示）
- `remaining_time`: 剩余时间秒数（整数）
```

**设计要点**:
- **清晰明了**: AI 能够快速理解当前状态
- **完整信息**: 包含决策所需的所有信息
- **结构化**: 使用列表、段落等结构化格式
- **与客户端事件结合**: 确定哪些客户端事件需要携带渲染后的自然语言描述
- **参数化设计**: 使用占位符（如 `{param}`）使模板可复用

**注意点**:
- 避免输出过长的描述，保持简洁
- 关键信息应该突出显示
- 考虑使用表情符号增强可读性
- **综合考虑客户端事件设计**: 自然语言渲染通常作为客户端事件的数据字段发送给用户代码
- **模板与状态分离**: 文本模板应独立于具体状态值，通过参数注入动态内容

---

### 9. 客户端事件的状态驱动模式

> **核心原则**: 客户端事件应主要从 `on_state_update`（比对前后状态差异）产生，`on_game_event` 仅用于无法从状态推断的非状态事件（如聊天消息）。

**为什么采用状态驱动**:

当服务端采用**范式1（状态优先）**时，每次 `notify_state_changed()` 都会触发 `on_state_update`。通过比较前后状态，可以准确检测所有游戏变化（HP 变化、道具消耗、弹膛推进、回合切换等），从而确定应该发射哪些客户端事件。

**不推荐的做法** — 为每个 game_event 写独立 handler：

```
❌ on_game_event("shot_result") → emit client "shot_result"
   on_game_event("item_used") → emit client "item_used"
   on_game_event("sub_round_started") → emit client "sub_round_started"
   ... (8+ 个独立 handler)
```

**推荐的做法** — `on_state_update` 作为唯一入口，`on_game_event` 仅限于聊天：

```
✅ on_state_update(state) {
     view = generate_view(state)
     change_summary = diff(prev_view, view)
     turn_actions = infer_turn_actions(prev_view, view)
     emit("state_update", {phase, hp, items, chamber, ...})
     if phase_transition:
         emit("your_turn", {...}) 或 emit("action_request", {...})
   }

   on_game_event(type, data) {
     if type == "chat_broadcast": emit("chat_broadcast", ...)
     if type == "item_used": emit("item_used", {effect_message, ...})
   }
```

**实现要点**:
- 在 `on_state_update` 入口对比 `self._prev_view` 和当前 view
- `_build_change_summary(prev, curr)` — 纯函数，检测 HP 变化、道具增减、弹膛推进
- `_infer_turn_actions(prev, curr)` — 纯函数，从状态差异推断道具效果
- 阶段转换（phase transition）检测：`phase` 从 `shell_selection` → `playing` 时发射 `your_turn`

---

### 10. 动作校验完整性

> 当 Renderer 对客户端动作（如 `use_item`）进行前置校验时，**校验条件应镜像服务端的全部约束**，而非仅做基础检查。

**为什么需要镜像**:

服务端校验失败时通常是静默 `return`（不发送错误事件），客户端无法感知失败原因。将全部校验前移到 Renderer，可以：
1. 在失败时即时发送 `error` 事件并 re-emit `your_turn`，触发客户端重试
2. 提供明确的错误信息（如 "弹膛为空，无法使用啤酒"）
3. 避免无效网络往返

**可重试 vs 不可重试**:

| 校验失败原因 | 可重试 | 行为 |
|-------------|--------|------|
| 道具不在库存 | ✅ | error + re-emit `your_turn` |
| 条件不满足（如满血用烟） | ✅ | error + re-emit `your_turn` |
| 不在行动阶段 | ❌ | 仅 error |
| 不是你的回合 | ❌ | 仅 error |

---

### 11. 状态变更检测（State Diff）模式

> 对比前后两次 `on_state_update` 收到的状态，生成 `change_summary` 文本和 `turn_actions` 列表。

```python
def _build_change_summary(self, prev: dict, curr: dict) -> str:
    """纯函数 — 从状态差异构建人类可读的变更摘要"""
    parts = []
    if my_hp < prev_my_hp:
        parts.append(f"你受到 {prev_my_hp - my_hp} 点伤害")
    if my_hp > prev_my_hp:
        parts.append(f"你恢复了 {my_hp - prev_my_hp} 点生命")
    removed = prev_my_items - my_items
    if removed:
        parts.append(f"使用了 {', '.join(removed)}")
    if chamber.remaining < prev_chamber.remaining:
        parts.append(f"弹膛推进，剩余 {chamber.remaining} 发")
    return " | ".join(parts) if parts else "状态更新"
```

**设计原则**:
- 函数应为**纯函数** — 仅读取 prev/curr，不修改 `self` 状态
- `_turn_actions` 的填充应在独立的 `_infer_turn_actions()` 中完成
- 清空时机：`phase == "shell_selection"` 或对手回合

---

## 文档撰写建议

### 设计顺序建议
1. **先设计客户端事件**（第 2 节）- 这是 Renderer 与用户代码交互的基础
2. **然后设计类结构**（第 1 节）- 定义 Renderer 类的继承关系和属性
3. **再设计文本模板**（第 8 节）- 确定自然语言渲染的格式和参数
4. **最后设计方法实现**（第 3-7 节）- 逐个设计各个方法的处理逻辑

### 核心产出物
- **客户端事件表**: 定义所有客户端事件的名称、方向、数据格式和功能
- **文本模板定义**: 提供清晰的模板内容、参数说明和对应事件
- **事件处理表**: 说明服务端事件如何转换为客户端事件（或标注不转发）
- **动作处理表**: 说明客户端事件如何验证和转换为 game_event（或本地处理）

### 呈现形式选择
- **表格形式**: 适用于简单、条目化的内容（如客户端事件列表、简单文本模板）
- **正文形式**: 适用于复杂、多行格式的内容（如复杂文本模板、详细逻辑说明）

### 与前后文档衔接
- **客户端事件设计**必须与 `game_events.md` 中的事件定义对应（考虑转换关系）
- **文本模板参数**必须与 `game_state.md` 中的状态字段对应
- **状态过滤规则**必须与 `game_state.md` 中的状态结构一致
- **动作处理**必须与 `game_logic.md` 中的动作提取对应

### 实用性优先
- 设计应该便于代码实现
- 复杂逻辑应该拆分为内部方法
- 考虑异常情况和边界条件
- 文本模板应参数化，便于复用和维护

---

## 下一步

完成 Renderer 设计后，进入 [visualizer.md](./visualizer.md) 进行 Visualizer 设计。

---

**参考**: [RendererBase 源码](../../python-package/aiga-client/src/aiga_client/renderer/base.py)
