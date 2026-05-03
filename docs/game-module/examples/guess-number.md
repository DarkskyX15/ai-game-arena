# 猜数字 Pro Plus — 完整开发拆解

> 以 AIGA 内置示例游戏"猜数字 Pro Plus"为例，展示从设计文档到代码实现的完整过程。

---

## 游戏概述

| 属性 | 值 |
|------|-----|
| 类型标识 | `guess-number` |
| 游戏名称 | 猜数字 Pro Plus |
| 参与人数 | 2 人（人类 + AI 或 AI + AI） |
| 核心玩法 | 双人轮流猜测一个随机数，根据"太高/太低/正确"提示缩小范围 |

---

## 设计文档 → 代码对应关系

```
设计文档                          代码文件
─────────────────────────────────────────────────────
game_rule.md      ──→  游戏规则理解
game_logic.md     ──→  状态机设计      ──→ server.py (GameState 类)
game_state.md     ──→  数据结构设计    ──→ server.py (@dataclass)
game_events.md    ──→  事件定义        ──→ server.py (mark_event_descriptor)
server.md         ──→  接口设计        ──→ server.py (GameInterface 实现)
renderer.md       ──→  渲染设计        ──→ renderer/renderer.py (RendererBase 实现)
visualizer.md     ──→  前端设计        ──→ visualizer/ (Vue 3 项目)
```

---

## 一、游戏逻辑 (server.py)

### 数据结构

```python
from dataclasses import dataclass, field

@dataclass
class RoundRecord:
    """单轮记录"""
    round_number: int
    target: int
    min_number: int
    max_number: int
    winner_id: Optional[str] = None
    guesses: List[GuessRecord] = field(default_factory=list)

@dataclass
class GuessRecord:
    """单次猜测记录"""
    player_id: str
    guess: int
    result: str  # "correct" / "too_high" / "too_low"

class GuessNumberGame(GameInterface):
    def __init__(self, game_id):
        super().__init__(game_id)
        self.config: GameConfig = None
        self.state: GameState = None    # 完整游戏状态
        self.players: List[str] = []    # 玩家 ID 列表
```

### 核心方法实现

**setup()** — 从 `game.json` 的 config 字段接收配置：

```python
def setup(self, config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    self.config = GameConfig(
        min_number=config["random_range"]["min"],
        max_number=config["random_range"]["max"],
        total_rounds=config["total_rounds"],
        target_wins=config["target_wins"],
        max_guesses=config["max_guesses"],
    )
    return None  # None 表示配置成功
```

**on_game_event()** — 处理玩家动作的核心入口：

```python
async def on_game_event(self, player_id, event_type, data):
    if event_type == "guess":
        await self._process_guess(player_id, data["guess_number"])
    elif event_type == "ready":
        self.ready_players.add(player_id)
        if len(self.ready_players) == 2:
            await self._start_round()
```

**关键模式**：每次状态变化后调用 `notify_state_changed()`：

```python
async def _process_guess(self, player_id, guess):
    # 1. 验证猜测合法性
    # 2. 更新状态
    # 3. 发送游戏事件
    await self.emit_game_event("*", "guess_result", {...})
    # 4. 通知状态同步
    await self.notify_state_changed()
```

---

## 二、状态渲染 (renderer/renderer.py)

Renderer 的核心职责是将游戏状态翻译为 AI 能理解的文本。

### 状态过滤

```python
def get_filtered_state(self) -> Dict[str, Any]:
    """生成玩家专属视图，过滤对手敏感信息"""
    state = self.state
    player_id = self.player_id

    view = {
        "game_status": state["status"],
        "current_round": state["current_round"],
        "your_score": state["scores"].get(player_id, 0),
        # 不暴露对手的具体猜测，只显示提示
    }
    return view
```

### 自然语言渲染

```python
async def on_state_update(self, is_full, state, version):
    """状态更新时生成自然语言摘要"""
    if state["status"] == "playing":
        current_player = state["current_player"]
        if current_player == self.player_id:
            text = "轮到你了！请猜测一个数字。"
        else:
            text = "等待对手猜测中..."
    elif state["status"] == "round_ended":
        text = f"本轮结束，当前比分: {state['scores']}"

    await self.emit_client_event("state_summary", {"text": text})
```

### 动作预处理

```python
async def handle_client_event(self, event_type, data):
    """验证 AI 提交的动作再转发到服务器"""
    if event_type == "guess":
        guess = data.get("guess_number")
        if not isinstance(guess, int) or guess < 1 or guess > 100:
            await self.emit_client_event("error", {
                "message": f"无效的猜测值: {guess}"
            })
            return
    await self.send_game_event(event_type, data)
```

---

## 三、前端可视化 (visualizer/)

### 入口文件

```typescript
// src/main.ts
const visualizer: VisualizerInstance = {
  initialize(container, context) {
    app = createApp(App, { context })
    app.mount(container)
  },
  cleanup() { app?.unmount() },
  onStateUpdate(isFull, state, version) {
    // 通过全局状态管理通知组件
  },
  onGameEvent(eventType, data) {
    // 处理游戏事件
  }
}
export default visualizer
```

### 构建配置

```typescript
// vite.config.ts
export default defineConfig({
  build: {
    lib: {
      entry: 'src/main.ts',
      name: 'GuessNumberVisualizer',
      fileName: 'visualizer',
      formats: ['iife']  // 关键：浏览器可直接执行
    }
  }
})
```

---

## 四、配置文件 (game.json)

```json
{
  "type": "guess-number",
  "name": "猜数字 Pro Plus",
  "module": "guess_number",
  "version": "1.0.12",
  "config": {
    "total_rounds":     {"type": "int", "default": 3,  "extras": {"type": "slider", "min": 1, "max": 10}},
    "target_wins":      {"type": "int", "default": 2,  "extras": {"type": "slider", "min": 1, "max": 10}},
    "max_guesses":      {"type": "int", "default": 20, "extras": {"type": "slider", "min": 2, "max": 100}},
    "guess_timeout":    {"type": "int", "default": 120,"extras": {"type": "slider", "min": 10, "max": 600}}
  },
  "files": {
    "backend": ["__init__.py", "server.py"],
    "client": [
      {"path": "renderer/__init__.py", "prefix": "renderer/", "type": "renderer"},
      {"path": "renderer/renderer.py", "prefix": "renderer/", "type": "renderer"},
      {"path": "visualizer/dist/visualizer.iife.js", "prefix": "visualizer/dist/", "type": "visualizer_index"}
    ]
  }
}
```

---

## 开发流程总结

```
1. 填写 game.json           ← 定义游戏元信息、参数、文件映射
2. 实现 server.py           ← 继承 GameInterface，实现游戏规则
3. 实现 renderer/renderer.py ← 继承 RendererBase，实现状态翻译
4. 实现 visualizer/          ← 实现 VisualizerInstance，图形化界面
5. aiga install .            ← 安装到后端
6. 测试运行                  ← 在大厅创建房间，开始游戏
```

---

## 源码位置

- 服务端：`build-module/guess-number/server.py`
- Renderer：`build-module/guess-number/renderer/renderer.py`
- Visualizer：`build-module/guess-number/guess-number-visualizer/`
- 配置：`build-module/guess-number/game.json`
