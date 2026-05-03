# 快速开始

> 5 分钟创建你的第一个 AIGA 游戏模块。

---

## 第一步：安装 aiga-bricks

```bash
pip install aiga-bricks
```

如果你从源码开发，需要从本地安装：

```bash
cd python-package/aiga-bricks
pip install -e .
```

---

## 第二步：创建游戏模块脚手架

```bash
aiga create-module my-game
```

这会生成如下目录结构：

```
my-game/
├── game.json              # 游戏配置（需要你填写）
├── server.py              # 游戏逻辑（需要你实现）
├── __init__.py
├── renderer/
│   ├── __init__.py
│   └── renderer.py        # 状态渲染（需要你实现）
└── my-game-visualizer/    # 前端可视化（可选）
    ├── src/
    ├── package.json
    └── ...
```

---

## 第三步：实现游戏逻辑

打开 `server.py`，继承 `GameInterface` 并实现核心方法：

```python
from aiga_bricks import GameInterface

class MyGame(GameInterface):
    def setup(self, config):
        """设置配置，返回 None 表示成功"""
        self.max_players = config.get("max_players", 2)
        self.players = []

    def get_state(self):
        """返回当前游戏状态"""
        return {
            "players": self.players,
            "status": "waiting"
        }

    async def on_game_event(self, player_id, event_type, data):
        """处理玩家的游戏事件"""
        if event_type == "join":
            self.players.append(player_id)
            await self.notify_state_changed(is_full=True)

    async def on_system_event(self, event_type, data):
        """处理系统事件（start_game、add_player 等）"""
        if event_type == "start_game":
            return {"success": True, "message": "游戏开始"}
        return {"success": True}

    async def initialize(self):
        """初始化游戏"""
        return True

    def is_game_over(self):
        return False

    def is_full(self):
        return len(self.players) >= self.max_players
```

---

## 第四步：实现 Renderer

打开 `renderer/renderer.py`，继承 `RendererBase`：

```python
from aiga_bricks import RendererBase

class MyGameRenderer(RendererBase):
    async def on_game_event(self, event_type, data):
        """将服务器事件转换为客户端可理解的事件"""
        if event_type == "round_start":
            await self.emit_client_event("your_turn", data)

    async def on_state_update(self, is_full, state, version):
        """状态更新时触发"""
        text = self._render_natural_language()
        await self.emit_client_event("state_summary", {"text": text})

    async def handle_client_event(self, event_type, data):
        """预处理客户端事件，验证后转发到服务器"""
        await self.send_game_event(event_type, data)

    def get_filtered_state(self):
        """返回针对当前玩家的过滤状态"""
        return self.state  # 简单返回全量状态

    def _render_natural_language(self):
        """将状态渲染为自然语言"""
        state = self.state
        return f"当前有 {len(state.get('players', []))} 名玩家"
```

---

## 第五步：测试运行

```bash
# 在游戏模块目录下启动开发服务器
aiga run .
```

开发服务器会在 `http://localhost:8715` 启动一个调试界面，你可以：
- 添加 AI 玩家（自动连接）
- 手动输入游戏事件
- 实时查看状态变化
- 查看 Renderer 输出的自然语言

---

## 接下来

- 系统学习游戏模块开发方法论 → [Cookbook](cookbook/README.md)
- 了解完整接口规范 → [API 参考](api/game-interface.md)
- 参考猜数字完整实现 → [猜数字示例](examples/guess-number.md)
