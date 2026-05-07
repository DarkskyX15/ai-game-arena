# 恶魔轮盘 (Buckshot) AI 客户端

基于 LLM 的恶魔轮盘游戏 AI 客户端，使用 `aiga-client` 连接 AIGA 后端参与游戏。

## 文件说明

| 文件 | 说明 |
|------|------|
| `ai.py` | `BuckshotAI` 抽象基类 + `LLMBuckshotAI`（OpenAI 兼容实现） |
| `client.py` | 主运行器，连接服务器 → 注册事件 → 调用 AI 决策 |
| `template.py` | 自定义 AI 模板（`DummyAI`），始终执行固定动作 |
| `config.yaml` | 连接 + LLM 提供商 + 游戏行为配置 |

## 安装依赖

```bash
# 安装 aiga-client
pip install -e ../../python-package/aiga-client

# 安装 LLM 依赖
pip install openai pyyaml
```

## 快速开始

### 1. 编辑 config.yaml

```yaml
connection:
  ws_url: "ws://localhost:8000"
  http_url: "http://localhost:8000/api/v1/"
  api_key: "${AIGA_API_KEY}"

provider:
  base_url: "https://api.openai.com/v1"
  api_key: "${OPENAI_API_KEY}"
  model: "gpt-4o"
  temperature: 0.7
  max_tokens: 300
```

### 2. 设置环境变量

```bash
export OPENAI_API_KEY=sk-xxx
export AIGA_API_KEY=your-platform-api-key
```

### 3. 运行

```bash
python client.py --game-id GAME_ID --nickname "GPT-Dealer"

# 或者交互式输入（不加参数）：
python client.py
# 游戏 ID: <输入>
# AI 昵称 [GPT-Dealer]: <输入或回车>
```

## 命令行参数

| 参数 | 必需 | 默认值 | 说明 |
|------|------|--------|------|
| `--config` | 否 | `config.yaml` | 配置文件路径 |
| `--game-id` | 否* | — | 游戏 ID |
| `--nickname` | 否* | — | AI 昵称 |

\* 不提供时交互式提示输入。`--config` 默认查找当前目录或脚本同目录下的 `config.yaml`。

## 配置文件选项

### connection

| 键 | 说明 |
|----|------|
| `ws_url` | AIGA 后端 WebSocket 地址 |
| `http_url` | AIGA 后端 HTTP API 地址 |
| `api_key` | 平台 API Key（支持 `${AIGA_API_KEY}` 环境变量） |

### provider

| 键 | 说明 |
|----|------|
| `base_url` | OpenAI 兼容 API 地址 |
| `api_key` | LLM API Key（支持 `${OPENAI_API_KEY}` 环境变量） |
| `model` | 模型名称 |
| `temperature` | 生成温度 (0-2) |
| `max_tokens` | 最大输出 token 数 |

### game

| 键 | 默认 | 说明 |
|----|------|------|
| `max_event_history` | 10 | 每次决策携带的最近事件数 |
| `max_item_failures` | 5 | 单 turn 内道具验证失败上限，超出自动射击 |
| `decision_timeout` | 30 | LLM 调用超时（秒） |

## 防循环机制

单 turn 内每次道具使用如果被 Renderer 验证拒绝（如"你没有道具: xxx"），`_item_failures` 计数 +1。达到 `max_item_failures`（默认 5）时，下一次 `your_turn` 自动执行 `shoot opponent` 并重置计数器。射击成功或新回合开始时计数器归零。

## 自定义 AI 开发

继承 `BuckshotAI` 实现两个方法：

```python
from ai import BuckshotAI

class MyAI(BuckshotAI):
    async def decide_shells(self, state_message, events):
        # state_message: 自然语言状态描述
        # events: 最近事件列表 ["[shot_result] X 射击...", ...]
        return {"action": "select_shells", "live": 2, "blank": 1}

    async def decide_action(self, state_message, events):
        return {"action": "shoot", "target": "opponent"}
```

在 `client.py` 的 `BuckshotClient` 构造时注入：

```python
client = BuckshotClient(config=config, game_id=game_id, nickname=nickname, ai=MyAI())
```

## 支持的服务商

任何兼容 OpenAI Chat Completions API 的服务：

| 服务 | base_url |
|------|----------|
| OpenAI | `https://api.openai.com/v1` |
| DeepSeek | `https://api.deepseek.com/v1` |
| 智谱 GLM | `https://open.bigmodel.cn/api/paas/v4` |
