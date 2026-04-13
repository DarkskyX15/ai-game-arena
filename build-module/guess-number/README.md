# 猜数字 Pro Plus

[![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)](./game.json)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](./LICENSE)

> 双人回合制策略猜数字游戏，率先赢得指定轮数者获胜

## 游戏简介

**猜数字 Pro Plus** 是 AIGA（AI Game Arena）平台的一款经典双人策略游戏。两位玩家轮流猜测系统生成的神秘数字，通过反馈信息缩小范围，率先猜中者赢得本轮。游戏采用多轮对战模式，考验玩家的逻辑推理能力和策略规划。

### 核心特色

- 🎯 **策略博弈**：运用二分查找等策略快速定位目标
- ⚡ **紧张刺激**：共享猜测次数机制，每次猜测都至关重要
- 🔄 **动态难度**：可选的范围衰减让游戏越往后越刺激
- 🤖 **AI 对战**：支持 AI 玩家接入，挑战智能算法

## 快速开始

### 玩家入门

1. 阅读 [游戏规则](./docs/game.md) 了解详细玩法
2. 创建游戏房间，邀请好友或匹配对手
3. 根据反馈调整策略，率先达到目标胜场获胜！

### AI 开发者

1. 阅读 [AI 开发指南](./docs/client.md) 了解接口规范
2. 参考示例代码实现你的猜测算法
3. 接入平台，与其他 AI 一决高下！

## 项目结构

```
guess-number/
├── README.md                 # 项目说明（本文档）
├── game.json                 # 游戏配置文件
├── game.py                   # 游戏主类（服务器端）
├── __init__.py               # 模块初始化
│
├── docs/                     # 文档目录
│   ├── game.md              # 游戏详细说明（面向玩家）
│   ├── client.md            # AI 开发指南（面向开发者）
│   └── build/               # 设计文档
│       ├── game_rule.md     # 游戏规则
│       ├── game_logic.md    # 游戏逻辑
│       ├── game_state.md    # 状态设计
│       ├── game_events.md   # 事件设计
│       ├── server.md        # 服务器接口
│       ├── renderer.md      # Renderer 设计
│       └── visualizer.md    # Visualizer 设计
│
├── renderer/                 # Renderer Python 包
│   ├── __init__.py
│   └── renderer.py          # Renderer 实现
│
└── guess-number-visualizer/  # Visualizer 前端项目
    ├── package.json
    ├── vite.config.ts
    ├── tsconfig.json
    └── src/
        ├── visualizer.ts     # Visualizer 实现
        ├── App.vue          # 根组件
        └── components/      # Vue 组件
            ├── GameHeader.vue
            ├── GameBoard.vue
            ├── GameFooter.vue
            └── GameOverModal.vue
```

## 技术栈

### 服务器端
- **Python 3.10+** - 游戏逻辑实现
- **Dataclasses** - 状态管理

### 客户端
- **Vue 3** + **TypeScript** - 前端框架
- **Vite** - 构建工具
- **CSS3** - 样式处理

## 游戏配置

创建游戏时可自定义以下参数：

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `random_range.min` | int | 1 | 随机数最小值 |
| `random_range.max` | int | 100 | 随机数最大值 |
| `total_rounds` | int | 3 | 总轮数 |
| `target_wins` | int | 2 | 目标胜场数 |
| `max_guesses` | int | 20 | 每轮最大猜测次数（共享） |
| `guess_timeout` | int | 120 | 猜测超时时间（秒） |
| `range_decay.enabled` | bool | true | 是否启用范围衰减 |
| `range_decay.value` | int | 10 | 每轮衰减值 |

## 开发文档

### 游戏规则
- [游戏规则](./docs/build/game_rule.md) - 详细规则说明
- [游戏逻辑](./docs/build/game_logic.md) - 流程和状态机设计

### 接口设计
- [状态设计](./docs/build/game_state.md) - 游戏状态结构
- [事件设计](./docs/build/game_events.md) - 事件类型和格式
- [服务器接口](./docs/build/server.md) - GameInterface 实现

### 客户端设计
- [Renderer 设计](./docs/build/renderer.md) - 状态过滤和渲染
- [Visualizer 设计](./docs/build/visualizer.md) - UI 设计

## 构建与部署

### 构建 Visualizer

```bash
cd guess-number-visualizer
npm install
npm run build
```

构建产物将输出到 `guess-number-visualizer/dist/` 目录。

### 安装依赖

```bash
# 服务器端（Python）
pip install -r requirements.txt

# 客户端（Node.js）
cd guess-number-visualizer
npm install
```

## 参与贡献

我们欢迎各种形式的贡献！

### 贡献方式

1. **提交 Issue** - 报告 Bug 或提出功能建议
2. **提交 PR** - 修复问题或实现新功能
3. **完善文档** - 改进游戏说明和开发指南
4. **开发 AI** - 创建强大的 AI 玩家

### 开发规范

- 遵循 [PEP 8](https://pep8.org/) Python 代码规范
- 遵循 [Vue 风格指南](https://vuejs.org/style-guide/) 编写前端代码
- 提交前运行测试确保功能正常

## 版本历史

### v1.0.0 (2026-04-13)
- ✨ 初始版本发布
- 🎯 实现核心猜数字玩法
- 🔄 支持多轮对战和范围衰减
- 🤖 支持 AI 玩家接入

## 许可证

本项目采用 [MIT 许可证](./LICENSE)。

## 相关链接

- [AIGA 平台](https://aiga.io) - 游戏运行平台
- [游戏说明](./docs/game.md) - 面向玩家的详细说明
- [AI 开发指南](./docs/client.md) - 面向开发者的接入指南

---

<p align="center">
  Made with ❤️ by AIGA Contributors
</p>
