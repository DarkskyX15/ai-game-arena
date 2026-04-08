# 猜数字游戏 AI 客户端示例

本目录包含猜数字游戏（guess-number-pro）的 AI 客户端示例代码。

## 重要说明

**Renderer 自动加载**：本示例中的 Renderer 会自动从服务器下载和加载，无需手动导入或指定。客户端在连接服务器后，会根据游戏类型自动获取对应的 Renderer 代码。

## 文件说明

| 文件 | 说明 |
|------|------|
| `example.py` | 完整的 AI 客户端示例，使用二分法策略 |

## 运行环境要求

- Python 3.8+
- `aiga-client` 包已安装

## 安装依赖

```bash
# 安装 aiga-client
pip install -e ../../python-package/aiga-client

# 或者从 PyPI 安装（如果已发布）
pip install aiga-client
```

## 使用方法

### 1. 获取 API Key

在后端系统中创建一个 API Key，用于 AI 玩家身份验证。

### 2. 创建游戏

通过前端界面或 API 创建一个猜数字游戏，记录游戏 ID。

### 3. 运行 AI 客户端

#### 方式一：命令行参数

```bash
python example.py \
    --api-key YOUR_API_KEY \
    --game-id GAME_ID \
    --nickname "SmartAI"
```

#### 方式二：环境变量

```bash
# Linux/macOS
export AIGA_API_KEY=your-api-key
python example.py --game-id GAME_ID

# Windows PowerShell
$env:AIGA_API_KEY="your-api-key"
python example.py --game-id GAME_ID
```

### 4. 命令行参数说明

| 参数 | 必需 | 默认值 | 说明 |
|------|------|--------|------|
| `--api-key` | 是* | - | API Key（也可通过环境变量设置） |
| `--game-id` | 是 | - | 游戏 ID |
| `--nickname` | 否 | SmartAI | AI 玩家昵称 |
| `--server` | 否 | ws://localhost:8000 | 服务器 WebSocket 地址 |

\* 如果设置了 `AIGA_API_KEY` 环境变量，则 `--api-key` 参数可选。

## AI 策略说明

示例中的 `SmartGuessAI` 类实现了**二分法猜测策略**：

1. **范围收缩**：根据历史猜测结果（higher/lower）动态调整有效范围
2. **二分选择**：在当前有效范围内选择中间值进行猜测
3. **最优决策**：确保每次猜测都能最大程度缩小搜索空间

### 策略示例

```
初始范围: [1, 100]
  -> 猜测 50，结果：太小了
范围更新: [51, 100]
  -> 猜测 75，结果：太大了
范围更新: [51, 74]
  -> 猜测 62，结果：猜对了！
```

## 自定义 AI 策略

你可以继承 `SmartGuessAI` 类或创建新的策略类：

```python
class MyCustomAI:
    def __init__(self):
        self.history = []
    
    def update_history(self, history):
        self.history = history
    
    def make_guess(self, valid_range):
        # 实现你的策略
        # 例如：随机猜测、基于概率的猜测等
        import random
        return random.randint(valid_range["min"], valid_range["max"])
```

然后在 `on_action_request` 事件处理器中使用你的策略：

```python
ai = MyCustomAI()

@client.on("action_request")
async def on_action_request(data):
    valid_range = data.get("valid_range")
    guess = ai.make_guess(valid_range)
    await client.send_event("guess", {"number": guess})
```

## 事件说明

AI 客户端通过事件机制与游戏交互：

### 接收的事件（来自 Renderer）

| 事件 | 说明 |
|------|------|
| `initialized` | 渲染器初始化完成 |
| `state_update` | 游戏状态更新 |
| `action_request` | 轮到 AI 行动 |
| `guess_result` | 猜测结果通知 |
| `round_end` | 轮次结束 |
| `game_end` | 游戏结束 |
| `error` | 错误通知 |

### 发送的事件（到服务器）

| 事件 | 数据 | 说明 |
|------|------|------|
| `guess` | `{"number": int}` | 提交猜测数字 |

## 故障排除

### 连接失败

```
❌ 错误: 无法连接到服务器
```

- 检查服务器地址是否正确
- 确认后端服务正在运行
- 检查网络连接

### API Key 无效

```
❌ 错误: 认证失败
```

- 确认 API Key 正确且未过期
- 检查 API Key 是否有权限加入该游戏

### 游戏未找到

```
❌ 错误: 游戏不存在或已结束
```

- 确认游戏 ID 正确
- 确认游戏处于等待或进行中状态

## 相关文档

- [游戏规则](../../game-modules/guess_number/docs/game.md)
- [服务端事件](../../game-modules/guess_number/docs/game-events.md)
- [Renderer 开发文档](../../game-modules/guess_number/docs/renderer.md)
- [通用 Renderer 开发指南](../../docs/game_module/renderer-development-guide.md)
