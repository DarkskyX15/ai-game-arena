# 游戏配置文件

> 定义游戏模块的配置格式和字段，是游戏模块与平台之间的契约

---

## 一、配置文件概述

### 1.1 什么是 game.json

`game.json` 是游戏模块的配置文件，位于每个游戏模块的根目录下。它定义了游戏的基本信息、可配置参数和文件结构，是平台识别和加载游戏的入口点。

### 1.2 配置文件位置

```
game-modules/{game_name}/
├── __init__.py              # 模块初始化
├── **game.json**                # 游戏配置文件
├── game.py                  # 游戏主类（实现 GameInterface）
├── state.py                 # 状态管理
├── types.py                 # 类型定义
├── ...                      # 更多服务器端文件
|
├── renderer/                # Renderer Python 包
│   ├── __init__.py          # Renderer 包初始化
│   ├── renderer.py          # Renderer 实现
│   └── ...                  # 更多 Renderer 文件
|
├── {game_name}-visualizer/  # Visualizer 前端项目（Vue 3）
│   ├── package.json         # 项目配置
│   ├── vite.config.ts       # Vite 配置
│   ├── tsconfig.json        # TypeScript 配置
│   ├── index.html           # 入口 HTML
│   └── src/                 # 源码目录
│       ├── main.ts          # 入口文件
│       ├── App.vue          # 根组件
│       ├── visualizer.ts    # Visualizer 实现
│       └── components/      # 组件目录
│           └── ...
|
├── docs/                    # 游戏文档
│   ├── build/               # 设计阶段产出的文档
│   │   ├── game_rule.md     # 游戏规则
│   │   ├── game_logic.md    # 游戏逻辑
│   │   ├── game_state.md    # 状态设计
│   │   ├── game_events.md   # 游戏事件
│   │   ├── server.md        # 服务器接口
│   │   ├── renderer.md      # Renderer 设计
│   │   └── visualizer.md    # Visualizer 设计
│   ├── game.md              # 游戏详细说明（面向用户）
│   └── client.md            # AI 玩家开发指南（面向用户）
|
└── files/                   # 资源文件（图片、音频等）
    └── ...
```

### 1.3 配置文件的用途

| 用途 | 说明 |
|------|------|
| **游戏识别** | 平台通过 game.json 识别游戏模块 |
| **元数据展示** | 提供游戏名称、描述、版本等信息 |
| **配置参数** | 定义游戏的可配置项，供前端渲染配置表单 |
| **文件映射** | 指定前端和后端需要加载的文件 |

### 1.4 两个配置文件的关系

系统中存在两个相关的配置文件：

| 文件 | 位置 | 用途 |
|------|------|------|
| `game.json` | `game-modules/{game}/game.json` | 游戏模块的完整配置 |
| `games.json` | `backend/app/games.json` | 后端注册表（由 game.json 生成） |

**注意**：`games.json` 是 `game.json` 的简化版本，主要用于后端加载游戏。`game.json` 中的 `files` 字段不会进入 `games.json`。

---

## 二、完整配置示例

```json
{
    "type": "guess-number-pro",
    "name": "猜数字 Pro Plus",
    "description": "双人的猜数字游戏，添加了新的机制。是AIGA的默认测试游戏。",
    "module": "guess_number_pro",
    "version": "0.1.0",

    "extra": {
        "author": "AIGA Contributors",
        "license": "MIT"
    },
    
    "config": {
        "random_range": {
            "type": "group",
            "name": "随机范围",
            "description": "随机数的范围。",
            "values": {
                "min": {
                    "type": "int",
                    "name": "最小值",
                    "description": "随机数的下限。",
                    "default": 1
                },
                "max": {
                    "type": "int",
                    "name": "最大值",
                    "description": "随机数的上限。",
                    "default": 100
                }
            }
        },
        "max_guess": {
            "type": "int",
            "name": "最大猜测次数",
            "description": "单轮中最多的猜测次数。",
            "default": 20
        },
        "range_decrease": {
            "type": "group",
            "name": "范围减少",
            "description": "每次轮后，范围减少的值。",
            "values": {
                "enabled": {
                    "type": "bool",
                    "name": "是否启用",
                    "description": "是否启用范围减少。",
                    "default": true
                },
                "value": {
                    "type": "int",
                    "name": "减少值",
                    "description": "范围减少的值。",
                    "default": 10
                }
            }
        }
    },

    "files": {
        "client": [
            { "path": "renderer/__init__.py", "prefix": "renderer/", "type": "renderer" },
            { "path": "renderer/renderer.py", "prefix": "renderer/", "type": "renderer" },
            { "path": "guess-number-visualizer/dist/visualizer.js", "prefix": "guess-number-visualizer/dist/", "type": "visualizer_index" },
            { "path": "guess-number-visualizer/dist/assets/style.css", "prefix": "guess-number-visualizer/dist/assets/", "type": "visualizer_css" }
        ],
        "backend": [
            "__init__.py",
            "game.py",
            "state.py",
            "types.py"
        ]
    }
}
```

