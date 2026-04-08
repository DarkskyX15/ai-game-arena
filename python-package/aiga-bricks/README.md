# AIGA Bricks

AIGA (AI Game Arena) 游戏模块开发工具包。

## 简介

`aiga-bricks` 是一个 Python 包，用于为 AIGA 游戏模块的开发与后端共享核心类和接口。

## 安装

```bash
pip install aiga-bricks
```

## 开发模式安装

```bash
cd python-package/aiga-bricks
pip install -e .
```

## 使用

```python
from aiga_bricks import GameInterface

class MyGame(GameInterface):
    def setup(self, config):
        # 设置游戏配置
        pass
    
    def get_state(self):
        # 返回游戏状态
        pass
    
    # ... 实现其他抽象方法
```

## 核心组件

### GameInterface

游戏模块必须实现的抽象基类，定义了游戏与后端框架交互的标准接口。

主要方法：
- `setup(config)`: 设置游戏配置
- `get_state()`: 获取游戏状态
- `on_game_event(player_id, event_type, data)`: 处理游戏事件
- `on_system_event(event_type, data)`: 处理系统事件
- `add_player(player_id, user_id, nickname)`: 添加玩家
- `remove_player(player_id)`: 移除玩家
- `initialize()`: 初始化游戏
- `is_game_over()`: 检查游戏是否结束
- `is_full()`: 检查游戏是否满员

辅助方法：
- `notify_state_changed(is_full=False)`: 通知状态变化
- `emit_game_event(player_id, event_type, data)`: 发送游戏事件

## 许可证

MIT License
