# AIGA 项目文档整理计划

> **制定日期**: 2026-04-05  
> **目标**: 建立清晰、完整、易于维护的项目文档体系

---

## 一、文档体系架构

### 1.1 目录结构

```
docs/
├── README.md                    # 项目概览文档
├── backend/                     # 后端文档
│   ├── README.md
│   ├── files-overview.md
│   ├── important-systems.md
│   └── systems/                 # 具体系统文档
├── client/                      # Python客户端文档
│   ├── README.md
│   ├── files-overview.md
│   ├── important-systems.md
│   └── systems/
├── frontend/                    # 前端文档
│   ├── README.md
│   ├── files-overview.md
│   ├── important-systems.md
│   └── systems/
├── bricks/                      # aiga-bricks包文档
│   ├── README.md
│   ├── files-overview.md
│   ├── important-systems.md
│   └── systems/
└── scripts/                     # 脚本文档
    ├── aiga.md                  # 游戏模块安装工具
    └── create-first-admin.md    # 创建首个管理员脚本
```

### 1.2 文档模块组成

每个文档模块包含以下文件：

| 文件 | 用途 |
|------|------|
| `README.md` | 模块概览、功能说明、项目地位、详细文档目录 |
| `files-overview.md` | 代码文件目录、功能说明、文件间引用关系 |
| `important-systems.md` | 重要系统列表、基本功能、在模块中的地位、涉及的代码文件 |
| `systems/*.md` | 各个重要系统的详细文档 |

---

## 二、各模块详细计划

### 2.1 后端文档 (docs/backend/)

#### 2.1.1 代码文件清单

**Core 模块** (`backend/app/core/`):
- `game_manager.py` - GameSession 游戏会话管理
- `game_loader.py` - 游戏模块加载器
- `message_bus.py` - 消息总线
- `state_sync.py` - 状态同步
- `room_manager.py` - 房间管理
- `types.py` - 核心类型定义
- `config.py` - 配置管理
- `database.py` - 数据库连接
- `constants.py` - 常量定义

**API 模块** (`backend/app/api/`):
- `routes/games.py` - 游戏 REST API
- `routes/auth.py` - 认证 API
- `routes/admin.py` - 管理员 API
- `routes/files.py` - 文件 API
- `routes/imports.py` - 导入 API
- `routes/schemas.py` - API 数据模型
- `routes/dependencies.py` - 依赖注入
- `websocket/manager.py` - WebSocket 管理器
- `websocket/player_handler.py` - 玩家连接处理器
- `websocket/agent_handler.py` - AI 代理连接处理器
- `websocket/viewer_handler.py` - 观众连接处理器
- `websocket/protocol.py` - WebSocket 协议定义

**数据层** (`backend/app/`):
- `models/user.py` - 用户模型
- `models/api_key.py` - API Key 模型
- `models/messages.py` - 消息模型
- `repositories/user_repository.py` - 用户仓库
- `repositories/api_key_repository.py` - API Key 仓库

**工具模块** (`backend/app/utils/`):
- `id_generator.py` - ID 生成器
- `api_key_cache.py` - API Key 缓存

**游戏模块** (`backend/app/games/`):
- `guess_number_pro/game.py` - 猜数字游戏实现
- `guess_number_pro/state.py` - 游戏状态
- `guess_number_pro/actions.py` - 游戏动作
- `guess_number_pro/types.py` - 游戏类型

#### 2.1.2 重要系统

1. **GameSession 系统** - 游戏会话生命周期管理
2. **WebSocket 连接管理系统** - 玩家/AI/观众的连接管理
3. **游戏模块加载系统** - 动态加载游戏逻辑
4. **状态同步系统** - 游戏状态广播与同步
5. **消息总线系统** - 游戏内事件传递
6. **认证授权系统** - API Key 和 JWT 认证

#### 2.1.3 文档清单

| 文档 | 状态 | 完成日期 |
|------|------|----------|
| `README.md` - 后端概览 | ✅ 已完成 | 2026-04-05 |
| `files-overview.md` - 后端代码文件目录 | ✅ 已完成 | 2026-04-05 |
| `important-systems.md` - 后端重要系统 | ✅ 已完成 | 2026-04-05 |
| `systems/game-session.md` - GameSession 系统 | ✅ 已完成 | 2026-04-05 |
| `systems/websocket-management.md` - WebSocket 管理系统 | ✅ 已完成 | 2026-04-05 |
| `systems/websocket-protocol.md` - WebSocket 协议 | ✅ 已完成 | 2026-04-05 |
| `systems/rest-api.md` - REST API | ✅ 已完成 | 2026-04-05 |
| `systems/game-loader.md` - 游戏模块加载系统 | ✅ 已完成 | 2026-04-05 |
| `../shared/game-config.md` - 游戏配置文件 | ✅ 已完成 | 2026-04-05 |
| `systems/state-sync.md` - 状态同步系统 | ✅ 已完成 | 2026-04-05 |
| `systems/message-bus.md` - 消息总线系统 | ✅ 已完成 | 2026-04-05 |
| `systems/authentication.md` - 认证授权系统 | ✅ 已完成 | 2026-04-05 |