---

## 三、配置字段详解

### 3.1 基础信息字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `type` | string | 是 | 游戏类型唯一标识，建议小写字母和连字符，如 `guess-number-pro` |
| `name` | string | 是 | 游戏显示名称，支持中文 |
| `description` | string | 是 | 游戏详细描述，显示在游戏列表中 |
| `module` | string | 是 | Python 模块名，对应后端目录名 |
| `version` | string | 是 | 游戏版本号，格式如 `1.0.0` |

**示例**：

```json
{
    "type": "guess-number-pro",
    "name": "猜数字 Pro Plus",
    "description": "双人的猜数字游戏...",
    "module": "guess_number_pro",
    "version": "0.1.0"
}
```

### 3.2 Extra 字段（可选）

`extra` 对象包含游戏的元数据信息：

| 字段 | 类型 | 说明 |
|------|------|------|
| `author` | string | 作者或团队名称 |
| `license` | string | 开源许可证类型，如 `MIT`, `Apache-2.0` |
| `tags` | array | 游戏标签数组，如 `["策略", "多人"]` |
| `website` | string | 游戏官网或文档链接 |

**示例**：

```json
{
    "extra": {
        "author": "AIGA Contributors",
        "license": "MIT",
        "tags": ["策略", "双人", "数字"],
        "website": "https://example.com/guess-number"
    }
}
```

---

## 四、Config 配置项

`config` 对象定义了游戏的可配置参数。每个配置项使用唯一标识符作为键，前端根据这些定义渲染配置表单。

### 4.1 配置项基础字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `type` | string | 是 | 数据类型：`int`, `float`, `str`, `bool`, `group`, `json` |
| `name` | string | 是 | 配置项显示名称 |
| `description` | string | 是 | 配置项详细说明 |
| `default` | any | 是 | 默认值，类型必须与 `type` 匹配 |
| `required` | boolean | 否 | 是否必填，默认 `false` |
| `extras` | object | 否 | 额外配置，根据 `type` 不同而变化 |

### 4.2 数值类型（int / float）

#### 基础用法

```json
{
    "max_guess": {
        "type": "int",
        "name": "最大猜测次数",
        "description": "单轮中最多的猜测次数。",
        "default": 20
    }
}
```

#### 滑动条模式（slider）

使用 `extras.type = "slider"` 启用滑动条输入：

```json
{
    "difficulty": {
        "type": "int",
        "name": "难度等级",
        "description": "选择游戏难度",
        "default": 5,
        "extras": {
            "type": "slider",
            "min": 1,
            "max": 10,
            "step": 1
        }
    }
}
```

**滑动条 extras 字段**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `type` | string | 是 | 固定值 `"slider"` |
| `min` | number | 是 | 最小值 |
| `max` | number | 是 | 最大值 |
| `step` | number | 否 | 步长，默认 `1` |

#### 枚举模式（enum）

使用 `extras.type = "enum"` 启用下拉选择：

```json
{
    "game_mode": {
        "type": "int",
        "name": "游戏模式",
        "description": "选择游戏模式",
        "default": 1,
        "extras": {
            "type": "enum",
            "options": [1, 2, 3]
        }
    }
}
```

**枚举 extras 字段**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `type` | string | 是 | 固定值 `"enum"` |
| `options` | array | 是 | 可选值数组 |

### 4.3 字符串类型（str）

#### 基础用法

