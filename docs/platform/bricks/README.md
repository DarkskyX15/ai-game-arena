# aiga-bricks

> AIGA 游戏模块开发工具包 - 定义游戏模块与后端之间的接口契约

---

## 模块简介

**aiga-bricks** 是 AIGA (AI Game Arena) 项目的基础共享包，定义了游戏模块和后端之间的接口契约。它提供了 `GameInterface` 抽象基类，所有游戏模块必须实现这个接口才能被后端正确加载和运行。

### 核心作用

- **接口契约**: 定义标准化的游戏模块接口
- **双向通信**: 支持游戏事件和系统事件的传递
- **状态管理**: 规范游戏状态的获取和同步机制
- **可插拔性**: 确保游戏模块可以独立开发和动态加载

### 项目地位

```
┌─────────────────────────────────────────────────────────┐
│                      AIGA 架构                           │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  ┌─────────────┐         ┌─────────────┐               │
│  │   游戏模块   │◄───────►│  aiga-bricks │               │
│  │  (Game Mod) │   实现   │  (接口契约)   │               │
│  └──────┬──────┘         └──────┬──────┘               │
│         │                       │                       │
│         │                       │                       │
│         └───────────────────────┘                       │
│                   │                                     │
│                   ▼                                     │
│         ┌─────────────────┐                            │
│         │     后端服务     │                            │
│         │  (GameSession)  │                            │
│         └─────────────────┘                            │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

---

## 核心功能

### 1. GameInterface 抽象基类

定义游戏模块必须实现的所有方法：

- `setup()` - 配置游戏参数
- `get_state()` - 获取游戏状态
- `on_game_event()` - 处理游戏事件
- `on_system_event()` - 处理系统事件
- `initialize()` - 初始化游戏
- `is_game_over()` - 检查游戏结束
- `is_full()` - 检查是否满员

### 2. 回调机制

支持三种回调函数的注入：

- `on_state_changed` - 状态变化时触发同步
- `send_game_event` - 发送游戏事件到玩家
- `on_remove_player` - 通知移除玩家

### 3. 系统事件支持

标准化系统事件类型：

- `add_player` - 添加玩家
- `start_game` - 开始游戏
- `force_stop` - 强制停止
- `kick_player` - 踢出玩家
- `update_config` - 更新配置

---

## 安装

```bash
pip install aiga-bricks
```

---

## 使用方式

### 游戏模块开发

游戏模块需要继承 `GameInterface` 并实现所有抽象方法：

```python
from aiga_bricks import GameInterface

class MyGame(GameInterface):
    def setup(self, config):
        # 配置游戏
        pass
    
    def get_state(self):
        # 返回游戏状态
        return {"score": 0}
    
    async def on_game_event(self, player_id, event_type, data):
        # 处理游戏事件
        pass
    
    async def on_system_event(self, event_type, data):
        # 处理系统事件
        return {"success": True, "message": "OK"}
    
    async def initialize(self):
        # 初始化游戏
        return True
    
    def is_game_over(self):
        # 检查游戏是否结束
        return False
    
    def is_full(self):
        # 检查是否满员
        return False
```

### 后端使用

后端通过 `GameInterface` 与游戏模块交互：

```python
from aiga_bricks import GameInterface

# 加载游戏模块并实例化
game = load_game_module(game_type)(game_id)

# 设置配置
game.setup(config)

# 注册回调
game.on_state_changed = on_state_changed_callback
game.send_game_event = send_game_event_method

# 初始化
game.initialize()

# 处理事件
game.on_game_event(player_id, event_type, data)
```

---

## 目录结构

```
docs/bricks/
├── README.md                 # 本文件 - 模块概览
├── files-overview.md         # 代码文件概览
├── important-systems.md      # 重要系统说明
├── WRITING_PLAN.md           # 文档编写计划
└── systems/
    └── game-interface.md     # GameInterface 详细文档
```

---

## 文档导航

| 文档 | 说明 |
|------|------|
| [files-overview.md](./files-overview.md) | 代码文件结构和功能说明 |
| [important-systems.md](./important-systems.md) | 重要系统列表和简介 |
| [systems/game-interface.md](./systems/game-interface.md) | GameInterface 接口详细文档 |

---

## 相关模块

| 模块 | 说明 |
|------|------|
| [aiga-client](../client/) | Python 客户端库 |
| [backend](../backend/) | 后端服务文档 |
| [shared](../shared/) | 共享规范和格式定义 |

---

*文档版本: 2026-04-15*