---

### 2.2 Python 客户端文档 (docs/client/)

#### 2.2.1 代码文件清单

**Core 模块** (`python-package/aiga-client/src/aiga_client/core/`):
- `client.py` - AgentClientCore 客户端核心
- `connection.py` - WebSocket 连接管理
- `renderer_loader.py` - Renderer 加载器
- `file_manager.py` - 文件管理器
- `state_manager.py` - 状态管理器
- `event_bus.py` - 事件总线

**Renderer 模块** (`python-package/aiga-client/src/aiga_client/renderer/`):
- `base.py` - Renderer 基类

**其他**:
- `exceptions.py` - 异常定义
- `__version__.py` - 版本信息

#### 2.2.2 重要系统

1. **客户端核心系统** - AgentClientCore 主控逻辑
2. **连接管理系统** - WebSocket 连接生命周期
3. **Renderer 系统** - 游戏状态渲染为自然语言
4. **状态管理系统** - 游戏状态缓存与更新
5. **事件总线系统** - 客户端内部事件传递
6. **文件管理系统** - Renderer 文件下载与缓存

#### 2.2.3 文档清单

| 文档 | 状态 | 完成日期 |
|------|------|----------|
| `README.md` - Python 客户端概览 | ⏳ 待编写 | - |
| `files-overview.md` - 客户端代码文件目录 | ⏳ 待编写 | - |
| `important-systems.md` - 客户端重要系统 | ⏳ 待编写 | - |
| `systems/client-core.md` - 客户端核心系统 | ⏳ 待编写 | - |
| `systems/connection-management.md` - 连接管理系统 | ⏳ 待编写 | - |
| `systems/renderer-system.md` - Renderer 系统 | ⏳ 待编写 | - |
| `systems/state-management.md` - 状态管理系统 | ⏳ 待编写 | - |
| `systems/event-bus.md` - 事件总线系统 | ⏳ 待编写 | - |
| `systems/file-management.md` - 文件管理系统 | ⏳ 待编写 | - |

---

### 2.3 aiga-bricks 文档 (docs/bricks/)

#### 2.3.1 代码文件清单

`python-package/aiga-bricks/aiga_bricks/`:
- `game_interface.py` - GameInterface 抽象基类
- `__init__.py` - 包初始化

#### 2.3.2 重要系统

1. **GameInterface 系统** - 游戏模块接口定义

#### 2.3.3 文档清单

| 文档 | 状态 | 完成日期 |
|------|------|----------|
| `README.md` - aiga-bricks 概览 | ⏳ 待编写 | - |
| `files-overview.md` - 包文件目录 | ⏳ 待编写 | - |
| `important-systems.md` - 重要系统 | ⏳ 待编写 | - |
| `systems/game-interface.md` - GameInterface 系统 | ⏳ 待编写 | - |

---

### 2.4 脚本文档 (docs/scripts/)

**说明**: 脚本文档采用一个脚本对应一个文档的形式，不做关键系统的抽取。

#### 2.4.1 代码文件清单

**脚本目录** (`backend/scripts/`):
- `aiga.py` - 游戏模块安装工具
- `create_first_admin.py` - 创建首个管理员用户脚本

#### 2.4.2 文档清单

| 文档 | 状态 | 完成日期 |
|------|------|----------|
| `aiga.md` - 游戏模块安装工具 | ⏳ 待编写 | - |
| `create-first-admin.md` - 创建首个管理员脚本 | ⏳ 待编写 | - |

---

### 2.5 前端文档 (docs/frontend/)

#### 2.5.1 代码文件清单

**API 模块** (`frontend/src/api/`):
- `client.ts` - HTTP 客户端
- `auth.ts` - 认证 API
- `games.ts` - 游戏 API
- `admin.ts` - 管理员 API
- `index.ts` - API 导出

**Store 模块** (`frontend/src/stores/`):
- `auth.ts` - 认证状态
- `lobby.ts` - 大厅状态
- `websocket.ts` - WebSocket 状态
- `gameState.ts` - 游戏状态
- `index.ts` - Store 导出

**视图模块** (`frontend/src/views/`):
- `lobby/Lobby.vue` - 游戏大厅
- `lobby/GameDetail.vue` - 游戏详情
- `lobby/CreateGame.vue` - 创建游戏
- `game/GameRoom.vue` - 游戏房间
- `auth/Login.vue` - 登录
- `auth/Register.vue` - 注册
- `auth/Profile.vue` - 个人资料
- `admin/AdminDashboard.vue` - 管理仪表盘
- `admin/UserManagement.vue` - 用户管理
- `admin/GameManagement.vue` - 游戏管理

**组件模块** (`frontend/src/components/`):
- `game/GameCard.vue` - 游戏卡片
- `game/VisualizerLoader.vue` - 可视化加载器
- `GameConfigForm.vue` - 游戏配置表单
- `config-form/ConfigItem.vue` - 配置项组件