```json
{
    "welcome_message": {
        "type": "str",
        "name": "欢迎消息",
        "description": "游戏开始时的欢迎消息",
        "default": "欢迎来到猜数字游戏！"
    }
}
```

#### 枚举模式（enum）

```json
{
    "difficulty": {
        "type": "str",
        "name": "难度",
        "description": "选择游戏难度",
        "default": "normal",
        "extras": {
            "type": "enum",
            "options": ["easy", "normal", "hard"]
        }
    }
}
```

### 4.4 布尔类型（bool）

```json
{
    "allow_hint": {
        "type": "bool",
        "name": "允许提示",
        "description": "是否允许玩家使用提示功能",
        "default": true
    }
}
```

### 4.5 分组类型（group）

`group` 类型用于将多个配置项组合在一起，形成层级结构。

#### 特性

- **支持嵌套**：group 内可以包含其他 group，形成任意层级
- **形成对象**：提交时，group 形成一个 JSON 对象，包含所有子项
- **无 extras**：group 类型不支持 extras 字段
- **子项独立**：group 本身的 default 和 required 不生效，子项的生效

#### 定义示例

```json
{
    "random_range": {
        "type": "group",
        "name": "随机范围",
        "description": "随机数的范围。",
        "values": {
            "min": {
                "type": "int",
                "name": "最小值",
                "description": "随机数的下限。",
                "default": 1
            },
            "max": {
                "type": "int",
                "name": "最大值",
                "description": "随机数的上限。",
                "default": 100
            }
        }
    }
}
```

#### 嵌套 group 示例

```json
{
    "advanced_settings": {
        "type": "group",
        "name": "高级设置",
        "description": "高级游戏参数",
        "values": {
            "time_settings": {
                "type": "group",
                "name": "时间设置",
                "values": {
                    "round_timeout": {
                        "type": "int",
                        "name": "回合超时",
                        "default": 30
                    }
                }
            }
        }
    }
}
```

#### 提交时的数据结构

```json
{
    "random_range": {
        "min": 1,
        "max": 100
    },
    "advanced_settings": {
        "time_settings": {
            "round_timeout": 30
        }
    }
}
```

---

### 4.6 JSON 类型（json）

`json` 类型用于接受任意 JSON 对象或数组的复杂配置项。前端以代码编辑器式 textarea 渲染，支持实时校验。

#### 特性

- **灵活的数据结构**：支持任意 JSON 对象或数组，适用于复杂规则配置
- **代码编辑器渲染**：前端以等宽字体 textarea 渲染，用户体验接近代码编辑器
- **实时校验**：失去焦点时自动校验 JSON 格式，格式错误时显示红色错误提示
- **默认值保留**：`default` 字段为合法的 JSON 对象/数组，前端自动格式化显示
- **无 extras**：json 类型不支持 extras 字段

#### 定义示例

**基础用法 — JSON 对象**：

```json
{
    "custom_rules": {
        "type": "json",
        "name": "自定义规则",
        "description": "自定义游戏规则配置（JSON 格式）",
        "default": {
            "enable_feature_x": true,
            "max_items": 10,
            "allowed_actions": ["move", "attack", "defend"]
        }
    }
}
```

**基础用法 — JSON 数组**：

```json
{
    "item_table": {
        "type": "json",
        "name": "道具表",
        "description": "游戏道具列表配置",
        "default": [
            { "id": 1, "name": "盾牌", "effect": "defense_up" },
            { "id": 2, "name": "药水", "effect": "heal" }
        ]
    }
}
```

#### 提交时的数据结构

`json` 类型的值原样提交，后端在 `GameInterface.setup(config)` 中直接获取到解析后的对象：

```json
{
    "custom_rules": {
        "enable_feature_x": true,
        "max_items": 10,
        "allowed_actions": ["move", "attack", "defend"]
    },
    "item_table": [
        { "id": 1, "name": "盾牌", "effect": "defense_up" },
        { "id": 2, "name": "药水", "effect": "heal" }
    ]
}
```

**后端接收示例**：

```python
class MyGame(GameInterface):
    def setup(self, config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        rules = config["custom_rules"]
        # rules 已经是解析后的 dict 对象
        if rules.get("enable_feature_x"):
            self._init_feature_x()

        items = config["item_table"]
        # items 已经是解析后的 list 对象
        for item in items:
            self._register_item(item["id"], item["name"])

        return None
```

