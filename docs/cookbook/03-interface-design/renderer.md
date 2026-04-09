# Renderer 设计指南

> **阶段**: 3.2 接口设计  
> **目标**: 设计 Python Renderer，负责状态过滤和自然语言渲染

---

## 概述

Renderer 是 AIGA 客户端的核心组件，负责：
1. **状态过滤**: 移除敏感信息，生成玩家特定的状态视图
2. **自然语言渲染**: 将游戏状态转换为 AI 可理解的文本描述
3. **事件处理**: 处理服务端游戏事件并转换为客户端事件
4. **动作验证**: 预处理 AI 发送的动作

---

## RendererBase 接口详解

### 接口源码

[base.py](../../python-package/aiga-client/src/aiga_client/renderer/base.py)

```python
class RendererBase(ABC):
    """渲染器基类 - 所有游戏特定的 Renderer 都需要继承此类"""
    
    def __init__(self, core: "AgentClientCore"):
        self._core = core
        self._emit_client_event: Optional[Callable] = None
        self._send_game_event: Optional[Callable] = None
```

---

## 必须实现的方法

### 1. on_state_update(is_full, state, version)

**源码**: [base.py#L82-L94](../../python-package/aiga-client/src/aiga_client/renderer/base.py#L82-L94)

```python
@abstractmethod
async def on_state_update(self, is_full: bool, state: Dict[str, Any], version: int) -> None:
    """
    处理状态更新
    
    由 Core 在接收到 WS state_full/state_delta 消息后调用
    
    Args:
        is_full: 是否为全量状态更新
        state: 当前游戏状态（完整状态，包含敏感信息）
        version: 状态版本号
    """
    pass
```

**设计要点**:
- 过滤状态，移除敏感信息
- 生成自然语言描述
- 向客户端总线发布事件

**标准实现模式**:
```python
async def on_state_update(self, is_full: bool, state: Dict[str, Any], version: int) -> None:
    # 1. 过滤状态
    filtered = self._filter_state(state)
    
    # 2. 生成自然语言描述
    description = self._render_state_to_text(filtered)
    
    # 3. 发送状态更新事件
    await self.emit_client_event("state_update", {
        "description": description,
        "state": filtered,
        "is_full": is_full,
        "version": version
    })
    
    # 4. 检查是否需要动作
    if self._is_action_required(filtered):
        await self.emit_client_event("action_request", {
            "action_type": "...",
            "description": "..."
        })
```

---

### 2. on_game_event(event_type, data)

**源码**: [base.py#L96-L108](../../python-package/aiga-client/src/aiga_client/renderer/base.py#L96-L108)

```python
@abstractmethod
async def on_game_event(self, event_type: str, data: Dict[str, Any]) -> None:
    """
    处理服务端发送的 game_event
    
    由 Core 在接收到 WS game_event 消息后调用
    
    Args:
        event_type: 事件类型
        data: 事件数据
    """
    pass
```

**设计要点**:
- 使用事件分发模式
- 将服务端事件转换为客户端事件
- 处理游戏特定的事件逻辑

**标准实现模式**:
```python
async def on_game_event(self, event_type: str, data: Dict[str, Any]) -> None:
    handlers = {
        "game_started": self._handle_game_started,
        "round_started": self._handle_round_started,
        "guess_result": self._handle_guess_result,
        "round_end": self._handle_round_end,
        "game_end": self._handle_game_end,
    }
    
    handler = handlers.get(event_type)
    if handler:
        await handler(data)
    else:
        # 未知事件直接转发
        await self.emit_client_event(event_type, {"raw_data": data})
```

---

### 3. handle_client_event(event_type, data)

**源码**: [base.py#L110-L136](../../python-package/aiga-client/src/aiga_client/renderer/base.py#L110-L136)

```python
@abstractmethod
async def handle_client_event(self, event_type: str, data: Dict[str, Any]) -> None:
    """
    预处理用户程序发送的事件
    
    决定是否调用 _send_game_event 发送到服务器
    
    Args:
        event_type: 事件类型
        data: 事件数据
    """
    pass
```

**设计要点**:
- 验证动作合法性
- 预处理动作数据
- 决定是否发送到服务器
- 发送错误通知（如果验证失败）

**标准实现模式**:
```python
async def handle_client_event(self, event_type: str, data: Dict[str, Any]) -> None:
    if event_type == "guess":
        await self._handle_guess_action(data)
    elif event_type == "surrender":
        await self._handle_surrender_action(data)
    else:
        await self.emit_client_event("error", {
            "description": f"❌ 错误：未知事件类型 '{event_type}'",
            "reason": f"未知事件类型: {event_type}"
        })

async def _handle_guess_action(self, data: Dict[str, Any]) -> None:
    number = data.get("number")
    
    # 验证数字范围
    if not self._is_valid_number(number):
        await self.emit_client_event("error", {
            "description": f"❌ 无效的数字: {number}",
            "reason": "数字不在有效范围内"
        })
        return
    
    # 发送到服务器
    await self.send_game_event("guess", {"number": number})
```

---

## 可选重写的方法

### initialize()

**源码**: [base.py#L54-L63](../../python-package/aiga-client/src/aiga_client/renderer/base.py#L54-L63)

```python
async def initialize(self) -> None:
    """
    初始化渲染器
    
    子类可以重写此方法，准备处理游戏事件
    注意：此时服务器总线处理函数已注入
    """
    pass
```

**使用场景**:
- 初始化渲染器状态
- 发送初始化完成事件

**示例**:
```python
async def initialize(self) -> None:
    self._my_player_id = self.player_id
    self._my_nickname = self._get_my_nickname()
    self._guess_history = []
    
    await self.emit_client_event("initialized", {
        "message": "渲染器已初始化",
        "player_id": self._my_player_id,
        "nickname": self._my_nickname
    })
```

---

### cleanup()

**源码**: [base.py#L65-L72](../../python-package/aiga-client/src/aiga_client/renderer/base.py#L65-L72)

```python
async def cleanup(self) -> None:
    """
    清理资源
    
    子类可以重写此方法，清理资源
    """
    logger.debug(f"Cleaned up {type(self).__name__}")
```

**使用场景**:
- 清理临时数据
- 释放资源

---

## 辅助方法

### emit_client_event(event_type, data)

**源码**: [base.py#L138-L154](../../python-package/aiga-client/src/aiga_client/renderer/base.py#L138-L154)

```python
async def emit_client_event(self, event_type: str, data: Dict[str, Any]) -> None:
    """
    向客户端总线发布事件
    
    供子类调用，通知用户程序游戏状态变化
    
    Args:
        event_type: 事件类型
        data: 事件数据
    """
    if self._emit_client_event is None:
        raise RuntimeError("emit_client_event not injected")
    await self._emit_client_event(event_type, data)
```

**常用客户端事件**:

| 事件 | 说明 | 数据 |
|------|------|------|
| `initialized` | 渲染器初始化完成 | player_id, nickname |
| `state_update` | 状态更新 | description, state, version |
| `action_request` | 请求动作 | action_type, description |
| `error` | 错误通知 | description, reason |

---

### send_game_event(event_type, data)

**源码**: [base.py#L156-L172](../../python-package/aiga-client/src/aiga_client/renderer/base.py#L156-L172)

```python
async def send_game_event(self, event_type: str, data: Dict[str, Any]) -> None:
    """
    向服务器发送 game_event
    
    供子类调用，发送游戏事件到服务器
    
    Args:
        event_type: 事件类型
        data: 事件数据
    """
    if self._send_game_event is None:
        raise RuntimeError("send_game_event not injected")
    await self._send_game_event(event_type, data)
```

---

## 属性访问

Renderer 可以通过以下属性访问 Core 的信息：

| 属性 | 类型 | 说明 |
|------|------|------|
| `core` | AgentClientCore | Core 实例 |
| `state` | Dict[str, Any] | 当前游戏状态 |
| `player_id` | str | 当前玩家 ID |
| `game_type` | str | 游戏类型 |

---

## 状态过滤设计

### 过滤原则

1. **移除敏感信息**: 如目标数字、隐藏卡牌等
2. **添加玩家特定信息**: 如 is_my_turn
3. **保持结构一致**: 过滤后的状态结构应与完整状态一致

### 过滤示例

```python
def _filter_state(self, state: Dict[str, Any]) -> Dict[str, Any]:
    """过滤状态，移除敏感信息"""
    import copy
    filtered = copy.deepcopy(state)
    
    # 移除敏感信息
    if "round_state" in filtered:
        round_state = filtered["round_state"]
        if "target_number" in round_state:
            del round_state["target_number"]
    
    # 添加玩家特定信息
    if "round_state" in filtered and "players" in filtered:
        round_state = filtered["round_state"]
        current_idx = round_state.get("current_player_idx", 0)
        players = filtered["players"]
        
        if current_idx < len(players):
            current_player = players[current_idx]
            round_state["is_my_turn"] = (current_player["id"] == self.player_id)
    
    return filtered
```

---

## 自然语言渲染设计

### 渲染原则

1. **清晰明了**: AI 能够快速理解当前状态
2. **完整信息**: 包含决策所需的所有信息
3. **结构化**: 使用列表、段落等结构化格式

### 渲染示例

```python
def _render_state_to_text(self, state: Dict[str, Any]) -> str:
    """将状态渲染为自然语言"""
    lines = []
    
    # 游戏状态
    status = state.get("status", "UNKNOWN")
    lines.append(f"游戏状态: {status}")
    
    # 玩家信息
    players = state.get("players", [])
    lines.append(f"\n玩家:")
    for p in players:
        lines.append(f"  - {p['nickname']}: {p['wins']} 胜")
    
    # 回合信息
    round_state = state.get("round_state")
    if round_state:
        lines.append(f"\n当前回合:")
        lines.append(f"  范围: {round_state['current_range']['min']} ~ {round_state['current_range']['max']}")
        lines.append(f"  剩余次数: {round_state['guesses_remaining']}")
        
        if round_state.get("is_my_turn"):
            lines.append(f"\n🎯 轮到你了！请输入你的猜测")
        else:
            current = round_state.get("current_player_nickname", "未知")
            lines.append(f"\n等待 {current} 的猜测...")
    
    return "\n".join(lines)
```

---

## 文档结构模板

```markdown
# {游戏名称} Renderer 设计

## 1. 类定义

```python
class {GameName}Renderer(RendererBase):
    def __init__(self, core: Any) -> None:
        super().__init__(core)
        # 初始化属性
```

## 2. 方法实现

### 2.1 initialize()
**职责**: {说明}
**实现逻辑**:
1. {步骤1}
2. {步骤2}

### 2.2 on_state_update(is_full, state, version)
**职责**: {说明}
**处理流程**:
1. 调用 _filter_state 过滤状态
2. 调用 _render_state_to_text 生成描述
3. 发送 state_update 事件
4. 检查是否需要请求动作

### 2.3 on_game_event(event_type, data)
**职责**: {说明}
**事件处理表**:

| 事件类型 | 处理方法 | 说明 |
|----------|----------|------|
| {event} | {handler} | {说明} |

### 2.4 handle_client_event(event_type, data)
**职责**: {说明}
**动作处理表**:

| 动作类型 | 处理方法 | 验证逻辑 |
|----------|----------|----------|
| {action} | {handler} | {验证} |

## 3. 内部方法

### 3.1 _filter_state(state)
**职责**: 过滤状态，移除敏感信息
**过滤规则**:
- 移除: {字段}
- 添加: {字段}

### 3.2 _render_state_to_text(state)
**职责**: 将状态渲染为自然语言
**渲染格式**: {格式说明}

### 3.3 _is_action_required(state)
**职责**: 检查是否需要请求动作
**判断逻辑**: {逻辑}
```

---

## 参考实现

### 猜数字 Renderer 实现

完整源码: [guess_number/files/renderer.py](../../game-modules/guess_number/files/renderer.py)

---

## 下一步

完成 Renderer 设计后，进入 [visualizer.md](./visualizer.md) 进行 Visualizer 设计。

---

**参考**: [RendererBase 源码](../../python-package/aiga-client/src/aiga_client/renderer/base.py)