**其他**:
- `router/index.ts` - 路由配置
- `types/index.ts` - 类型定义
- `composables/useVisualizerLoader.ts` - 可视化加载组合式函数
- `utils/visualizerCache.ts` - 可视化缓存

#### 2.5.2 重要系统

1. **路由系统** - 页面路由与导航
2. **状态管理系统** - Pinia Store 状态管理
3. **API 通信系统** - 与后端 REST API 通信
4. **WebSocket 系统** - 实时游戏通信
5. **可视化系统** - 游戏可视化加载与渲染
6. **认证系统** - 用户登录与权限

#### 2.5.3 文档清单

| 文档 | 状态 | 完成日期 |
|------|------|----------|
| `README.md` - 前端概览 | ⏳ 待编写 | - |
| `files-overview.md` - 前端代码文件目录 | ⏳ 待编写 | - |
| `important-systems.md` - 前端重要系统 | ⏳ 待编写 | - |
| `systems/routing.md` - 路由系统 | ⏳ 待编写 | - |
| `systems/state-management.md` - 状态管理系统 | ⏳ 待编写 | - |
| `systems/api-communication.md` - API 通信系统 | ⏳ 待编写 | - |
| `systems/websocket.md` - WebSocket 系统 | ⏳ 待编写 | - |
| `systems/visualization.md` - 可视化系统 | ⏳ 待编写 | - |
| `systems/authentication.md` - 认证系统 | ⏳ 待编写 | - |

---

## 三、项目概览文档 (docs/README.md)

项目概览文档需要包含：

1. **项目简介** - AIGA 是什么
2. **系统架构** - 整体架构图与说明
3. **技术栈** - 使用的技术
4. **项目结构** - 代码目录结构
5. **文档目录** - 各模块文档链接
6. **快速开始** - 快速入门指南
7. **开发指南** - 开发环境搭建
8. **贡献指南** - 如何贡献代码

---

## 四、执行计划

### 第一阶段：建立文档框架

1. 创建目录结构
2. 编写各模块 README.md 框架
3. 编写项目概览 README.md 框架

### 第二阶段：编写分模块文档编写计划

为每个模块创建详细的文档编写计划，保存到各模块根目录的 `WRITING_PLAN.md` 中：

1. 编写 `backend/WRITING_PLAN.md`
2. 编写 `client/WRITING_PLAN.md`
3. 编写 `bricks/WRITING_PLAN.md`
4. 编写 `frontend/WRITING_PLAN.md`

### 第三阶段：后端文档

1. 编写 backend/files-overview.md
2. 编写 backend/important-systems.md
3. 编写各系统文档

### 第四阶段：Python 客户端文档

1. 编写 client/files-overview.md
2. 编写 client/important-systems.md
3. 编写各系统文档

### 第五阶段：aiga-bricks 文档

1. 编写 bricks/files-overview.md
2. 编写 bricks/important-systems.md
3. 编写 GameInterface 系统文档

### 第六阶段：前端文档

1. 编写 frontend/files-overview.md
2. 编写 frontend/important-systems.md
3. 编写各系统文档

### 第七阶段：完善项目概览

1. 完善 docs/README.md
2. 添加架构图和说明
3. 添加快速开始指南

---

## 五、文档规范

### 5.1 文件命名规范

- 使用小写字母和连字符
- 英文单词用连字符分隔，如 `file-overview.md`
- 系统文档使用系统名，如 `game-session.md`

### 5.2 内容规范

- 使用 Markdown 格式
- 添加适当的标题层级
- 代码块标明语言
- 添加目录（TOC）便于导航
- 文档末尾添加最后更新日期

### 5.3 引用规范

- 引用代码文件使用相对路径
- 引用其他文档使用相对链接
- 引用外部资源使用完整 URL

---

## 六、参考旧文档

旧版文档存放在 `docs/backup/`，可作为参考：

- `backup/architecture/` - 架构文档
- `backup/backend/` - 后端文档
- `backup/client/` - 客户端文档
- `backup/cookbook/` - 开发指南

---

## 七、完成标准

- [x] 所有目录结构创建完成
- [x] 后端 README.md 编写完成
- [x] 后端 files-overview.md 编写完成
- [x] 后端 important-systems.md 编写完成
- [x] 后端所有系统文档编写完成
- [ ] 客户端 README.md 编写完成
- [ ] 客户端 files-overview.md 编写完成
- [ ] 客户端 important-systems.md 编写完成
- [ ] 客户端所有系统文档编写完成
- [ ] bricks README.md 编写完成
- [ ] bricks files-overview.md 编写完成
- [ ] bricks important-systems.md 编写完成
- [ ] bricks 系统文档编写完成
- [ ] 前端 README.md 编写完成
- [ ] 前端 files-overview.md 编写完成
- [ ] 前端 important-systems.md 编写完成
- [ ] 前端所有系统文档编写完成
- [ ] 项目概览 README.md 完善
- [ ] 所有文档通过拼写检查
- [ ] 所有链接可正常跳转

---

**最后更新**: 2026-04-05  
**当前阶段**: 第三阶段（后端文档）已完成，等待第四阶段（Python 客户端文档）指令