#### 使用建议

- **适用场景**：规则引擎配置、道具/角色属性表、自定义事件映射等结构复杂的配置
- **不适用场景**：简单的基础类型值（应使用 `int`/`float`/`str`/`bool`）
- **默认值必填**：为提供良好的初始编辑体验，务必提供有意义的 `default` 值
- **后端校验**：json 类型的值仅在前端做格式校验，业务逻辑校验应在 `setup()` 中完成

---

## 五、Files 文件映射

`files` 对象定义了游戏模块的文件结构，用于自动加载和验证。

### 5.1 Client 文件

`client` 数组定义了需要下发给客户端的文件：

```json
{
    "files": {
        "client": [
            { "path": "renderer/__init__.py", "prefix": "renderer/", "type": "renderer" },
            { "path": "renderer/renderer.py", "prefix": "renderer/", "type": "renderer" },
            { "path": "guess-number-visualizer/dist/visualizer.js", "prefix": "guess-number-visualizer/dist/", "type": "visualizer_index" },
            { "path": "guess-number-visualizer/dist/assets/style.css", "prefix": "guess-number-visualizer/dist/assets/", "type": "visualizer_css" }
        ]
    }
}
```

**字段说明**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `path` | string | 是 | 文件相对路径（相对于游戏模块根目录） |
| `type` | string | 是 | 文件类型，如 `renderer`、`visualizer_index`、`visualizer_css` |
| `prefix` | string | 否 | 路径前缀，用于从 `path` 中移除生成 `real_path` |

**prefix 字段说明**：

`prefix` 字段用于处理多级目录结构。当指定了 `prefix` 时，系统会从 `path` 中移除该前缀，生成 `real_path` 供客户端使用。

**示例**：
```json
{ "path": "files/renderer/__init__.py", "prefix": "files/renderer/", "type": "renderer" }
```
- `path`: `files/renderer/__init__.py`
- `prefix`: `files/renderer/`
- 生成的 `real_path`: `__init__.py`

这在 Renderer 或 Visualizer 文件位于子目录时特别有用，可以保持客户端加载路径的简洁。

**文件类型说明**：

| 类型 | 说明 | 下载逻辑 |
|------|------|----------|
| `renderer` | Renderer Python 文件 | Python 客户端下载所有 `type="renderer"` 的文件 |
| `visualizer_index` | Visualizer JS 入口文件 | 前端下载所有 `type` 以 `"visualizer"` 开头的文件 |
| `visualizer_css` | Visualizer CSS 文件 | 同上 |
| `visualizer_*` | 其他 Visualizer 资源 | 同上 |

**注意**：前端加载 Visualizer 时，会筛选 `type.startsWith('visualizer')` 的文件进行下载。

**资源文件访问（getBlob 机制）**：

Visualizer 可以通过 `context.getBlob(filename)` 获取其他文件的 Blob URL，用于加载图片、字体等资源。

```typescript
// 在 Visualizer 中获取资源文件的 Blob URL
const imageUrl = await context.getBlob('assets/logo.png')
// 使用 URL
imgElement.src = imageUrl
```

**实现原理**：
1. 所有客户端文件（包括资源文件）都应配置在 `client` 数组中
2. 文件内容被缓存到 IndexedDB
3. `getBlob()` 从缓存读取文件内容，创建 Blob URL
4. 支持自动 MIME 类型推断（png、jpg、woff2 等）

**示例配置（包含资源文件）**：
```json
{
    "files": {
        "client": [
            { "path": "visualizer/dist/visualizer.js", "prefix": "visualizer/dist/", "type": "visualizer_index" },
            { "path": "visualizer/dist/style.css", "prefix": "visualizer/dist/", "type": "visualizer_css" },
            { "path": "visualizer/dist/assets/logo.png", "prefix": "visualizer/dist/", "type": "visualizer_asset" },
            { "path": "visualizer/dist/assets/font.woff2", "prefix": "visualizer/dist/", "type": "visualizer_asset" }
        ]
    }
}
```

