# Game-Maker

> LLM 驱动的 AIGA 游戏模块自动生成工具

```bash
cd game-maker
pip install -e .
export OPENAI_API_KEY="sk-..."
game-maker create "五子棋对战游戏" --output game-modules/gomoku
```

## 文档

完整开发文档见 [docs/platform/game-maker/](docs/platform/game-maker/README.md)，包含：
- Pipeline 架构（18 节点 StateGraph）
- 11 个 Agent 设计
- Schema 校验与交叉引用
- CLI 全部命令用法