**注意事项**：
- 资源文件的 `type` 应以 `"visualizer"` 开头才能被前端下载
- 通过 `getBlob` 访问时，使用 `real_path`（即移除 prefix 后的路径）
- 例如：`path="visualizer/dist/assets/logo.png"`, `prefix="visualizer/dist/"`, 则访问时使用 `getBlob('assets/logo.png')`

### 5.2 Backend 文件

`backend` 数组定义了后端代码的文件列表：

```json
{
    "files": {
        "backend": [
            "__init__.py",
            "game.py",
            "state.py",
            "types.py"
        ]
    }
}
```

**说明**：
- 后端文件列表主要用于文档和工具检查
- 实际加载时，Python 的导入系统会自动处理依赖
- 必须包含 `__init__.py`，且在 `__init__.py` 中导出了 `game_factory` 函数。

---

## 六、配置验证

### 6.1 验证职责分离

| 层级 | 验证内容 | 负责方 |
|------|----------|--------|
| **配置格式** | game.json 结构是否正确 | 平台（GameLoader） |
| **配置数据** | 用户提交的配置值是否合法 | 游戏逻辑（GameInterface.setup） |
| **UI 渲染** | 表单控件类型和范围 | 前端 |

### 6.2 平台验证

GameLoader 在加载 game.json 时会进行基础验证：

```python
# 检查必填字段
required_fields = ["type", "name", "description", "module", "version"]

# 检查 config 字段类型
# - type 必须是 int/float/str/bool/group/json 之一
# - group 必须有 values 字段
# - 基础字段必须有 name/description/default
```

### 6.3 游戏逻辑验证

游戏在 `setup()` 方法中自行验证配置：

```python
class NumberGuessGame(GameInterface):
    def setup(self, config: Dict[str, Any]) -> None:
        # 游戏自行验证配置
        min_val = config["random_range"]["min"]
        max_val = config["random_range"]["max"]
        
        if min_val >= max_val:
            raise ValueError("min must be less than max")
        
        # 应用配置
        self.state.setup(config)
```

---

## 七、配置版本管理

### 7.1 版本号格式

使用语义化版本号（SemVer）：

```
主版本号.次版本号.修订号
  1.0.0
```

| 版本变化 | 说明 |
|----------|------|
| **主版本号** | 破坏性变更，不兼容旧配置 |
| **次版本号** | 新增功能，向后兼容 |
| **修订号** | Bug 修复，向后兼容 |

### 7.2 配置兼容性

- **添加新配置项**：次版本号 +1，设置合理的默认值
- **删除配置项**：主版本号 +1，需迁移旧配置
- **修改配置结构**：主版本号 +1，需更新游戏逻辑

---

## 八、最佳实践

### 8.1 配置项命名

- 使用小写字母和下划线，如 `max_guess`
- 使用有意义的名称，如 `round_timeout` 而非 `timeout`
- 分组相关配置，如 `random_range.min` 和 `random_range.max`

### 8.2 默认值设置

- 提供合理的默认值，使游戏可立即运行
- 默认值应适合大多数场景
- 在 description 中说明默认值的意义

### 8.3 配置分组

- 将相关配置放在同一个 group 中
- 避免过深的嵌套（建议最多 3 层）
- 为 group 提供清晰的 name 和 description

### 8.4 示例配置

```json
{
    "config": {
        "basic_settings": {
            "type": "group",
            "name": "基础设置",
            "description": "游戏的基础参数",
            "values": {
                "max_players": {
                    "type": "int",
                    "name": "最大玩家数",
                    "description": "游戏支持的最大玩家数量",
                    "default": 2,
                    "extras": {
                        "type": "slider",
                        "min": 2,
                        "max": 8,
                        "step": 1
                    }
                },
                "game_mode": {
                    "type": "str",
                    "name": "游戏模式",
                    "description": "选择游戏模式",
                    "default": "standard",
                    "extras": {
                        "type": "enum",
                        "options": ["standard", "timed", "survival"]
                    }
                }
            }
        }
    }
}
```

---

## 九、相关文档

- [game-loader.md](../backend/systems/game-loader.md) - 游戏模块加载器
- [game-session.md](../backend/systems/game-session.md) - GameSession 系统
- [../backend/files-overview.md](../backend/files-overview.md#gamejson-游戏配置文件) - 文件概览

---

*文档版本: 2026-04-05*
