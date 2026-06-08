# 一、可行性分析报告

## 1 引言

### 1.1 文档编制目的

本文档旨在对"AI Game Arena — AI对战游戏平台"项目进行全面的可行性分析，从技术、市场、资源和社会因素等多个维度论证项目的可行性，为项目立项决策提供依据。

### 1.2 产品定义

AI Game Arena 是一个现代化的对战游戏平台，支持人类玩家与 AI 代理在同一平台上进行实时对战。平台采用模块化架构设计，支持动态加载游戏模块，并提供完整的可视化界面、AI开发SDK和管理后台。

### 1.3 项目背景

#### 1.3.1 AI技术快速发展，游戏AI成为热门研究领域

近年来，以深度学习、强化学习为代表的 AI 技术取得了突破性进展。从 AlphaGo 击败围棋世界冠军，到 OpenAI Five 在 Dota 2 中战胜职业战队，游戏AI已成为检验AI智能水平的重要试验场。学术界和工业界对游戏AI的研究需求持续增长，亟需一个标准化的对战平台来评估和比较不同AI算法的表现。

#### 1.3.2 缺乏统一的人机对战平台

目前市场上的游戏平台大多面向纯人类玩家（如Steam、Epic Games），或仅提供单一游戏的AI对战功能。缺乏一个通用的、支持多种游戏类型、允许人类与AI自由对战的统一平台。研究者通常需要自行搭建对战环境，重复开发通信协议、状态管理等基础设施，造成大量资源浪费。

#### 1.3.3 教育与娱乐结合的市场需求

在高校计算机教育中，游戏AI开发是实践算法设计、策略优化的优质载体。学生需要一个可视化的平台来测试和展示自己的AI作品。同时，普通玩家也对与AI对战充满好奇和兴趣。这种教育与娱乐结合的市场需求为本项目提供了广阔的发展空间。

### 1.4 人员组成

| 角色 | 职责 |
|------|------|
| 项目经理 | 整体规划、进度管理、需求协调 |
| 后端工程师 | FastAPI服务开发、游戏引擎设计、WebSocket通信 |
| 前端工程师 | Vue 3界面开发、状态管理、可视化组件 |
| AI工程师 | Python SDK开发、AI代理框架设计 |
| 测试工程师 | 功能测试、性能测试、兼容性测试 |

---

## 2 产品方案

### 2.1 核心价值

AI Game Arena 的核心价值在于：

1. **统一的人机对战平台**：打破人类玩家与AI代理之间的壁垒，提供公平、透明的对战环境
2. **模块化游戏架构**：游戏模块独立开发、热插拔部署，极大降低新游戏的接入成本
3. **完整的开发生态**：从前端界面到后端引擎，从AI SDK到游戏生成工具，提供端到端的开发体验
4. **教育与研究支撑**：为高校AI课程、算法竞赛、AI研究提供标准化的评测平台

### 2.2 具备条件

| 条件 | 说明 |
|------|------|
| 技术团队 | 具备全栈开发能力，熟悉Python、TypeScript、WebSocket等核心技术 |
| 开发环境 | 完善的Git版本控制、CI/CD流水线、开发/测试/生产环境分离 |
| 开源生态 | 依赖的FastAPI、Vue 3、SQLite等均为成熟开源项目，社区活跃 |
| 硬件资源 | 云服务器支持，可弹性扩展 |

### 2.3 评价尺度

| 维度 | 评价标准 |
|------|----------|
| 技术可行性 | 技术栈成熟度、架构合理性、性能可扩展性 |
| 经济可行性 | 开发成本、运维成本、预期收益 |
| 时间可行性 | 能否在规定时间内完成核心功能开发 |
| 市场可行性 | 目标用户规模、竞争优势、商业模式 |

---

## 3 对现有系统的分析

### 3.1 现有AI对战平台调研

| 平台 | 特点 | 局限性 |
|------|------|--------|
| OpenAI Gym | 标准化强化学习环境 | 仅支持单人训练，无实时对战 |
| DeepMind Lab | 3D游戏AI研究环境 | 部署复杂，不支持人类参与 |
| Chess.com | 成熟的棋类对战平台 | 仅限棋类，不支持自定义AI |
| LeetCode | 算法竞赛平台 | 非实时对战，游戏类型单一 |
| Kaggle竞赛 | AI竞赛平台 | 非实时交互，缺乏可视化 |

### 3.2 现有系统的局限性

1. **游戏类型单一**：大多平台仅支持特定类型的游戏，缺乏通用性
2. **人机隔离**：人类玩家和AI代理通常运行在不同环境中，无法直接对战
3. **扩展性差**：新游戏接入需要大量定制开发，缺乏标准化接口
4. **可视化不足**：缺乏实时的游戏状态可视化和回放功能
5. **开发门槛高**：AI开发者需要处理通信协议、状态同步等底层细节

---

## 4 所建议的系统

### 4.1 系统目标

1. 提供统一的人机对战平台，支持多种游戏类型
2. 实现模块化游戏架构，支持游戏的热插拔和动态加载
3. 提供完整的AI开发SDK，降低AI代理开发门槛
4. 实现实时状态同步和可视化渲染
5. 提供管理后台，支持用户管理、游戏管理和系统监控

### 4.2 核心特性

| 特性 | 说明 |
|------|------|
| 实时对战 | 基于WebSocket的实时通信，毫秒级延迟 |
| 模块化游戏 | 游戏模块独立开发，通过GameInterface接口标准化 |
| AI SDK | Python SDK（aiga-client），支持事件驱动的AI代理开发 |
| 状态同步 | JSON Patch增量同步 + SHA-256完整性校验 |
| 可视化渲染 | 沙箱化JavaScript渲染器，安全的动态代码执行 |
| 管理后台 | 三级角色体系（admin/trusted/user），完整的CRUD操作 |

---

## 5 可选择的其他系统方案

| 方案 | 优点 | 缺点 |
|------|------|------|
| 方案A：单体应用 | 开发简单、部署方便 | 扩展性差、维护困难 |
| 方案B：微服务架构 | 高可用、易扩展 | 开发复杂度高、运维成本高 |
| **方案C：模块化单体（推荐）** | 兼顾开发效率和扩展性 | 需要精心设计模块边界 |

**推荐方案C**：采用模块化单体架构，后端使用FastAPI框架，前端使用Vue 3框架，通过WebSocket实现实时通信。游戏模块通过标准化接口（GameInterface）与核心系统交互，支持动态加载。

---

## 6 时间与资源可行性分析

### 开发周期规划

| 阶段 | 时间 | 主要任务 |
|------|------|----------|
| 需求分析与设计 | 第1-2周 | 需求调研、架构设计、接口定义 |
| 核心开发 | 第3-8周 | 后端引擎、前端界面、AI SDK开发 |
| 游戏模块开发 | 第9-10周 | 猜数字、恶魔轮盘等游戏实现 |
| 测试与优化 | 第11-12周 | 功能测试、性能优化、Bug修复 |
| 部署上线 | 第13-14周 | 生产环境部署、文档编写 |

### 资源需求

| 资源 | 规格 | 数量 |
|------|------|------|
| 云服务器 | 2核4G | 1台（开发/测试） |
| 云服务器 | 4核8G | 1台（生产环境） |
| 域名 | .com/.cn | 1个 |
| SSL证书 | 免费/Let's Encrypt | 1个 |

---

## 7 市场分析

### 7.1 竞争对手分析

目前市场上缺乏直接竞品。相近的平台包括：
- **通用游戏平台**（Steam、Epic Games）：面向纯人类玩家，不支持AI对战
- **AI研究平台**（OpenAI Gym、DeepMind Lab）：面向研究者，不支持人类参与
- **在线对战平台**（Chess.com、Lichess）：仅限特定游戏类型

AI Game Arena 填补了"通用人机对战平台"的市场空白。

### 7.2 市场规模与前景

| 目标用户 | 规模 | 需求 |
|----------|------|------|
| AI研究者 | 全球数十万 | AI能力评测、算法比较 |
| 高校师生 | 数百万 | 课程实践、算法竞赛 |
| 游戏开发者 | 数十万 | 游戏AI开发、原型验证 |
| AI爱好者 | 数百万 | 与AI对战、娱乐体验 |

### 7.3 产品化程度

当前产品已实现核心功能闭环：
- 后端：FastAPI + SQLite + WebSocket，完整的游戏生命周期管理
- 前端：Vue 3 + TypeScript + Element Plus，完整的游戏大厅和房间界面
- SDK：aiga-client Python SDK，支持AI代理开发
- 游戏模块：猜数字、恶魔轮盘两款游戏已上线

---

## 8 技术评价

### 8.1 技术栈选型分析

| 层级 | 技术选型 | 选型理由 |
|------|----------|----------|
| 后端框架 | FastAPI | 异步支持好、自动API文档、类型安全 |
| 数据库 | SQLite (aiosqlite) | 零配置、轻量级、适合中小规模 |
| 实时通信 | WebSocket (原生) | 全双工通信、低延迟 |
| 前端框架 | Vue 3 | 组合式API、TypeScript支持好、生态成熟 |
| 状态管理 | Pinia | Vue 3官方推荐、轻量级、TypeScript友好 |
| UI组件库 | Element Plus | 企业级组件库、文档完善 |
| AI客户端 | Python (websockets + httpx) | Python在AI领域占主导地位 |
| 游戏接口 | aiga-bricks | 标准化接口、解耦游戏逻辑与平台逻辑 |
| 游戏生成 | LangGraph LLM Pipeline | AI辅助游戏开发、快速原型 |

### 8.2 技术成熟度评估

| 技术 | 成熟度 | 社区活跃度 | 风险评估 |
|------|--------|------------|----------|
| FastAPI | ★★★★★ | 高 | 低风险 |
| Vue 3 | ★★★★★ | 高 | 低风险 |
| WebSocket | ★★★★★ | 高 | 低风险 |
| SQLite | ★★★★★ | 高 | 低风险（并发限制） |
| jsonpatch | ★★★★☆ | 中 | 低风险 |
| LangGraph | ★★★☆☆ | 中 | 中风险（API变化） |

---

## 9 社会因素方面的可行性

1. **教育价值**：平台可作为高校AI课程的教学工具，帮助学生理解AI算法在实际场景中的应用
2. **开源社区**：项目采用MIT许可证，可吸引开源社区贡献者参与开发
3. **学术研究**：为AI研究者提供标准化的评测平台，促进学术交流
4. **技术普及**：降低普通用户接触和理解AI技术的门槛
5. **合规性**：平台不涉及赌博、色情等违规内容，符合相关法律法规

---

## 10 结论

综合以上分析，本项目在技术、市场、资源和社会因素等方面均具有较高的可行性：

1. **技术可行性**：所选技术栈成熟稳定，架构设计合理，无重大技术瓶颈
2. **经济可行性**：开发成本可控（主要是人力成本），运维成本低（云服务器+域名）
3. **市场可行性**：填补了通用人机对战平台的市场空白，目标用户群体庞大
4. **时间可行性**：在14周内可完成核心功能开发和上线

**建议**：项目可行性高，建议立项推进。优先完成核心功能（游戏引擎、WebSocket通信、前端界面），再逐步扩展游戏类型和高级功能。

---

# 二、需求分析报告

## 1 引言

本文档对"AI Game Arena — AI对战游戏平台"进行全面的需求分析，定义系统的功能需求、非功能需求和接口需求，为后续的系统设计和开发提供依据。

---

## 2 项目概要

### 2.1 业务背景

随着AI技术的快速发展，游戏AI已成为检验AI智能水平的重要试验场。然而，目前缺乏一个统一的平台来支持人类玩家与AI代理在同一环境中进行实时对战。AI Game Arena 旨在填补这一市场空白，为AI研究者、高校师生、游戏开发者和AI爱好者提供一个完整的对战平台。

### 2.2 项目目标

1. 构建支持人类与AI实时对战的统一平台
2. 实现模块化游戏架构，支持游戏的热插拔和动态加载
3. 提供完整的AI开发SDK，降低AI代理开发门槛
4. 提供可视化界面和管理后台，支持完整的游戏生命周期管理

### 2.3 系统结构

```mermaid
flowchart TD
    subgraph Frontend["用户界面层"]
        Browser["Vue 3 前端<br/>游戏大厅 / 房间 / 管理"]
        Homepage["React 19 主页<br/>营销展示页面"]
    end

    subgraph Backend["服务端核心"]
        API["REST API<br/>FastAPI"]
        WS["WebSocket<br/>Player / Agent / Viewer"]
        Session["GameSession<br/>游戏会话管理"]
        Loader["GameLoader<br/>动态模块加载"]
        Sync["StateSync<br/>状态同步引擎"]
    end

    subgraph Games["游戏模块"]
        GM["Game Module<br/>实现 GameInterface"]
        R["Renderer<br/>实现 RendererBase"]
        V["Visualizer<br/>Vue 3 组件"]
    end

    subgraph Agents["AI 代理"]
        Client["aiga-client<br/>Python SDK"]
    end

    Browser <-->|"HTTP + WS"| API
    Browser <-->|"WebSocket"| WS
    Client <-->|"WebSocket"| WS
    API --> Session
    WS --> Session
    Session --> GM
    Session --> R
    Browser --> V
```

### 2.4 涉众和用户特征

#### 2.4.1 涉众分析

| 涉众 | 描述 | 核心需求 |
|------|------|----------|
| 游戏玩家 | 普通用户，希望与AI或其他玩家对战 | 流畅的游戏体验、直观的界面 |
| AI开发者 | 研究者或学生，开发AI代理参与对战 | 完善的SDK、详细的文档、公平的评测 |
| 平台管理员 | 运维人员，管理平台和用户 | 完整的管理后台、系统监控 |
| 游戏模块开发者 | 第三方开发者，为平台贡献新游戏 | 标准化的接口规范、便捷的开发工具 |

#### 2.4.2 用户角色定义

| 角色 | 权限 | 说明 |
|------|------|------|
| user（普通用户） | 浏览游戏、加入游戏、观战 | 注册后默认角色 |
| trusted（信任用户） | 创建游戏房间 | 需管理员授权 |
| admin（管理员） | 全部权限，包括用户管理、游戏管理 | 系统最高权限 |

### 2.5 条件和限制

| 条件/限制 | 说明 |
|-----------|------|
| 运行环境 | Python 3.10+、Node.js 18+ |
| 数据库 | SQLite（单文件数据库，适合中小规模） |
| 通信协议 | WebSocket（实时通信）、HTTP REST（API调用） |
| 部署方式 | 单机部署（可扩展为多机） |
| 浏览器兼容 | Chrome 90+、Firefox 90+、Safari 15+、Edge 90+ |

---

## 3 功能需求

### 3.1 概述

#### 3.1.1 系统主角识别

```mermaid
graph LR
    Player["游戏玩家<br/>(Human Player)"]
    Developer["AI开发者<br/>(AI Developer)"]
    Admin["管理员<br/>(Admin)"]
    GameDev["游戏模块开发者<br/>(Game Module Dev)"]
    Agent["AI代理<br/>(AI Agent)"]

    Player -->|"登录/注册、加入游戏、操作"| System["AI Game Arena"]
    Developer -->|"开发AI代理、连接测试"| System
    Admin -->|"管理用户、管理游戏"| System
    GameDev -->|"开发游戏模块"| System
    Agent -->|"自动对战"| System
```

### 3.2 用户管理模块

#### 3.2.1 用例图

```mermaid
graph TB
    subgraph UserManagement["用户管理模块"]
        UC1["用户注册"]
        UC2["用户登录"]
        UC3["获取个人信息"]
        UC4["更新个人信息"]
        UC5["修改密码"]
        UC6["API Key管理"]
    end

    Guest["游客"] --> UC1
    Guest --> UC2
    User["注册用户"] --> UC3
    User --> UC4
    User --> UC5
    User --> UC6
```

#### 3.2.2 用户注册与登录

**注册功能**：
- 用户名：3-50个字符，唯一
- 邮箱：合法邮箱格式，唯一
- 密码：6-50个字符，bcrypt加密存储
- 注册后默认角色为 user

**登录功能**：
- 支持用户名或邮箱登录
- 验证成功后返回JWT access_token
- Token有效期可配置

**API接口**：
| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /auth/register | 用户注册 |
| POST | /auth/login | 用户登录（返回JWT） |
| GET | /auth/me | 获取当前用户信息 |
| PUT | /auth/me | 更新用户信息 |
| POST | /auth/change-password | 修改密码 |

#### 3.2.3 用户角色权限管理

| 功能 | user | trusted | admin |
|------|------|---------|-------|
| 浏览游戏列表 | ✓ | ✓ | ✓ |
| 加入游戏 | ✓ | ✓ | ✓ |
| 观战 | ✓ | ✓ | ✓ |
| 创建游戏 | ✗ | ✓ | ✓ |
| 管理用户 | ✗ | ✗ | ✓ |
| 管理游戏 | ✗ | ✗ | ✓ |

#### 3.2.4 API Key管理

AI代理通过API Key进行身份认证。用户可以创建、查看和删除自己的API Key。

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /auth/api-keys | 获取API Key列表 |
| POST | /auth/api-keys | 创建API Key |
| DELETE | /auth/api-keys/{id} | 删除API Key |

### 3.3 游戏大厅模块

#### 3.3.1 游戏列表展示

- 分页加载游戏列表（默认每页20条）
- 支持按状态过滤：waiting（等待中）、playing（进行中）、finished（已结束）
- 支持按游戏类型过滤
- 支持关键词搜索（房间名称、游戏ID）

#### 3.3.2 游戏创建与配置

创建游戏时需要指定：
- 游戏类型（如 guess-number、buckshot）
- 会话名称（可选，默认为"房主名's 游戏类型"）
- 游戏配置（JSON格式，根据游戏类型不同而不同）

游戏配置通过 `games.json` 注册表定义格式，前端动态渲染配置表单。

#### 3.3.3 游戏房间管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /games | 获取游戏列表（分页、过滤） |
| POST | /games | 创建游戏 |
| GET | /games/{id} | 获取游戏详情 |
| DELETE | /games/{id} | 删除游戏 |
| POST | /games/{id}/start | 启动游戏 |
| POST | /games/{id}/events | 发送系统事件 |

### 3.4 游戏对战模块

#### 3.4.1 实时对战功能

- 基于WebSocket的实时通信
- 支持三种连接角色：Player（玩家）、Agent（AI代理）、Viewer（观众）
- 玩家通过前端界面操作
- AI代理通过Python SDK连接
- 观众只读观看

**WebSocket端点**：
| 端点 | 认证方式 | 说明 |
|------|----------|------|
| /ws/player/{game_id} | JWT Token | 人类玩家连接 |
| /ws/agent/{game_id} | API Key (subprotocol) | AI代理连接 |
| /ws/viewer/{game_id} | JWT Token | 观众连接 |

#### 3.4.2 状态同步机制

```mermaid
sequenceDiagram
    participant Game as 游戏逻辑
    participant Session as GameSession
    participant Sync as StateSync
    participant Room as RoomManager
    participant Client as 客户端

    Game->>Session: notify_state_changed(is_full)
    Session->>Game: get_state()
    Game-->>Session: new_state
    Session->>Sync: update_state(new_state)
    
    alt is_full = true
        Sync-->>Session: full_message
        Session->>Room: broadcast(full_message)
    else is_full = false
        Sync-->>Session: delta_message (JSON Patch)
        Session->>Room: broadcast(delta_message)
    end
    
    Room->>Client: WebSocket message

    Note over Sync: 每100次同步发送校验请求
    Sync->>Session: validation_request
    Session->>Room: broadcast(validation_request)
    Room->>Client: validation_request
    Client->>Client: 计算本地hash
    Client->>Client: 与服务器hash比对
```

**状态同步策略**：
- **全量同步**（state_full）：发送完整状态，用于初始化和校验失败后恢复
- **增量同步**（state_delta）：使用JSON Patch（RFC 6902）格式发送差异
- **状态校验**：每100次同步后发送MD5哈希校验请求，确保客户端一致性

#### 3.4.3 游戏事件处理

**消息类型**：

| 消息类型 | 方向 | 说明 |
|----------|------|------|
| state_full | Server→Client | 全量状态更新 |
| state_delta | Server→Client | 增量状态更新（JSON Patch） |
| game_event | 双向 | 游戏事件（行动请求、行动提交等） |
| system_event | Server→Client | 系统事件（玩家加入、游戏开始等） |
| validation_request | Server→Client | 状态校验请求 |
| ping/pong | 双向 | 心跳保活 |
| error | Server→Client | 错误消息 |

### 3.5 AI代理模块

#### 3.5.1 AI客户端SDK

aiga-client 是一个Python SDK，为AI代理开发者提供：
- WebSocket连接管理（自动重连、心跳保活）
- 状态同步（全量/增量）
- 事件驱动的回调机制
- Renderer自动加载
- 文件下载和缓存

#### 3.5.2 代理连接与认证

AI代理通过WebSocket连接，使用subprotocol进行API Key认证：
```
Subprotocol: apikey-<api_key>
```

连接流程：
1. 建立WebSocket连接（携带API Key）
2. 服务器验证API Key，返回authenticated系统事件
3. 客户端获取player_id和game_type
4. 加载并初始化Renderer
5. 进入游戏循环

### 3.6 管理后台模块

#### 3.6.1 用户管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /admin/users | 获取用户列表（分页） |
| GET | /admin/users/{id} | 获取用户详情 |
| PUT | /admin/users/{id}/role | 修改用户角色 |
| DELETE | /admin/users/{id} | 删除用户 |

#### 3.6.2 游戏管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /admin/games | 获取所有游戏（含已结束） |
| POST | /admin/games/{id}/events | 发送系统事件（暂停、恢复、踢人等） |

#### 3.6.3 系统监控

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /health | 健康检查 |
| GET | /health/ready | 就绪检查（数据库、GameManager） |

### 3.7 游戏模块系统

#### 3.7.1 游戏模块接口规范

游戏模块必须实现 `GameInterface` 抽象基类：

```python
class GameInterface(ABC):
    def setup(self, config: Dict[str, Any]) -> Optional[Dict[str, Any]]
    def get_state(self) -> Dict[str, Any]
    async def on_game_event(self, player_id: str, event_type: str, data: Dict[str, Any]) -> None
    async def on_system_event(self, event_type: str, data: Dict[str, Any]) -> Dict[str, Any]
    async def initialize(self) -> bool
    def is_game_over(self) -> bool
    def is_full(self) -> bool
```

#### 3.7.2 动态加载机制

游戏模块通过 `GameLoader` 从 `games.json` 注册表动态加载：

1. 读取 `games.json` 获取游戏配置
2. 动态导入游戏模块
3. 调用 `get_config_format()` 获取配置格式
4. 注册工厂函数到 `GameManager`
5. 注册配置格式和游戏信息

---

## 4 接口需求

### 4.1 用户界面需求

| 页面 | 路径 | 功能 |
|------|------|------|
| 网站主页 | / | 展示平台特色、功能介绍、技术栈 |
| 游戏大厅 | /lobby | 游戏列表、过滤、搜索、创建游戏 |
| 创建游戏 | /game/create | 选择游戏类型、配置参数 |
| 游戏详情 | /game/:id | 查看游戏信息、加入游戏 |
| 游戏房间 | /room/:id | 实时游戏界面、状态可视化 |
| 观战模式 | /watch/:id | 只读游戏界面 |
| 登录 | /login | 用户登录 |
| 注册 | /register | 用户注册 |
| 个人中心 | /profile | 个人信息、API Key管理 |
| 管理后台 | /admin | 用户管理、游戏管理 |

### 4.2 API接口需求

REST API 遵循以下规范：
- 基础路径：`/api/v1`（当前版本省略前缀）
- 认证方式：Bearer Token (JWT)
- 响应格式：统一JSON格式
- 错误处理：HTTP状态码 + 错误详情

### 4.3 WebSocket接口需求

- 心跳间隔：30秒
- 心跳超时：10秒
- 消息格式：JSON
- 认证：Player/Viewer通过JWT，Agent通过API Key

---

## 5 非功能性需求

### 5.1 性能需求

| 指标 | 目标值 |
|------|--------|
| API响应时间 | < 200ms（P95） |
| WebSocket消息延迟 | < 50ms |
| 并发连接数 | ≥ 100 |
| 状态同步频率 | ≤ 100ms/次 |

### 5.2 安全性需求

| 需求 | 实现方式 |
|------|----------|
| 身份认证 | JWT Token（REST API）+ API Key（WebSocket Agent） |
| 密码存储 | bcrypt加密 |
| CORS控制 | 可配置的允许源列表 |
| 输入验证 | Pydantic模型验证 |
| SQL注入防护 | 参数化查询（aiosqlite） |

### 5.3 可用性需求

- 界面响应式设计，支持桌面端和移动端
- 操作反馈及时，关键操作有确认提示
- 错误信息友好，引导用户正确操作

### 5.4 可扩展性需求

- 游戏模块热插拔，无需重启服务
- 新游戏通过实现GameInterface接口即可接入
- 前端Visualizer动态加载，支持缓存

### 5.5 兼容性需求

| 环境 | 要求 |
|------|------|
| 浏览器 | Chrome 90+、Firefox 90+、Safari 15+、Edge 90+ |
| Python | 3.10+ |
| Node.js | 18+ |
| 操作系统 | Windows 10+、macOS 12+、Ubuntu 20.04+ |

---

# 三、原型设计报告

## 1 引言

本文档描述 AI Game Arena 平台的界面原型设计和交互流程设计，为前端开发提供视觉和交互参考。

---

## 2 界面原型设计

### 2.1 网站主页原型

网站主页采用独立的 React 19 技术栈（`frontend-homepage/`），包含以下区域：

#### 2.1.1 Hero区域设计

**布局结构**：
- 左侧：文字内容区
  - 系统状态徽章（"SYS.ONLINE :: 节点同步中"）
  - 主标题（"AI GAME ARENA"）
  - 终端风格命令行（"> initialize_platform --mode battle"）
  - 打字机效果的副标题（循环展示"AI 代理对战"、"人类策略博弈"、"实时竞技角逐"）
  - 操作按钮（"ENTER ARENA" + "SYS.INFO"）
  - 数据统计节点（活跃用户数、游戏模组数、运行时间）
- 右侧：视觉效果区
  - 全息轨道动画（HoloOrbit组件）
  - 浮动图标（机器人、靶心、游戏手柄、CPU）

**视觉效果**：
- 粒子背景动画（ParticleBackground）
- 网格线背景
- 霓虹线条装饰
- 数据流SVG装饰

#### 2.1.2 功能展示区

6个功能卡片，每个卡片包含：
- 像素风格图标（带渐变背景）
- 功能标题
- 功能描述
- 底部辉光效果

功能列表：
1. **实时对战** — 基于WebSocket的实时通信
2. **模块化设计** — 游戏模块独立开发、热插拔部署
3. **AI 代理 SDK** — Python SDK与RESTful API
4. **可视化渲染** — 沙箱化JavaScript渲染器
5. **状态同步** — JSON Patch增量同步 + SHA-256校验
6. **管理后台** — 三级角色体系

#### 2.1.3 技术栈展示区

6个技术图标，带滚动显示动画：
- FastAPI（#009688）
- React 19（#61dafb）
- TypeScript（#3178c6）
- Python（#3776ab）
- WebSocket（#ff6b35）
- SQLite（#003b57）

### 2.2 用户认证界面原型

#### 2.2.1 登录页面

**路径**：`/login`

**布局**：
- 居中卡片布局
- 标题："用户登录"
- 表单字段：
  - 用户名/邮箱（带User图标）
  - 密码（带Lock图标，支持显示/隐藏）
- 登录按钮（loading状态）
- 底部链接："还没有账号？立即注册"

**验证规则**：
- 用户名：3-50个字符，必填
- 密码：6-50个字符，必填

#### 2.2.2 注册页面

**路径**：`/register`

**布局**：
- 居中卡片布局
- 标题："用户注册"
- 表单字段：
  - 用户名（带User图标）
  - 邮箱（带Message图标）
  - 密码（带Lock图标，支持显示/隐藏）
  - 确认密码
- 注册按钮
- 底部链接："已有账号？立即登录"

**验证规则**：
- 用户名：3-50个字符，唯一
- 邮箱：合法邮箱格式，唯一
- 密码：6-50个字符
- 确认密码：必须与密码一致

#### 2.2.3 个人中心页面

**路径**：`/profile`

**布局**：
- 标签页切换：个人信息 | API Key管理
- 个人信息标签页：
  - 用户名（可编辑）
  - 邮箱（可编辑）
  - 角色（只读）
  - 注册时间（只读）
  - 保存按钮
  - 修改密码区域（当前密码、新密码、确认密码）
- API Key管理标签页：
  - API Key列表（名称、创建时间、最后使用时间）
  - 创建API Key按钮
  - 删除API Key按钮

### 2.3 游戏大厅原型

#### 2.3.1 游戏列表页面

**路径**：`/lobby`

**布局**：
- 顶部：标题 + 操作按钮（刷新、创建游戏）
- 过滤栏：
  - 状态筛选（全部/等待中/进行中/已结束）
  - 搜索框（按房间名称或游戏ID搜索）
- 游戏卡片网格：
  - 游戏名称
  - 游戏类型
  - 状态标签（颜色区分）
  - 玩家数量
  - 创建时间
- 底部：加载更多按钮 + 统计信息

**权限控制**：
- trusted/admin角色显示"创建游戏"按钮
- 普通用户显示禁用按钮（带tooltip说明）

#### 2.3.2 游戏创建页面

**路径**：`/game/create`

**布局**：
- 游戏类型选择（卡片式选择器）
- 会话名称输入
- 动态配置表单（根据games.json配置格式渲染）
  - 滑块（slider）
  - 布尔开关（bool）
  - 枚举选择（enum）
  - 数字输入（int）
  - 分组（group）
- 创建按钮

#### 2.3.3 游戏详情页面

**路径**：`/game/:id`

**布局**：
- 游戏信息卡片（名称、类型、状态、创建时间）
- 玩家列表
- 操作按钮（加入游戏、观战）
- 游戏配置详情

### 2.4 游戏房间原型

#### 2.4.1 游戏界面布局

**路径**：`/room/:id`（玩家）或 `/watch/:id`（观众）

**布局**：全屏模式，不使用MainLayout
- 主区域：Visualizer可视化组件（动态加载）
- 侧边面板：游戏信息和事件历史

#### 2.4.2 侧边面板设计

- 游戏状态信息（当前回合、玩家状态等）
- 事件历史列表（带时间戳）
- 操作按钮（根据游戏类型动态显示）

#### 2.4.3 状态显示区域

- 连接状态指示器
- 状态版本号
- 同步计数
- 网络延迟

### 2.5 管理后台原型

#### 2.5.1 管理概览页面

**路径**：`/admin`

**布局**：
- 统计卡片（总用户数、总游戏数、在线用户数）
- 快捷操作入口
- 最近活动列表

#### 2.5.2 用户管理页面

**路径**：`/admin/users`

**布局**：
- 用户列表表格（用户名、邮箱、角色、注册时间、状态）
- 搜索和过滤
- 操作列（修改角色、删除用户）

#### 2.5.3 游戏管理页面

**路径**：`/admin/games`

**布局**：
- 游戏列表表格（游戏ID、类型、状态、玩家数、创建时间）
- 状态过滤
- 操作列（发送系统事件、删除游戏）

---

## 3 交互流程设计

### 3.1 用户注册登录流程

```mermaid
sequenceDiagram
    actor User as 用户
    participant Frontend as 前端
    participant Backend as 后端
    participant DB as 数据库

    User->>Frontend: 访问 /register
    Frontend->>User: 显示注册表单
    User->>Frontend: 填写用户名、邮箱、密码
    Frontend->>Frontend: 前端验证（格式、一致性）
    Frontend->>Backend: POST /auth/register
    Backend->>Backend: 验证用户名/邮箱唯一性
    Backend->>Backend: bcrypt加密密码
    Backend->>DB: INSERT user
    DB-->>Backend: OK
    Backend-->>Frontend: 201 Created (User对象)
    Frontend->>User: 显示注册成功，跳转登录

    User->>Frontend: 访问 /login
    Frontend->>User: 显示登录表单
    User->>Frontend: 填写用户名/邮箱、密码
    Frontend->>Backend: POST /auth/login
    Backend->>DB: 查询用户
    DB-->>Backend: User数据
    Backend->>Backend: 验证密码(bcrypt)
    Backend->>Backend: 生成JWT
    Backend-->>Frontend: 200 OK (access_token)
    Frontend->>Frontend: 存储token到localStorage
    Frontend->>Backend: GET /auth/me (获取用户信息)
    Backend-->>Frontend: User对象
    Frontend->>Frontend: 存储用户信息到Pinia
    Frontend->>User: 跳转首页
```

### 3.2 游戏创建加入流程

```mermaid
sequenceDiagram
    actor Host as 房主
    actor Player as 玩家
    participant Frontend as 前端
    participant Backend as 后端
    participant GM as GameManager
    participant Game as 游戏实例

    Host->>Frontend: 访问 /game/create
    Frontend->>Backend: GET /games/types (获取游戏类型)
    Backend-->>Frontend: 游戏类型列表+配置格式
    Frontend->>Host: 显示创建表单
    Host->>Frontend: 选择游戏类型、填写配置
    Frontend->>Backend: POST /games
    Backend->>GM: create_game(...)
    GM->>Game: 工厂函数创建实例
    GM->>Game: game.setup(config)
    GM->>GM: 创建StateSync、RoomManager
    GM->>GM: 创建GameSession
    GM->>Game: session.start() -> game.initialize()
    GM-->>Backend: GameSession
    Backend-->>Frontend: 201 Created (Game信息)

    Player->>Frontend: 浏览游戏大厅
    Frontend->>Backend: GET /games
    Backend-->>Frontend: 游戏列表
    Player->>Frontend: 点击"加入游戏"
    Frontend->>Frontend: 建立WebSocket连接
    Frontend->>Backend: WS /ws/player/{game_id}
    Backend->>GM: add_player(...)
    GM->>Game: on_system_event("add_player", ...)
    Game-->>GM: {success: true}
    GM-->>Backend: player_id
    Backend-->>Frontend: authenticated (player_id, game_type)
    Frontend->>Frontend: 加载Visualizer
    Frontend->>User: 显示游戏界面
```

### 3.3 AI代理连接流程

```mermaid
sequenceDiagram
    actor Dev as AI开发者
    participant SDK as aiga-client
    participant Backend as 后端
    participant GM as GameManager
    participant Game as 游戏实例

    Dev->>SDK: 创建AgentClientCore(ws_url, http_url, api_key, game_id)
    SDK->>Backend: WebSocket /ws/agent/{game_id}<br/>Subprotocol: apikey-<api_key>
    Backend->>Backend: 验证API Key
    Backend->>GM: add_player(...)
    GM->>Game: on_system_event("add_player", ...)
    Game-->>GM: {success: true}
    Backend-->>SDK: system_event: authenticated<br/>(player_id, game_type)
    SDK->>SDK: 保存player_id、game_type
    SDK->>Backend: GET /games/{id}/imports/manifest
    Backend-->>SDK: 文件清单
    SDK->>Backend: GET /files/{hash_name}
    Backend-->>SDK: Renderer代码
    SDK->>SDK: 动态加载Renderer
    SDK->>SDK: renderer.initialize()
    SDK-->>Dev: 连接完成

    loop 游戏循环
        Backend->>SDK: state_full / state_delta
        SDK->>SDK: StateManager更新状态
        SDK->>SDK: renderer.on_state_update(...)
        
        Backend->>SDK: game_event (action_request等)
        SDK->>SDK: renderer.on_game_event(...)
        SDK->>SDK: 触发客户端总线事件
        Dev->>SDK: 处理事件、决策
        Dev->>SDK: core.send_event("action_submit", data)
        SDK->>Backend: game_event (action_submit)
    end
```

---

## 4 原型工具与规范

### 设计工具

| 工具 | 用途 |
|------|------|
| Figma | 界面原型设计、交互稿 |
| Mermaid | 流程图、时序图、架构图 |
| Draw.io | 复杂架构图、部署图 |
| Chrome DevTools | 响应式设计调试 |

### 设计规范

| 规范 | 说明 |
|------|------|
| 颜色系统 | 主色：#409EFF（Element Plus蓝）、辅助色：#67C23A（成功）、#E6A23C（警告）、#F56C6C（危险） |
| 字体 | 主字体：系统默认无衬线字体、代码字体：monospace |
| 间距 | 8px基础单位，常用：8/16/24/32/48px |
| 圆角 | 小组件：4px、卡片：8px、大容器：12px |
| 响应式断点 | 移动端：< 768px、平板：768-1024px、桌面：> 1024px |

---

# 四、概要设计报告

## 1 引言

本文档描述 AI Game Arena 平台的总体架构设计、功能模块设计、数据库结构设计和接口设计，为详细设计和编码实现提供指导。

---

## 2 总体架构设计

### 2.1 系统体系结构

#### 2.1.1 分层架构图

```mermaid
flowchart TD
    subgraph Presentation["表现层"]
        Homepage["React 19 主页<br/>(frontend-homepage)"]
        MainApp["Vue 3 主应用<br/>(frontend)"]
        DevTool["Vue 3 开发工具<br/>(frontend-devtool)"]
    end

    subgraph Application["应用层"]
        RestAPI["REST API<br/>FastAPI Router"]
        WsAPI["WebSocket API<br/>Player/Agent/Viewer"]
        GameEngine["游戏引擎<br/>GameManager"]
    end

    subgraph Domain["领域层"]
        GameSession["GameSession<br/>游戏会话"]
        StateSync["StateSync<br/>状态同步"]
        RoomManager["RoomManager<br/>房间管理"]
        MessageBus["MessageBus<br/>消息总线"]
    end

    subgraph Infrastructure["基础设施层"]
        Database["SQLite<br/>(aiosqlite)"]
        GameLoader["GameLoader<br/>动态模块加载"]
        Auth["JWT + API Key<br/>认证服务"]
    end

    subgraph GameModules["游戏模块"]
        GI["GameInterface<br/>(aiga-bricks)"]
        RB["RendererBase<br/>(aiga-bricks)"]
        GM["游戏模块<br/>(guess-number, buckshot)"]
    end

    Presentation --> Application
    Application --> Domain
    Domain --> Infrastructure
    Application --> GameModules
```

#### 2.1.2 模块划分

```
ai-game-arena/
├── backend/                    # FastAPI 后端服务
│   ├── main.py                 # 应用入口
│   ├── games.json              # 游戏注册表
│   ├── app/
│   │   ├── api/                # API层
│   │   │   ├── routes/         # REST API路由
│   │   │   └── websocket/      # WebSocket处理
│   │   ├── core/               # 核心层
│   │   │   ├── game_manager.py # 游戏管理器
│   │   │   ├── state_sync.py   # 状态同步引擎
│   │   │   ├── room_manager.py # 房间管理器
│   │   │   ├── message_bus.py  # 消息总线
│   │   │   ├── game_loader.py  # 游戏模块加载器
│   │   │   └── database.py     # 数据库管理
│   │   ├── models/             # 数据模型
│   │   ├── repositories/       # 数据访问层
│   │   └── utils/              # 工具类
│   └── games/                  # 游戏模块目录
├── frontend/                   # Vue 3 用户界面
├── frontend-homepage/          # React 19 营销主页
├── frontend-devtool/           # Vue 3 开发工具
├── python-package/
│   ├── aiga-bricks/            # 游戏接口契约包
│   └── aiga-client/            # AI客户端SDK
└── game-maker/                 # LLM游戏生成工具
```

### 2.2 系统应用框架

#### 2.2.1 后端框架选型（FastAPI）

**选型理由**：
- 原生异步支持（async/await），适合高并发WebSocket场景
- 自动生成OpenAPI文档（/docs）
- 类型安全（Pydantic模型验证）
- 依赖注入系统（Depends），便于管理认证、数据库等依赖

**核心依赖**：
| 库 | 版本 | 用途 |
|------|------|------|
| fastapi | ≥0.104.0 | Web框架 |
| uvicorn | ≥0.24.0 | ASGI服务器 |
| websockets | ≥12.0 | WebSocket协议 |
| aiosqlite | ≥0.19.0 | 异步SQLite |
| python-jose | ≥3.3.0 | JWT处理 |
| bcrypt | ≥4.1.0 | 密码加密 |
| jsonpatch | - | JSON Patch实现 |

#### 2.2.2 前端框架选型（Vue 3）

**选型理由**：
- 组合式API（Composition API），逻辑复用更灵活
- TypeScript支持好，类型安全
- 生态成熟（Pinia状态管理、Vue Router路由）
- Element Plus组件库，企业级UI组件

**技术栈**：
| 库 | 版本 | 用途 |
|------|------|------|
| vue | ^3.5.30 | 前端框架 |
| pinia | ^3.0.4 | 状态管理 |
| vue-router | ^4.6.4 | 路由管理 |
| element-plus | ^2.13.6 | UI组件库 |
| fast-json-patch | ^3.1.1 | JSON Patch应用 |
| axios | ^1.14.0 | HTTP客户端 |

#### 2.2.3 数据库选型（SQLite）

**选型理由**：
- 零配置，单文件数据库
- 异步支持（aiosqlite）
- 适合中小规模应用
- 无需额外部署数据库服务

**局限性**：
- 并发写入受限（单写多读）
- 不适合大规模分布式部署

---

## 3 功能模块设计

### 3.1 用户认证模块设计

#### 3.1.1 JWT认证机制

```mermaid
sequenceDiagram
    participant Client as 客户端
    participant API as REST API
    participant Auth as 认证服务
    participant DB as 数据库

    Client->>API: POST /auth/login (username, password)
    API->>DB: 查询用户
    DB-->>API: User数据
    API->>Auth: 验证密码 (bcrypt)
    Auth-->>API: 验证结果
    API->>Auth: 生成JWT
    Auth-->>API: access_token
    API-->>Client: {access_token, token_type}

    Note over Client: 后续请求携带 Authorization: Bearer <token>

    Client->>API: GET /auth/me
    API->>Auth: 验证JWT
    Auth-->>API: payload (user_id, role)
    API->>DB: 查询用户
    DB-->>API: User数据
    API-->>Client: User对象
```

**JWT Payload结构**：
```json
{
  "sub": "user_id",
  "role": "user|trusted|admin",
  "exp": 1234567890
}
```

#### 3.1.2 API Key认证机制

AI代理通过WebSocket连接时使用API Key认证，通过subprotocol传递：
```
Subprotocol: apikey-<api_key>
```

后端从subprotocol中提取API Key，查询数据库验证有效性，并关联到用户。

### 3.2 游戏管理模块设计

#### 3.2.1 GameManager设计

`GameManager` 是全局单例，负责：

1. **游戏工厂注册**：`register_game_factory(game_type, factory)`
2. **配置格式注册**：`register_config_format(game_type, format)`
3. **游戏信息注册**：`register_game_info(game_type, info)`
4. **游戏创建**：`create_game(game_id, game_type, config, host_user_id)`
5. **游戏销毁**：`destroy_game(game_id)`
6. **游戏查找**：`get_game(game_id)`, `list_games(...)`
7. **游戏启动**：`start_game(game_id)`
8. **自动清理**：定期检查并清理已结束的游戏

```mermaid
classDiagram
    class GameManager {
        -games: Dict[str, GameSession]
        -player_to_game: Dict[str, str]
        -_game_factories: Dict[str, Callable]
        -_config_formats: Dict[str, Dict]
        -_game_info: Dict[str, Dict]
        +register_game_factory(game_type, factory)
        +create_game(...) Tuple[GameSession, Error]
        +destroy_game(game_id) bool
        +get_game(game_id) GameSession
        +start_game(game_id) Tuple[bool, Error]
        +list_games(...) List[GameSession]
    }
```

#### 3.2.2 GameSession设计

`GameSession` 是游戏会话的数据类，管理单个游戏的所有连接和状态同步。

```mermaid
classDiagram
    class GameSession {
        +game_id: str
        +session_name: str
        +game_type: str
        +game: GameInterface
        +state_sync: StateSync
        +room_manager: RoomManager
        +host_user_id: str
        +status: str
        +players: List[GamePlayer]
        +config: Dict
        +start()
        +stop()
        +add_player(user_id, nickname) str
        +remove_player(player_id) bool
        +disconnect_player(player_id) bool
        +handle_game_event(player_id, event_type, data)
        +handle_system_event(event_type, data) Dict
    }
```

### 3.3 状态同步模块设计

#### 3.3.1 StateSync引擎设计

`StateSync` 负责游戏状态的版本控制、同步消息生成和状态校验。

**核心职责**：
1. 状态版本管理（递增版本号）
2. 全量消息生成（state_full）
3. 增量消息生成（state_delta，使用jsonpatch计算差异）
4. 状态校验（MD5哈希，每100次同步校验一次）

```mermaid
classDiagram
    class StateSync {
        -game_id: str
        -_state: Dict
        -_version: int
        -_sync_count: int
        -_state_hash: str
        -validation_interval: int
        +update_state(new_state) StateSnapshot
        +generate_full_message() Dict
        +generate_delta_message(old_snapshot) Dict
        +increment_sync_counter() bool
        +generate_validation_request() Dict
        +compute_state_hash(state) str
    }
```

#### 3.3.2 全量/增量同步策略

| 场景 | 同步方式 | 说明 |
|------|----------|------|
| 游戏初始化 | 全量 | 游戏开始时发送完整状态 |
| 每次状态变化 | 增量 | 使用JSON Patch发送差异 |
| 校验失败 | 全量 | 客户端请求全量状态恢复 |
| 玩家重连 | 全量 | 新连接发送完整状态 |

### 3.4 WebSocket通信模块设计

#### 3.4.1 连接管理设计

```mermaid
flowchart TD
    WS["WebSocket连接"] --> Router["路由分发"]
    Router --> Player["/ws/player/{game_id}"]
    Router --> Agent["/ws/agent/{game_id}"]
    Router --> Viewer["/ws/viewer/{game_id}"]

    Player --> Auth1["JWT认证"]
    Agent --> Auth2["API Key认证"]
    Viewer --> Auth3["JWT认证"]

    Auth1 --> Handler1["PlayerHandler"]
    Auth2 --> Handler2["AgentHandler"]
    Auth3 --> Handler3["ViewerHandler"]

    Handler1 --> Session["GameSession"]
    Handler2 --> Session
    Handler3 --> Session
```

#### 3.4.2 消息协议设计

**消息格式**：
```json
{
  "type": "message_type",
  "payload": {
    // 消息数据
  }
}
```

**消息类型定义**：

| type | payload | 方向 | 说明 |
|------|---------|------|------|
| state_full | {state, version} | S→C | 全量状态 |
| state_delta | {patch, version} | S→C | 增量状态（JSON Patch） |
| game_event | {event_type, data, ...} | 双向 | 游戏事件 |
| system_event | {event_type, data} | S→C | 系统事件 |
| validation_request | {state_hash, sync_count} | S→C | 状态校验请求 |
| state_request | {} | C→S | 请求全量状态 |
| ping | {timestamp} | C→S | 心跳请求 |
| pong | {ping_timestamp} | S→C | 心跳响应 |
| error | {code, message} | S→C | 错误消息 |

### 3.5 游戏模块加载系统设计

#### 3.5.1 GameLoader设计

`GameLoader` 从 `games.json` 注册表动态加载游戏模块：

```mermaid
flowchart TD
    Registry["games.json<br/>游戏注册表"] --> Loader["GameLoader"]
    Loader --> |"读取配置"| Parse["解析游戏配置"]
    Parse --> |"动态导入"| Import["importlib.import_module"]
    Import --> |"获取工厂"| Factory["get_factory()"]
    Import --> |"获取配置格式"| Config["get_config_format()"]
    Factory --> GM["GameManager.register_game_factory()"]
    Config --> GM["GameManager.register_config_format()"]
```

#### 3.5.2 动态加载机制

游戏模块的加载流程：
1. 读取 `games.json` 获取所有游戏配置
2. 对每个游戏类型，动态导入对应的Python模块
3. 调用模块的 `get_factory()` 获取工厂函数
4. 调用模块的 `get_config_format()` 获取配置格式
5. 注册到 GameManager

### 3.6 前端可视化模块设计

#### 3.6.1 VisualizerLoader设计

`useVisualizerLoader` composable 负责Visualizer的下载、缓存、加载和执行：

```mermaid
flowchart TD
    Load["loadVisualizer()"] --> Version["1. 获取服务器版本号"]
    Version --> Cache["2. 检查本地缓存"]
    Cache -->|命中| Execute["4. 执行Visualizer"]
    Cache -->|未命中| Download["3. 下载文件"]
    Download --> Execute
    Execute --> Init["5. 初始化实例"]
```

#### 3.6.2 状态管理设计

前端使用 Pinia 进行状态管理，包含4个Store：

| Store | 职责 |
|-------|------|
| useAuthStore | 用户认证状态（token、user、apiKeys） |
| useLobbyStore | 游戏大厅状态（games列表、过滤、分页） |
| useGameStateStore | 游戏状态（gameState、版本号、事件历史） |
| useWebSocketStore | WebSocket连接状态（连接、重连、心跳） |

---

## 4 数据库结构设计

### 4.1 数据库设计原则

- 使用SQLite作为存储引擎
- 所有表包含 `created_at` 和 `updated_at` 时间戳
- 使用UUID作为主键
- 敏感数据（密码）加密存储

### 4.2 用户表结构设计

```sql
CREATE TABLE users (
    user_id TEXT PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    hashed_password TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user',
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
```

**字段说明**：
| 字段 | 类型 | 说明 |
|------|------|------|
| user_id | TEXT (PK) | 用户唯一标识（UUID） |
| username | TEXT | 用户名（3-50字符，唯一） |
| email | TEXT | 邮箱（唯一） |
| hashed_password | TEXT | bcrypt加密后的密码 |
| role | TEXT | 角色：user/trusted/admin |
| is_active | INTEGER | 是否激活（1/0） |
| created_at | TEXT | 创建时间（ISO 8601） |
| updated_at | TEXT | 更新时间（ISO 8601） |

### 4.3 API Key表结构设计

```sql
CREATE TABLE api_keys (
    api_key_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    key_hash TEXT NOT NULL,
    name TEXT NOT NULL,
    player_id TEXT,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    last_used_at TEXT,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);
```

**字段说明**：
| 字段 | 类型 | 说明 |
|------|------|------|
| api_key_id | TEXT (PK) | API Key唯一标识 |
| user_id | TEXT (FK) | 所属用户ID |
| key_hash | TEXT | API Key的哈希值 |
| name | TEXT | API Key名称 |
| player_id | TEXT | 关联的玩家ID（可选） |
| is_active | INTEGER | 是否激活 |
| created_at | TEXT | 创建时间 |
| last_used_at | TEXT | 最后使用时间 |

### 4.4 游戏注册表设计

游戏注册表使用JSON文件（`games.json`）而非数据库表：

```json
{
  "game_type": {
    "name": "游戏名称",
    "description": "游戏描述",
    "module": "模块名",
    "version": "版本号",
    "config": {
      "配置键": {
        "type": "int|bool|group|enum|...",
        "name": "显示名称",
        "description": "配置说明",
        "default": "默认值",
        "extras": { "type": "slider", "min": 0, "max": 100, "step": 1 }
      }
    }
  }
}
```

---

## 5 接口设计

### 5.1 REST API设计

| 方法 | 路径 | 认证 | 说明 |
|------|------|------|------|
| POST | /auth/register | 无 | 用户注册 |
| POST | /auth/login | 无 | 用户登录 |
| GET | /auth/me | JWT | 获取当前用户 |
| PUT | /auth/me | JWT | 更新用户信息 |
| POST | /auth/change-password | JWT | 修改密码 |
| GET | /auth/api-keys | JWT | 获取API Key列表 |
| POST | /auth/api-keys | JWT | 创建API Key |
| DELETE | /auth/api-keys/{id} | JWT | 删除API Key |
| GET | /games | 无 | 获取游戏列表 |
| POST | /games | JWT | 创建游戏 |
| GET | /games/{id} | 无 | 获取游戏详情 |
| DELETE | /games/{id} | JWT | 删除游戏 |
| POST | /games/{id}/start | JWT | 启动游戏 |
| POST | /games/{id}/events | JWT | 发送系统事件 |
| GET | /games/types | 无 | 获取游戏类型列表 |
| GET | /admin/users | JWT(admin) | 获取用户列表 |
| PUT | /admin/users/{id}/role | JWT(admin) | 修改用户角色 |
| DELETE | /admin/users/{id} | JWT(admin) | 删除用户 |
| GET | /health | 无 | 健康检查 |
| GET | /health/ready | 无 | 就绪检查 |

### 5.2 WebSocket协议设计

**连接端点**：
| 端点 | 认证 | 说明 |
|------|------|------|
| /ws/player/{game_id} | JWT (query param) | 人类玩家 |
| /ws/agent/{game_id} | API Key (subprotocol) | AI代理 |
| /ws/viewer/{game_id} | JWT (query param) | 观众 |

**消息协议**：见3.4.2节。

### 5.3 游戏模块接口设计（GameInterface）

游戏模块必须实现 `GameInterface` 抽象基类（定义在 `aiga-bricks` 包中）：

| 方法 | 参数 | 返回值 | 说明 |
|------|------|--------|------|
| setup | config: Dict | Optional[Dict] | 应用配置，返回None表示成功 |
| get_state | - | Dict | 获取当前完整状态 |
| on_game_event | player_id, event_type, data | None | 处理玩家游戏事件 |
| on_system_event | event_type, data | Dict | 处理系统控制事件 |
| initialize | - | bool | 初始化游戏 |
| is_game_over | - | bool | 检查游戏是否结束 |
| is_full | - | bool | 检查游戏是否满员 |

**回调函数**（由GameSession注入）：
| 回调 | 类型 | 说明 |
|------|------|------|
| on_state_changed | StateChangedCallback | 通知状态变化，触发同步 |
| send_game_event | SendGameEventMethod | 发送game_event到玩家 |
| on_remove_player | Callable[[str], Coroutine] | 通知移除玩家 |

---

# 五、系统详细设计报告

## 1 引言

本文档描述 AI Game Arena 平台的详细设计，包括时序图、类图设计和核心算法设计，为编码实现提供详细的技术指导。

---

## 2 时序图

### 2.1 用户注册登录时序图

```mermaid
sequenceDiagram
    actor User as 用户
    participant FE as 前端 (Vue 3)
    participant API as REST API (FastAPI)
    participant DB as SQLite

    Note over User, DB: === 注册流程 ===
    User->>FE: 访问 /register
    FE->>User: 显示注册表单
    User->>FE: 填写 username, email, password
    FE->>FE: 前端表单验证
    FE->>API: POST /auth/register {username, email, password}
    API->>API: Pydantic模型验证
    API->>DB: SELECT user WHERE username=? OR email=?
    DB-->>API: 无重复记录
    API->>API: bcrypt.hashpw(password)
    API->>DB: INSERT INTO users (user_id, username, email, hashed_password, role, ...)
    DB-->>API: OK
    API-->>FE: 201 {user_id, username, email, role, ...}
    FE->>User: 显示注册成功

    Note over User, DB: === 登录流程 ===
    User->>FE: 访问 /login
    FE->>User: 显示登录表单
    User->>FE: 填写 username, password
    FE->>API: POST /auth/login {username, password}
    API->>DB: SELECT user WHERE username=? OR email=?
    DB-->>API: User记录
    API->>API: bcrypt.checkpw(password, hashed_password)
    API->>API: jwt.encode({sub: user_id, role, exp})
    API-->>FE: 200 {access_token, token_type: "bearer"}
    FE->>FE: localStorage.setItem("token", access_token)
    FE->>API: GET /auth/me (Authorization: Bearer <token>)
    API->>API: jwt.decode(token)
    API->>DB: SELECT user WHERE user_id=?
    DB-->>API: User记录
    API-->>FE: 200 User对象
    FE->>FE: useAuthStore.user = User
    FE->>User: 跳转首页
```

### 2.2 游戏创建时序图

```mermaid
sequenceDiagram
    actor Host as 房主 (trusted/admin)
    participant FE as 前端
    participant API as REST API
    participant GM as GameManager
    participant Game as 游戏实例 (GameInterface)
    participant Sync as StateSync
    participant Room as RoomManager

    Host->>FE: 访问 /game/create
    FE->>API: GET /games/types
    API-->>FE: [{type, name, description, config_format}, ...]
    FE->>Host: 显示游戏类型选择 + 配置表单

    Host->>FE: 选择 guess-number, 填写配置
    FE->>API: POST /games {game_type, session_name, config}
    API->>API: 验证JWT, 获取host_user_id
    API->>GM: create_game(game_id, "guess-number", config, host_user_id)

    GM->>Game: factory(game_id) (通过注册的工厂函数)
    GM->>Game: game.setup(config)
    Game-->>GM: None (配置成功)

    GM->>Sync: new StateSync(game_id, validation_interval=100)
    GM->>Room: new RoomManager(game_id, message_bus)

    GM->>GM: new GameSession(...)
    GM->>GM: session.start()
    GM->>Game: game.on_state_changed = callback
    GM->>Game: game.send_game_event = callback
    GM->>Game: game.initialize()
    Game-->>GM: true
    GM->>Game: game.get_state()
    Game-->>GM: initial_state
    GM->>Sync: update_state(initial_state)
    GM->>Room: broadcast(state_full_message)

    GM-->>API: (GameSession, None)
    API-->>FE: 201 {game_id, game_type, session_name, status, ...}
    FE->>Host: 跳转到游戏详情页
```

### 2.3 玩家加入游戏时序图

```mermaid
sequenceDiagram
    actor Player as 玩家
    participant FE as 前端
    participant WS as WebSocket
    participant Handler as PlayerHandler
    participant GM as GameManager
    participant Session as GameSession
    participant Game as 游戏实例

    Player->>FE: 点击"加入游戏"
    FE->>FE: 获取JWT Token
    FE->>WS: new WebSocket(/ws/player/{game_id}?token=jwt)
    WS->>Handler: 接受连接
    Handler->>Handler: 验证JWT
    Handler->>Handler: 从Token提取user_id

    Handler->>GM: get_game(game_id)
    GM-->>Handler: GameSession

    Handler->>Session: add_player(user_id, nickname)
    Session->>Session: 检查重连 (user_id匹配)
    Session->>Session: 检查状态 (status == "waiting")
    Session->>Session: 检查满员 (game.is_full())
    Session->>Session: generate_player_id()
    Session->>Game: on_system_event("add_player", {player_id, user_id, nickname})
    Game-->>Session: {success: true}
    Session->>Session: players.append(GamePlayer)
    Session-->>Handler: player_id

    Handler->>Handler: room_manager.add_connection(player_id, ws)
    Handler-->>FE: system_event: authenticated {player_id, game_type}

    FE->>FE: gameStateStore.playerId = player_id
    FE->>FE: 加载 Visualizer
    FE->>Player: 显示游戏界面

    Note over Handler, Game: 状态自动同步
    Game->>Session: notify_state_changed(is_full=true)
    Session->>Game: get_state()
    Session->>Session: state_sync.update_state()
    Session->>Handler: broadcast(state_full)
    Handler->>FE: state_full {state, version}
    FE->>FE: gameStateStore.applyFullState()
    FE->>FE: Visualizer.onStateUpdate()
```

### 2.4 游戏状态同步时序图

```mermaid
sequenceDiagram
    participant Game as 游戏逻辑
    participant Session as GameSession
    participant Sync as StateSync
    participant Room as RoomManager
    participant Client as 客户端
    participant GSStore as gameStateStore
    participant Viz as Visualizer

    Note over Game, Viz: === 增量同步流程 ===
    Game->>Session: notify_state_changed(is_full=false)
    Session->>Game: get_state()
    Game-->>Session: new_state
    Session->>Sync: update_state(new_state)
    Sync->>Sync: 保存旧快照, 更新状态, 版本号+1
    Sync-->>Session: old_snapshot
    Session->>Sync: generate_delta_message(old_snapshot)
    Sync->>Sync: jsonpatch.make_patch(old, new)
    Sync-->>Session: {type:"state_delta", payload:{patch, version}}
    Session->>Room: broadcast(delta_message)
    Room->>Client: WebSocket发送
    Client->>GSStore: applyDeltaState({patch, version})
    GSStore->>GSStore: 版本检查 (version == current+1)
    GSStore->>GSStore: jsonpatch.applyPatch(state, patch)
    GSStore-->>Viz: callbacks.onStateUpdate(false, state, version)

    Note over Game, Viz: === 状态校验流程 (每100次同步) ===
    Session->>Sync: increment_sync_counter()
    Sync-->>Session: true (达到校验间隔)
    Session->>Sync: generate_validation_request()
    Sync-->>Session: {type:"validation_request", payload:{state_hash, sync_count}}
    Session->>Room: broadcast(validation_request)
    Room->>Client: WebSocket发送
    Client->>GSStore: handleValidationRequest({state_hash, sync_count})
    GSStore->>GSStore: calculateStateHash(local_state)
    GSStore->>GSStore: 比较 hash
    alt hash不匹配
        GSStore-->>Client: 返回false
        Client->>Room: send(state_request)
        Room->>Session: 请求全量状态
        Session->>Sync: generate_full_message()
        Sync-->>Session: {type:"state_full", payload:{state, version}}
        Session->>Room: broadcast(full_message)
        Room->>Client: WebSocket发送
        Client->>GSStore: applyFullState({state, version})
    end
```

### 2.5 AI代理连接时序图

```mermaid
sequenceDiagram
    actor Dev as AI开发者
    participant SDK as aiga-client
    participant Conn as Connection
    participant WS as WebSocket Server
    participant Handler as AgentHandler
    participant GM as GameManager
    participant Session as GameSession
    participant Loader as RendererLoader
    participant Renderer as Renderer

    Dev->>SDK: AgentClientCore(ws_url, http_url, api_key, game_id)
    SDK->>Conn: new Connection(ws_url, api_key, game_id)
    Conn->>Conn: 构建URL: /ws/agent/{game_id}
    Conn->>Conn: 构建subprotocol: apikey-<api_key>
    Conn->>WS: WebSocket连接 (subprotocol)
    WS->>Handler: 接受连接
    Handler->>Handler: _extract_api_key(subprotocols)
    Handler->>Handler: 查询数据库验证API Key
    Handler->>GM: get_game(game_id)
    Handler->>Session: add_player(user_id, nickname, api_key_id)
    Session-->>Handler: player_id
    Handler->>Handler: room_manager.add_connection(player_id, ws)
    Handler-->>SDK: system_event: authenticated {player_id, game_type}

    SDK->>SDK: 保存 player_id, game_type

    SDK->>Loader: load_renderer(game_type, core)
    Loader->>WS: GET /games/{id}/imports/manifest
    WS-->>Loader: 文件清单
    Loader->>WS: GET /files/{hash_name}
    WS-->>Loader: Renderer代码
    Loader->>Loader: 动态导入、实例化
    Loader-->>SDK: Renderer实例

    SDK->>Renderer: set_server_bus_handlers(emit_client_event, send_game_event)
    SDK->>Renderer: initialize()
    Renderer-->>SDK: 初始化完成

    Note over SDK, Renderer: === 游戏循环 ===
    WS->>SDK: state_full / state_delta
    SDK->>SDK: StateManager更新
    SDK->>Renderer: on_state_update(is_full, state, version)
    Renderer->>Renderer: 处理状态，渲染

    WS->>SDK: game_event (action_request)
    SDK->>Renderer: on_game_event(event_type, data)
    Renderer->>Renderer: 决策处理
    Renderer->>SDK: send_game_event("action_submit", data)
    SDK->>Conn: send({type:"game_event", ...})
    Conn->>WS: WebSocket发送
```

---

## 3 类图设计

### 3.1 后端核心类图

#### 3.1.1 GameManager类图

```mermaid
classDiagram
    class GameManager {
        -games: Dict[str, GameSession]
        -player_to_game: Dict[str, str]
        -_game_factories: Dict[str, Callable]
        -_config_formats: Dict[str, Dict]
        -_game_info: Dict[str, Dict]
        -message_bus: MessageBus
        -db: Database
        -_cleanup_task: Task
        -_is_running: bool
        +start()
        +stop()
        +register_game_factory(game_type, factory)
        +register_config_format(game_type, format)
        +register_game_info(game_type, info)
        +create_game(game_id, game_type, config, host_user_id) Tuple
        +destroy_game(game_id) bool
        +get_game(game_id) GameSession
        +get_game_by_player(player_id) GameSession
        +start_game(game_id) Tuple
        +list_games(status, game_type, skip, limit) List
        +get_stats() Dict
        -_cleanup_loop()
        -_cleanup_finished_games()
    }

    class GameSession {
        +game_id: str
        +session_name: str
        +game_type: str
        +game: GameInterface
        +state_sync: StateSync
        +room_manager: RoomManager
        +host_user_id: str
        +host_username: str
        +status: str
        +players: List[GamePlayer]
        +config: Dict
        +created_at: datetime
        +started_at: datetime
        +finished_at: datetime
        +start()
        +stop()
        +add_player(user_id, nickname, api_key_id) Optional[str]
        +remove_player(player_id) bool
        +disconnect_player(player_id) bool
        +handle_game_event(player_id, event_type, data)
        +handle_system_event(event_type, data) Dict
        -_register_callbacks()
        -_unregister_callbacks()
        -_on_state_changed(is_full)
        -_send_game_event(player_id, event_type, data)
        -_resolve_selector(player_id) List[str]
    }

    GameManager "1" --> "*" GameSession : manages
    GameSession --> GameInterface : uses
    GameSession --> StateSync : uses
    GameSession --> RoomManager : uses
```

#### 3.1.2 GameSession类图

```mermaid
classDiagram
    class GameSession {
        +game_id: str
        +game: GameInterface
        +state_sync: StateSync
        +room_manager: RoomManager
        +players: List[GamePlayer]
        +status: str
    }

    class GamePlayer {
        +player_id: str
        +user_id: str
        +nickname: str
        +is_connected: bool
        +api_key_id: Optional[str]
    }

    class StateSync {
        -game_id: str
        -_state: Dict
        -_version: int
        -_sync_count: int
        -_state_hash: str
        +update_state(new_state) StateSnapshot
        +generate_full_message() Dict
        +generate_delta_message(old_snapshot) Dict
        +increment_sync_counter() bool
        +generate_validation_request() Dict
    }

    class StateSnapshot {
        +state: Dict
        +version: int
    }

    class RoomManager {
        -game_id: str
        -_connections: Dict[str, SendQueue]
        +add_connection(conn_id, ws)
        +remove_connection(conn_id)
        +send_to(conn_id, message)
        +broadcast(message)
        +get_connections() List[str]
    }

    GameSession "1" --> "*" GamePlayer : contains
    GameSession "1" --> "1" StateSync : uses
    GameSession "1" --> "1" RoomManager : uses
    StateSync ..> StateSnapshot : creates
```

#### 3.1.3 StateSync类图

```mermaid
classDiagram
    class StateSync {
        -game_id: str
        -validation_interval: int
        -_state: Dict[str, Any]
        -_version: int
        -_sync_count: int
        -_state_hash: str
        +get_state() Dict
        +get_version() int
        +update_state(new_state) StateSnapshot
        +apply_delta(delta) StateSnapshot
        +compute_state_hash(state) str
        +increment_sync_counter() bool
        +generate_full_message() Dict
        +generate_delta_message(old_snapshot) Dict
        +generate_validation_request() Dict
        +get_sync_count() int
        +get_state_hash() str
        -_compute_delta(old_state, new_state) List[Dict]
    }

    class StateSnapshot {
        +state: Dict[str, Any]
        +version: int
    }

    StateSync ..> StateSnapshot : creates
    StateSync ..> jsonpatch : uses
```

### 3.2 前端核心类图

#### 3.2.1 Pinia Store类图

```mermaid
classDiagram
    class useAuthStore {
        -token: Ref~string|null~
        -user: Ref~User|null~
        -apiKeys: Ref~ApiKey[]~
        -loading: Ref~boolean~
        -error: Ref~string|null~
        +isLoggedIn: ComputedRef~boolean~
        +isAdmin: ComputedRef~boolean~
        +isTrusted: ComputedRef~boolean~
        +login(username, password) Promise~boolean~
        +register(username, email, password) Promise~boolean~
        +fetchProfile() Promise~boolean~
        +updateProfile(data) Promise~boolean~
        +changePassword(current, new) Promise~boolean~
        +fetchApiKeys() Promise~boolean~
        +createApiKey(name) Promise~string|null~
        +deleteApiKey(id) Promise~boolean~
        +logout()
    }

    class useLobbyStore {
        -games: Ref~Game[]~
        -skip: Ref~number~
        -limit: Ref~number~
        -loading: Ref~boolean~
        -selectedStatus: Ref~GameStatus~
        -hasMore: Ref~boolean~
        +filteredGames: ComputedRef~Game[]~
        +fetchGames(append)
        +refreshGames()
        +loadMore()
        +setStatusFilter(status)
        +clearFilters()
    }

    class useGameStateStore {
        -gameState: Ref~Record|null~
        -stateVersion: Ref~number~
        -syncCount: Ref~number~
        -isStateValid: Ref~boolean~
        -playerId: Ref~string~
        -gameType: Ref~string~
        -eventHistory: Ref~Array~
        -systemEvents: Ref~Array~
        +currentState: ComputedRef
        +hasState: ComputedRef~boolean~
        +applyFullState(payload) boolean
        +applyDeltaState(payload) boolean
        +handleGameEvent(message)
        +handleSystemEvent(message)
        +handleValidationRequest(payload) Promise~boolean~
        +reset()
    }

    class useWebSocketStore {
        -ws: Ref~WebSocket|null~
        -status: Ref~ConnectionStatus~
        -lastError: Ref~string|null~
        -reconnectAttempts: Ref~number~
        -currentGameId: Ref~string~
        -currentConnectionType: Ref~ConnectionType~
        +isConnected: ComputedRef~boolean~
        +isConnecting: ComputedRef~boolean~
        +canReconnect: ComputedRef~boolean~
        +connect(gameId, type) Promise
        +disconnect()
        +send(message) boolean
        +sendPing()
        +requestState()
        +sendGameEvent(eventType, data)
        +addMessageListener(listener) Function
    }
```

#### 3.2.2 Composable类图

```mermaid
classDiagram
    class useGameClientCore {
        -status: Ref~GameClientStatus~
        -error: Ref~string|null~
        -currentGameId: Ref~string~
        -currentGameType: Ref~string~
        -currentMode: Ref~string~
        -callbacks: Ref~VisualizerCallbacks~
        +isConnected: ComputedRef
        +playerId: ComputedRef
        +connect(gameId, mode) Promise
        +disconnect()
        +registerVisualizerCallbacks(cbs)
        +sendGameEvent(eventType, data) Promise
        +setGameType(gameType)
        -handleServerMessage(message)
        -handleStateFull(message)
        -handleStateDelta(message)
        -handleGameEvent(message)
        -handleValidationRequest(payload)
    }

    class useVisualizerLoader {
        -status: Ref~VisualizerLoadStatus~
        -progress: Ref~number~
        -error: Ref~string|null~
        -loadedVisualizer: Ref~VisualizerInstance|null~
        -currentGameType: Ref~string~
        -currentVersion: Ref~string~
        +isLoading: ComputedRef
        +isReady: ComputedRef
        +callbacks: VisualizerCallbacks
        +loadVisualizer(gameType, container, context) Promise
        +updateState(state)
        +cleanup()
        +reload(gameType, container, context) Promise
        +getBlob(filename) Promise
        -downloadVisualizer(gameType)
        -executeVisualizer(gameType, container, context)
    }

    useGameClientCore ..> useWebSocketStore : uses
    useGameClientCore ..> useGameStateStore : uses
    useVisualizerLoader ..> visualizerCache : uses
```

### 3.3 游戏模块类图

#### 3.3.1 GameInterface类图

```mermaid
classDiagram
    class GameInterface {
        <<abstract>>
        +game_id: str
        +on_state_changed: Optional[StateChangedCallback]
        +send_game_event: Optional[SendGameEventMethod]
        +on_remove_player: Optional[Callable]
        +setup(config) Optional[Dict]*
        +get_state() Dict*
        +on_game_event(player_id, event_type, data)*
        +on_system_event(event_type, data) Dict*
        +initialize() bool*
        +is_game_over() bool*
        +is_full() bool*
        +notify_state_changed(is_full)
        +emit_game_event(player_id, event_type, data)
        +notify_remove_player(player_id)
    }

    class GuessNumberGame {
        -_state: Dict
        -_config: Dict
        +setup(config) Optional[Dict]
        +get_state() Dict
        +on_game_event(player_id, event_type, data)
        +on_system_event(event_type, data) Dict
        +initialize() bool
        +is_game_over() bool
        +is_full() bool
    }

    class BuckshotGame {
        -_state: Dict
        -_config: Dict
        +setup(config) Optional[Dict]
        +get_state() Dict
        +on_game_event(player_id, event_type, data)
        +on_system_event(event_type, data) Dict
        +initialize() bool
        +is_game_over() bool
        +is_full() bool
    }

    GameInterface <|-- GuessNumberGame : implements
    GameInterface <|-- BuckshotGame : implements
```

#### 3.3.2 RendererBase类图

```mermaid
classDiagram
    class RendererBase {
        <<abstract>>
        -_core: CoreProtocol
        -_emit_client_event: Callable
        -_send_game_event: Callable
        -_logger: Logger
        +set_server_bus_handlers(emit_client_event, send_game_event)
        +initialize()
        +cleanup()
        +on_game_event(event_type, data)*
        +on_state_update(is_full, state, version)*
        +handle_client_event(event_type, data)*
        +get_filtered_state() Dict*
        +emit_client_event(event_type, data)
        +send_game_event(event_type, data)
        +core: CoreProtocol
        +state: Dict
        +filtered_state: Dict
        +player_id: str
        +game_type: str
    }

    class CoreProtocol {
        <<protocol>>
        +state: Optional[Dict]
        +player_id: Optional[str]
        +game_type: Optional[str]
    }

    class GuessNumberRenderer {
        +on_game_event(event_type, data)
        +on_state_update(is_full, state, version)
        +handle_client_event(event_type, data)
        +get_filtered_state() Dict
    }

    RendererBase <|-- GuessNumberRenderer : implements
    RendererBase --> CoreProtocol : uses
```

---

## 4 核心算法设计

### 4.1 状态差异算法（JSON Patch）

**算法描述**：使用 `jsonpatch` 库（Python端）和 `fast-json-patch` 库（前端端）实现 RFC 6902 JSON Patch 标准。

**后端生成Patch**：
```python
import jsonpatch

def _compute_delta(self, old_state: Dict, new_state: Dict) -> List[Dict]:
    return jsonpatch.make_patch(old_state, new_state).patch
```

**前端应用Patch**：
```typescript
import * as jsonpatch from 'fast-json-patch'

function applyDeltaState(payload: { patch: Operation[]; version: number }): boolean {
    const result = jsonpatch.applyPatch(gameState.value, payload.patch, true, false)
    gameState.value = result.newDocument
    stateVersion.value = payload.version
    return true
}
```

**版本控制**：
- 每次状态更新版本号+1
- 客户端检查 `payload.version === stateVersion.value + 1`
- 版本不匹配时请求全量状态

### 4.2 状态校验算法（MD5哈希）

**后端计算哈希**：
```python
import hashlib
import json

def compute_state_hash(self, state: Dict[str, Any]) -> str:
    state_str = json.dumps(state, sort_keys=True, separators=(',', ':'))
    return hashlib.md5(state_str.encode()).hexdigest()[:8]
```

**前端计算哈希**（使用SHA-256）：
```typescript
async function calculateStateHash(state: Record<string, any>): Promise<string> {
    const stateJson = JSON.stringify(state, Object.keys(state).sort())
    const encoder = new TextEncoder()
    const data = encoder.encode(stateJson)
    const hashBuffer = await crypto.subtle.digest('SHA-256', data)
    const hashArray = Array.from(new Uint8Array(hashBuffer))
    return hashArray.map(b => b.toString(16).padStart(2, '0')).join('')
}
```

**校验流程**：
1. 每 `validation_interval`（默认100）次同步后发送校验请求
2. 服务器发送 `validation_request`（包含state_hash和sync_count）
3. 客户端计算本地状态哈希
4. 比对哈希，不一致时请求全量状态

### 4.3 消息路由算法（选择器系统）

**选择器语法**：
| 选择器 | 含义 | 示例 |
|--------|------|------|
| `*` | 广播给所有连接 | `emit_game_event("*", ...)` |
| `@a` | 所有Agent连接 | `emit_game_event("@a", ...)` |
| `@p` | 所有Player连接 | `emit_game_event("@p", ...)` |
| `@v` | 所有Viewer连接 | `emit_game_event("@v", ...)` |
| `@ap` | Agent + Player | `emit_game_event("@ap", ...)` |
| `@av` | Agent + Viewer | `emit_game_event("@av", ...)` |
| `@pv` | Player + Viewer | `emit_game_event("@pv", ...)` |
| `@apv` | 所有角色 | `emit_game_event("@apv", ...)` |
| 具体ID | 发送给特定玩家 | `emit_game_event("p_abc123", ...)` |

**解析算法**：
```python
_PREFIX_MAP = {"a": "a_", "p": "p_", "v": "v_"}

def _resolve_selector(self, player_id: str) -> List[str]:
    if player_id == "*":
        return [None]  # None表示广播
    if player_id.startswith("@"):
        prefixes = set()
        for ch in player_id[1:]:
            if ch in self._PREFIX_MAP:
                prefixes.add(self._PREFIX_MAP[ch])
            else:
                return []
        return [cid for cid in self.room_manager.get_connections()
                if any(cid.startswith(pf) for pf in prefixes)]
    return [player_id]
```

**连接ID命名规范**：
- Agent: `a_<player_id>`
- Player: `p_<player_id>`
- Viewer: `v_<player_id>`

---

# 六、系统核心代码摘录

## 1 项目结构

```
ai-game-arena/
├── backend/                        # FastAPI 后端服务
│   ├── main.py                     # 应用入口 (207行)
│   ├── games.json                  # 游戏注册表 (300行)
│   ├── requirements.txt            # Python依赖
│   └── app/
│       ├── core/
│       │   ├── game_manager.py     # 游戏管理器 (954行)
│       │   ├── state_sync.py       # 状态同步引擎 (279行)
│       │   ├── room_manager.py     # 房间管理器 (222行)
│       │   ├── message_bus.py      # 消息总线 (332行)
│       │   ├── game_loader.py      # 游戏模块加载器 (354行)
│       │   ├── database.py         # 数据库管理 (129行)
│       │   └── config.py           # 配置管理 (67行)
│       ├── api/
│       │   ├── routes/             # REST API路由
│       │   └── websocket/          # WebSocket处理
│       ├── models/                 # 数据模型
│       ├── repositories/           # 数据访问层
│       └── utils/                  # 工具类
├── frontend/                       # Vue 3 用户界面
│   ├── src/
│   │   ├── stores/                 # Pinia状态管理
│   │   ├── composables/            # 组合式函数
│   │   ├── views/                  # 页面组件
│   │   └── api/                    # API调用层
│   └── package.json
├── python-package/
│   ├── aiga-bricks/                # 游戏接口契约包
│   │   └── aiga_bricks/
│   │       ├── game_interface.py   # GameInterface抽象基类
│   │       └── renderer_base.py    # RendererBase抽象基类
│   └── aiga-client/                # AI客户端SDK
│       └── src/aiga_client/
│           ├── core/client.py      # AgentClientCore
│           ├── core/connection.py  # WebSocket连接管理
│           ├── core/state_manager.py # 状态管理
│           └── core/event_bus.py   # 事件总线
└── frontend-homepage/              # React 19 营销主页
```

---

## 2 核心代码展示

### 2.1 后端入口（main.py）

> 文件路径：`backend/main.py`（207行）

```python
"""
FastAPI 应用入口

这是 AI 游戏竞技场后端服务的入口文件，负责：
1. 创建 FastAPI 应用实例
2. 注册所有路由（REST API + WebSocket）
3. 配置中间件（CORS、日志等）
4. 管理应用生命周期（启动/关闭）
5. 初始化核心组件（数据库、GameManager 等）

启动方式:
    uvicorn main:app --reload
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.routes import api_router
from app.core.database import init_database, db
from app.core.game_manager import GameManager
from app.api.websocket.manager import register_websocket_routes

# 配置日志
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logging.getLogger("aiosqlite").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

# 全局 GameManager 实例
game_manager: GameManager | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    global game_manager
    
    try:
        # 初始化数据库
        logger.info("Initializing database...")
        await init_database()
        
        # 启动 GameManager
        logger.info("Starting GameManager...")
        game_manager = GameManager(db=db)
        await game_manager.start()
        
        # 通过 GameLoader 注册所有游戏模块
        from app.core.game_loader import GameLoader
        
        if settings.games_registry_path.exists():
            game_loader = GameLoader(settings.games_registry_path)
            game_loader.load_registry()
            results = game_loader.register_all_games(game_manager)
            success_count = sum(1 for s in results.values() if s)
            logger.info(f"Registered {success_count}/{len(results)} games")
        
        # 注册 WebSocket 路由
        register_websocket_routes(app, game_manager)
        logger.info("Server startup complete!")
        
    except Exception as e:
        logger.error(f"Failed to start server: {e}", exc_info=True)
        raise
    
    yield  # 应用运行期间
    
    # 关闭清理
    if game_manager:
        await game_manager.stop()


def create_application() -> FastAPI:
    """创建 FastAPI 应用"""
    app = FastAPI(
        title="AI Game Arena",
        description="AI 游戏竞技场 - 支持 AI 智能体对战的平台",
        version="0.1.0",
        docs_url="/docs" if settings.DEBUG else None,
        lifespan=lifespan
    )
    
    # 配置 CORS
    cors_origins = [
        origin.strip()
        for origin in settings.CORS_ORIGINS.split(",")
    ] if settings.CORS_ORIGINS != "*" else ["*"]
    
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # 注册 REST API 路由
    app.include_router(api_router)
    
    return app


app = create_application()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
    )
```

**代码说明**：
- 使用 FastAPI 的 `lifespan` 上下文管理器管理应用生命周期
- 启动时初始化数据库、GameManager、GameLoader
- `register_websocket_routes` 动态注册 `/ws/player/`、`/ws/agent/`、`/ws/viewer/` 端点
- CORS 中间件允许跨域请求

### 2.2 游戏接口（GameInterface）

> 文件路径：`python-package/aiga-bricks/aiga_bricks/game_interface.py`

```python
"""
游戏接口模块

定义游戏模块必须实现的抽象接口，供后端和游戏模块共享使用。
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, Callable, Coroutine


# 回调函数类型定义
StateChangedCallback = Callable[[bool], Coroutine[Any, None, None]]
"""状态变化回调：通过 game.get_state() 自动获取最新状态"""

GameEventCallback = Callable[[str, str, Dict[str, Any]], Coroutine[Any, None, None]]
"""游戏事件回调"""

SendGameEventMethod = Callable[[str, str, Dict[str, Any]], Coroutine[Any, None, None]]
"""发送游戏事件方法"""


class GameInterface(ABC):
    """
    游戏接口基类
    
    所有游戏模块必须实现此接口。
    
    采用对等体+RPC思想:
    - get_state: 获取当前状态
    - on_game_event: 处理游戏事件 (RPC)
    - on_system_event: 处理系统控制事件
    - send_game_event: 发送游戏事件到指定玩家
    """
    
    def __init__(self, game_id: str) -> None:
        self.game_id = game_id
        self.on_state_changed: Optional[StateChangedCallback] = None
        self.send_game_event: Optional[SendGameEventMethod] = None
        self.on_remove_player: Optional[Callable[[str], Coroutine[Any, None, bool]]] = None
    
    @abstractmethod
    def setup(self, config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        设置游戏配置
        
        Returns:
            None: 配置成功
            Dict: 配置失败，返回错误信息
        """
        pass
    
    @abstractmethod
    def get_state(self) -> Dict[str, Any]:
        """获取当前游戏状态"""
        pass
    
    @abstractmethod
    async def on_game_event(self, player_id: str, event_type: str, data: Dict[str, Any]) -> None:
        """处理游戏事件 (RPC)"""
        pass
    
    @abstractmethod
    async def on_system_event(self, event_type: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理系统控制事件
        
        Returns:
            {"success": bool, "message": str}
        """
        pass
    
    @abstractmethod
    async def initialize(self) -> bool:
        """初始化游戏"""
        pass
    
    @abstractmethod
    def is_game_over(self) -> bool:
        """检查游戏是否结束"""
        pass
    
    @abstractmethod
    def is_full(self) -> bool:
        """检查游戏是否满员"""
        pass
    
    # 回调辅助方法
    async def notify_state_changed(self, is_full: bool = False) -> None:
        """通知状态变化，触发状态同步"""
        if self.on_state_changed:
            await self.on_state_changed(is_full)
    
    async def emit_game_event(self, player_id: str, event_type: str, data: Dict[str, Any]) -> None:
        """发送游戏事件到指定玩家"""
        if self.send_game_event:
            await self.send_game_event(player_id, event_type, data)
    
    async def notify_remove_player(self, player_id: str) -> None:
        """通知 GameSession 移除玩家"""
        if self.on_remove_player:
            await self.on_remove_player(player_id)
```

**代码说明**：
- `GameInterface` 是所有游戏模块必须实现的抽象基类
- 回调机制：`on_state_changed` 和 `send_game_event` 由 GameSession 注入
- 游戏逻辑通过 `notify_state_changed()` 通知状态变化，触发自动同步
- 选择器系统支持 `*`、`@a`、`@p`、`@v` 等目标选择语法

### 2.3 游戏管理器（GameManager）

> 文件路径：`backend/app/core/game_manager.py`（954行）

```python
"""
游戏管理器模块

全局单例，管理所有游戏会话的生命周期。
"""

import logging
import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, Any, Optional, Callable, List, Tuple

from aiga_bricks import GameInterface
from app.core.types import GamePlayer
from app.core.state_sync import StateSync
from app.core.room_manager import RoomManager
from app.core.database import Database


@dataclass
class GameSession:
    """
    游戏会话 - 管理单个游戏的所有连接和状态同步
    
    采用对等体思想：所有连接通过 full/delta 同步保持状态一致。
    """
    game_id: str
    session_name: str
    game_type: str
    game: GameInterface
    state_sync: StateSync
    room_manager: RoomManager
    host_user_id: str
    host_username: str
    status: str  # waiting/playing/paused/ended
    players: List[GamePlayer]
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    config: Dict[str, Any] = field(default_factory=dict)
    
    async def start(self) -> None:
        """启动游戏会话：注册回调、初始化游戏、触发初始状态同步"""
        self._register_callbacks()
        await self.room_manager.start()
        await self.game.initialize()
        await self._on_state_changed(is_full=True)  # 初始全量广播
        logger.info(f"Game session {self.game_id} started")
    
    async def add_player(self, user_id: str, nickname: str, 
                         api_key_id: Optional[str] = None) -> Optional[str]:
        """添加玩家到游戏，返回 player_id"""
        # 检查重连
        for player in self.players:
            if player.user_id == user_id and not api_key_id:
                if player.is_connected:
                    return None  # 已在线
                player.is_connected = True
                return player.player_id  # 重连
        
        # 检查状态和满员
        if self.status != "waiting" or self.game.is_full():
            return None
        
        # 生成 player_id 并添加
        from app.utils.id_generator import generate_player_id
        player_id = generate_player_id("p_" if not api_key_id else "a_")
        player = GamePlayer(player_id=player_id, user_id=user_id, 
                          nickname=nickname, is_connected=True, api_key_id=api_key_id)
        
        result = await self.game.on_system_event("add_player", {
            "player_id": player_id, "user_id": user_id, "nickname": nickname
        })
        if not result.get("success", False):
            return None
        
        self.players.append(player)
        return player_id
    
    async def _on_state_changed(self, is_full: bool = False) -> None:
        """状态变化回调：获取最新状态、生成同步消息、广播"""
        new_state = self.game.get_state()
        old_snapshot = self.state_sync.update_state(new_state)
        
        if is_full:
            await self.room_manager.broadcast(self.state_sync.generate_full_message())
        else:
            await self.room_manager.broadcast(
                self.state_sync.generate_delta_message(old_snapshot))
        
        # 定期发送校验请求
        if self.state_sync.increment_sync_counter():
            await self.room_manager.broadcast(
                self.state_sync.generate_validation_request())
    
    # 选择器解析：支持 * / @a / @p / @v / @ap / @av / @pv / @apv
    _PREFIX_MAP = {"a": "a_", "p": "p_", "v": "v_"}
    
    def _resolve_selector(self, player_id: str) -> List[str]:
        if player_id == "*":
            return [None]
        if player_id.startswith("@"):
            prefixes = set()
            for ch in player_id[1:]:
                if ch in self._PREFIX_MAP:
                    prefixes.add(self._PREFIX_MAP[ch])
            return [cid for cid in self.room_manager.get_connections()
                    if any(cid.startswith(pf) for pf in prefixes)]
        return [player_id]


class GameManager:
    """
    游戏管理器 - 全局单例
    
    管理所有游戏会话：创建、销毁、查找、工厂注册
    """
    
    def __init__(self, message_bus=None, db: Optional[Database] = None):
        self.message_bus = message_bus or get_message_bus()
        self.db = db
        self.games: Dict[str, GameSession] = {}
        self.player_to_game: Dict[str, str] = {}
        self._game_factories: Dict[str, Callable] = {}
        self._config_formats: Dict[str, Dict] = {}
        self._game_info: Dict[str, Dict] = {}
    
    def register_game_factory(self, game_type: str, factory: Callable) -> None:
        """注册游戏工厂函数"""
        self._game_factories[game_type] = factory
    
    async def create_game(self, game_id: str, game_type: str, 
                         config: Dict, host_user_id: str, 
                         session_name: Optional[str] = None):
        """创建新游戏实例"""
        if game_type not in self._game_factories:
            return None, {"code": "INVALID_GAME_TYPE", "message": "未知的游戏类型"}
        
        # 创建游戏实例
        game = self._game_factories[game_type](game_id)
        setup_result = game.setup(config)
        if setup_result is not None:
            return None, {"code": "SETUP_ERROR", "message": "配置失败", "details": setup_result}
        
        # 创建同步和房间管理
        state_sync = StateSync(game_id)
        room_manager = RoomManager(game_id, self.message_bus)
        
        # 创建并启动会话
        session = GameSession(
            game_id=game_id, game_type=game_type, game=game,
            state_sync=state_sync, room_manager=room_manager,
            host_user_id=host_user_id, status="waiting", players=[]
        )
        self.games[game_id] = session
        await session.start()
        return session, None
    
    async def destroy_game(self, game_id: str, reason: str = "unknown") -> bool:
        """销毁游戏实例"""
        if game_id not in self.games:
            return False
        session = self.games[game_id]
        await session.stop()
        del self.games[game_id]
        return True
```

**代码说明**：
- `GameSession` 管理单个游戏的所有连接、状态同步和玩家
- `GameManager` 是全局单例，管理所有游戏会话的生命周期
- 工厂模式创建游戏实例，支持动态注册
- 选择器系统支持灵活的目标路由

### 2.4 状态同步引擎（StateSync）

> 文件路径：`backend/app/core/state_sync.py`（279行）

```python
"""
状态同步模块 - v2.0 校验版

负责游戏状态的版本控制、同步消息生成和状态校验。
支持全量状态（state_full）和增量更新（state_delta）。
"""

from typing import Dict, Any, List
from dataclasses import dataclass
import copy
import hashlib
import json
import logging

import jsonpatch

from app.models.messages import (
    create_state_full_message,
    create_state_delta_message,
    create_validation_request_message,
)


@dataclass
class StateSnapshot:
    """状态快照 - 用于保存更新前的状态"""
    state: Dict[str, Any]
    version: int


class StateSync:
    """
    状态同步引擎
    
    负责游戏状态的版本控制、同步消息生成和状态校验。
    
    使用示例:
        state_sync = StateSync("game-001", validation_interval=100)
        old_snapshot = state_sync.update_state(new_state)
        delta_msg = state_sync.generate_delta_message(old_snapshot)
    """
    
    def __init__(self, game_id: str, validation_interval: int = 100):
        self.game_id = game_id
        self.validation_interval = validation_interval
        self._state: Dict[str, Any] = {}
        self._version: int = 0
        self._sync_count: int = 0
        self._state_hash: str = ""
    
    def update_state(self, new_state: Dict[str, Any]) -> StateSnapshot:
        """更新全量状态，返回旧快照用于生成增量"""
        old_snapshot = StateSnapshot(state=self.get_state(), version=self._version)
        self._state = new_state
        self._version += 1
        self._state_hash = self.compute_state_hash(new_state)
        return old_snapshot
    
    def generate_full_message(self) -> Dict[str, Any]:
        """生成全量状态消息"""
        return create_state_full_message(
            game_id=self.game_id, state=self.get_state(), version=self._version)
    
    def generate_delta_message(self, old_snapshot: StateSnapshot) -> Dict[str, Any]:
        """生成增量状态消息（JSON Patch）"""
        patch = self._compute_delta(old_snapshot.state, self._state)
        return create_state_delta_message(
            game_id=self.game_id, patch=patch, version=self._version)
    
    def compute_state_hash(self, state: Dict[str, Any]) -> str:
        """计算状态哈希（MD5，取前8位）"""
        state_str = json.dumps(state, sort_keys=True, separators=(',', ':'))
        return hashlib.md5(state_str.encode()).hexdigest()[:8]
    
    def increment_sync_counter(self) -> bool:
        """增加同步计数器，返回是否需要校验"""
        self._sync_count += 1
        return self._sync_count % self.validation_interval == 0
    
    def _compute_delta(self, old_state: Dict, new_state: Dict) -> List[Dict]:
        """使用 jsonpatch 计算差异"""
        return jsonpatch.make_patch(old_state, new_state).patch
```

**代码说明**：
- `update_state` 保存旧快照，更新状态，版本号+1
- `generate_delta_message` 使用 `jsonpatch.make_patch` 计算JSON Patch
- `compute_state_hash` 使用MD5哈希取前8位作为校验值
- `increment_sync_counter` 每100次同步触发一次校验

### 2.5 WebSocket管理器

> 文件路径：`backend/app/api/websocket/manager.py`（430行）

```python
"""
WebSocket 路由管理器

注册 WebSocket 端点并处理消息分发。
"""

import logging
from typing import Dict, Any
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from app.core.game_manager import GameManager
from app.api.websocket.protocol import extract_auth_token, authenticate_websocket
from app.api.websocket.player_handler import handle_player_websocket
from app.api.websocket.agent_handler import handle_agent_websocket
from app.api.websocket.viewer_handler import handle_viewer_websocket

logger = logging.getLogger(__name__)


def register_websocket_routes(app: FastAPI, game_manager: GameManager) -> None:
    """注册所有 WebSocket 路由"""
    
    @app.websocket("/ws/player/{game_id}")
    async def ws_player(websocket: WebSocket, game_id: str):
        """玩家 WebSocket 端点 - JWT 认证"""
        await handle_player_websocket(websocket, game_manager, game_id)
    
    @app.websocket("/ws/agent/{game_id}")
    async def ws_agent(websocket: WebSocket, game_id: str):
        """AI代理 WebSocket 端点 - API Key 认证"""
        await handle_agent_websocket(websocket, game_manager, game_id)
    
    @app.websocket("/ws/viewer/{game_id}")
    async def ws_viewer(websocket: WebSocket, game_id: str):
        """观众 WebSocket 端点 - JWT 认证"""
        await handle_viewer_websocket(websocket, game_manager, game_id)
    
    logger.info("WebSocket routes registered: /ws/player, /ws/agent, /ws/viewer")
```

**代码说明**：
- `register_websocket_routes` 在应用启动时动态注册三个WebSocket端点
- Player和Viewer使用JWT认证（通过query param传递token）
- Agent使用API Key认证（通过WebSocket subprotocol传递）

### 2.6 前端状态管理（Pinia Stores）

> 文件路径：`frontend/src/stores/gameState.ts`

```typescript
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import * as jsonpatch from 'fast-json-patch'

export const useGameStateStore = defineStore('gameState', () => {
  // State
  const gameState = ref<Record<string, any> | null>(null)
  const stateVersion = ref<number>(0)
  const syncCount = ref<number>(0)
  const isStateValid = ref<boolean>(true)
  const playerId = ref<string>('')
  const gameType = ref<string>('')
  const eventHistory = ref<Array<{ type: string; data: any; timestamp: number }>>([])

  // Getters
  const currentState = computed(() => gameState.value)
  const hasState = computed(() => gameState.value !== null)

  // 应用全量状态
  function applyFullState(payload: { state: Record<string, any>; version: number }): boolean {
    try {
      gameState.value = JSON.parse(JSON.stringify(payload.state))
      stateVersion.value = payload.version
      syncCount.value++
      isStateValid.value = true
      return true
    } catch (error) {
      return false
    }
  }

  // 应用增量状态（JSON Patch）
  function applyDeltaState(payload: { patch: jsonpatch.Operation[]; version: number }): boolean {
    if (!gameState.value) return false
    if (payload.version !== stateVersion.value + 1) return false  // 版本检查

    try {
      const result = jsonpatch.applyPatch(gameState.value, payload.patch, true, false)
      gameState.value = result.newDocument
      stateVersion.value = payload.version
      syncCount.value++
      return true
    } catch (error) {
      isStateValid.value = false
      return false
    }
  }

  // 状态校验
  async function handleValidationRequest(payload: { state_hash: string; sync_count: number }): Promise<boolean> {
    const currentHash = await calculateStateHash(gameState.value)
    if (currentHash !== payload.state_hash) {
      isStateValid.value = false
      return false
    }
    isStateValid.value = true
    return true
  }

  // SHA-256 哈希计算
  async function calculateStateHash(state: Record<string, any> | null): Promise<string> {
    if (!state) return ''
    const stateJson = JSON.stringify(state, Object.keys(state).sort())
    const encoder = new TextEncoder()
    const data = encoder.encode(stateJson)
    const hashBuffer = await crypto.subtle.digest('SHA-256', data)
    return Array.from(new Uint8Array(hashBuffer))
      .map(b => b.toString(16).padStart(2, '0')).join('')
  }

  return {
    gameState, stateVersion, syncCount, isStateValid, playerId, gameType,
    eventHistory, currentState, hasState,
    applyFullState, applyDeltaState, handleValidationRequest, reset,
  }
})
```

**代码说明**：
- `applyFullState` 使用深拷贝应用全量状态
- `applyDeltaState` 使用 `fast-json-patch` 应用JSON Patch，包含版本检查
- `handleValidationRequest` 使用SHA-256计算本地状态哈希进行校验

### 2.7 游戏可视化组件（VisualizerLoader）

> 文件路径：`frontend/src/composables/useVisualizerLoader.ts`

```typescript
import { ref, computed } from 'vue'
import { visualizerCache } from '@/utils/visualizerCache'
import type { VisualizerInstance, VisualizerContext } from '@/types'

export function useVisualizerLoader() {
  const status = ref<VisualizerLoadStatus>('idle')
  const loadedVisualizer = ref<VisualizerInstance | null>(null)

  // 包装后的回调函数，可直接注册到 GameClientCore
  const callbacks = {
    onStateUpdate: (isFull: boolean, state: any, version: number): void => {
      if (!loadedVisualizer.value) return
      loadedVisualizer.value.onStateUpdate(isFull, state, version)
    },
    onGameEvent: (eventType: string, data: any): void => {
      if (!loadedVisualizer.value) return
      loadedVisualizer.value.onGameEvent(eventType, data)
    }
  }

  async function loadVisualizer(gameType: string, container: HTMLElement, 
                                context: VisualizerContext): Promise<VisualizerInstance | null> {
    // 1. 获取服务器版本号
    const versionResponse = await visualizerApi.getVersion(gameType)
    const serverVersion = versionResponse.data.version

    // 2. 检查本地缓存
    const hasCache = await visualizerCache.hasValidCache(gameType, serverVersion)
    if (!hasCache) {
      // 3. 下载 Visualizer 文件
      await downloadVisualizer(gameType)
    }

    // 4. 执行 Visualizer 代码
    const visualizer = await executeVisualizer(gameType, container, context)
    loadedVisualizer.value = visualizer
    status.value = 'ready'
    return visualizer
  }

  async function executeVisualizer(gameType: string, container: HTMLElement,
                                   context: VisualizerContext): Promise<VisualizerInstance> {
    const cache = await visualizerCache.get(gameType)
    const entryFile = cache.manifest.files.find(f => f.type === 'visualizer_index')?.real_path || 'index.js'
    const code = cache.files.get(entryFile)

    // 创建 Blob URL 并动态加载脚本
    const blob = new Blob([code], { type: 'application/javascript' })
    const url = URL.createObjectURL(blob)
    const script = document.createElement('script')
    script.src = url
    document.head.appendChild(script)

    // 获取全局 createVisualizer 函数并创建实例
    const createVisualizer = (window as any).createVisualizer
    const instance = createVisualizer() as VisualizerInstance
    instance.initialize(container, context)
    return instance
  }

  function cleanup(): void {
    if (loadedVisualizer.value) {
      loadedVisualizer.value.cleanup()
      loadedVisualizer.value = null
    }
    // 移除脚本节点、清理全局属性
    delete (window as any).createVisualizer
  }

  return { status, callbacks, loadVisualizer, cleanup }
}
```

**代码说明**：
- 采用"版本检查→缓存查找→下载→Blob URL执行"的加载流程
- `callbacks` 对象封装了状态更新和游戏事件回调，可直接注册到 GameClientCore
- 安全的动态代码执行：通过Blob URL加载脚本，cleanup时清理所有资源

### 2.8 游戏模块示例（guess-number）

> 游戏注册配置（`backend/games.json` 中的 guess-number 条目）：

```json
{
  "guess-number": {
    "name": "猜数字 Pro Plus",
    "description": "双人回合制策略猜数字游戏，率先赢得指定轮数者获胜",
    "module": "guess_number",
    "version": "1.0.12",
    "config": {
      "random_range": {
        "type": "group",
        "name": "随机范围",
        "values": {
          "min": { "type": "int", "name": "最小值", "default": 1, "extras": {"type": "slider", "min": 0, "max": 50} },
          "max": { "type": "int", "name": "最大值", "default": 100, "extras": {"type": "slider", "min": 10, "max": 200} }
        }
      },
      "total_rounds": { "type": "int", "name": "总轮数", "default": 3, "extras": {"type": "slider", "min": 1, "max": 10} },
      "target_wins": { "type": "int", "name": "目标胜场", "default": 2, "extras": {"type": "slider", "min": 1, "max": 10} },
      "max_guesses": { "type": "int", "name": "最大猜测次数", "default": 20, "extras": {"type": "slider", "min": 2, "max": 100} },
      "guess_timeout": { "type": "int", "name": "猜测超时时间", "default": 120, "extras": {"type": "slider", "min": 10, "max": 600} }
    }
  }
}
```

**代码说明**：
- 游戏配置通过 `games.json` 声明式定义
- 前端根据配置格式动态渲染配置表单（slider、group等）
- `GameLoader` 读取注册表，动态导入 `guess_number` 模块并注册工厂函数

---

# 七、使用说明书

## 1 系统简介

### 1.1 产品概述

AI Game Arena 是一个现代化的对战游戏平台，支持人类玩家与 AI 代理在同一平台上进行实时对战。平台采用模块化设计，支持动态加载游戏模块，并提供完整的可视化界面和管理后台。

### 1.2 功能特点

| 功能 | 说明 |
|------|------|
| 实时对战 | 基于 WebSocket 的实时通信，毫秒级延迟 |
| 模块化游戏 | 游戏模块独立开发、热插拔部署 |
| AI 代理 SDK | Python SDK，支持事件驱动的 AI 代理开发 |
| 可视化渲染 | 沙箱化 JavaScript 渲染器，安全的动态代码执行 |
| 状态同步 | JSON Patch 增量同步 + SHA-256 完整性校验 |
| 管理后台 | 三级角色体系，完整的用户和游戏管理 |

### 1.3 系统要求

| 环境 | 最低要求 |
|------|----------|
| Python | 3.10+ |
| Node.js | 18+ |
| 浏览器 | Chrome 90+ / Firefox 90+ / Safari 15+ / Edge 90+ |
| 操作系统 | Windows 10+ / macOS 12+ / Ubuntu 20.04+ |

---

## 2 安装部署指南

### 2.1 环境准备

#### 2.1.1 Python环境配置

```bash
# 检查 Python 版本（需要 3.10+）
python --version

# 创建虚拟环境（推荐）
python -m venv .venv

# 激活虚拟环境
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
```

#### 2.1.2 Node.js环境配置

```bash
# 检查 Node.js 版本（需要 18+）
node --version
npm --version
```

### 2.2 后端部署

#### 2.2.1 依赖安装

```bash
# 进入后端目录
cd backend

# 安装 Python 依赖
pip install -r requirements.txt

# 安装 aiga-bricks（游戏接口包）
cd ../python-package/aiga-bricks
pip install -e .
cd ../../backend
```

#### 2.2.2 配置文件设置

```bash
# 复制环境配置文件
cp .env.example .env

# 编辑 .env 文件，配置以下参数：
# - JWT_SECRET_KEY: JWT签名密钥（建议使用随机生成的长字符串）
# - CORS_ORIGINS: 允许的跨域源（逗号分隔，如 "http://localhost:5173,http://localhost:5174"）
# - DEBUG: 调试模式开关（开发环境设为 true）
```

**.env 配置示例**：
```env
JWT_SECRET_KEY=your-super-secret-key-change-in-production
CORS_ORIGINS=http://localhost:5173,http://localhost:5174,http://localhost:3000
DEBUG=true
DATABASE_URL=sqlite:///./data/ai_game_arena.db
GAMES_REGISTRY_PATH=./games.json
```

#### 2.2.3 启动服务

```bash
# 方式一：直接运行
python main.py

# 方式二：使用 uvicorn
uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# 启动成功后会显示：
# INFO: AI Game Arena Server Starting...
# INFO: Database initialized successfully
# INFO: GameManager started successfully
# INFO: Registered 2/2 games via GameLoader
# INFO: Server startup complete!
```

### 2.3 前端部署

#### 2.3.1 依赖安装

```bash
# 进入前端目录
cd frontend

# 安装 npm 依赖
npm install
```

#### 2.3.2 开发环境启动

```bash
# 启动开发服务器
npm run dev

# 启动成功后访问：http://localhost:5173
```

#### 2.3.3 生产环境构建

```bash
# 构建生产版本
npm run build

# 构建产物在 dist/ 目录下
# 可使用 nginx 或其他 Web 服务器托管
npm run preview  # 预览构建结果
```

### 2.4 管理员账户创建

```bash
# 进入 aiga-bricks 目录
cd python-package/aiga-bricks

# 使用 CLI 工具创建管理员
aiga new-admin

# 按提示输入：
# - 管理员用户名
# - 管理员邮箱
# - 管理员密码
```

---

## 3 用户使用指南

### 3.1 网站主页浏览

访问 `http://localhost:5173` 即可看到网站主页，主页包含：

- **Hero区域**：平台介绍、统计数据、进入大厅按钮
- **功能展示**：六大核心功能介绍
- **示例游戏**：平台上的游戏展示
- **技术栈**：使用的技术介绍
- **CTA区域**：注册引导

### 3.2 用户注册与登录

**注册**：
1. 访问 `/register` 或点击页面上的"注册"按钮
2. 填写用户名（3-50字符）、邮箱、密码（6-50字符）
3. 确认密码
4. 点击"注册"按钮
5. 注册成功后自动跳转到登录页面

**登录**：
1. 访问 `/login` 或点击页面上的"登录"按钮
2. 输入用户名/邮箱和密码
3. 点击"登录"按钮
4. 登录成功后跳转到首页

### 3.3 游戏大厅使用

#### 3.3.1 浏览游戏列表

1. 访问 `/lobby` 进入游戏大厅
2. 游戏以卡片形式展示，显示：
   - 游戏名称和类型
   - 状态标签（等待中/进行中/已结束）
   - 玩家数量
   - 创建时间
3. 使用顶部过滤栏筛选游戏：
   - 状态筛选：全部/等待中/进行中/已结束
   - 搜索框：按房间名称或游戏ID搜索

#### 3.3.2 创建新游戏

> 注意：只有 trusted（信任用户）和 admin（管理员）角色可以创建游戏

1. 点击右上角"创建游戏"按钮
2. 选择游戏类型（如"猜数字 Pro Plus"）
3. 填写会话名称（可选）
4. 配置游戏参数（根据游戏类型不同而不同）
5. 点击"创建"按钮
6. 创建成功后跳转到游戏详情页

#### 3.3.3 加入现有游戏

1. 在游戏大厅中找到等待中的游戏
2. 点击游戏卡片进入详情页
3. 点击"加入游戏"按钮
4. 系统自动建立 WebSocket 连接
5. 进入游戏房间界面

### 3.4 游戏房间操作

#### 3.4.1 游戏界面介绍

游戏房间采用全屏布局：
- **主区域**：Visualizer 可视化组件（根据游戏类型动态加载）
- **侧边面板**：游戏信息、事件历史、操作按钮

#### 3.4.2 游戏操作说明

游戏操作根据游戏类型不同而不同：

**猜数字（Guess Number）**：
- 轮到你时，输入猜测的数字
- 系统会提示"大了"或"小了"
- 率先赢得指定轮数者获胜

**恶魔轮盘（Buckshot Roulette）**：
- 根据提示选择射击目标或使用道具
- 实弹造成伤害，空包弹无效果
- 对方血量归零即获胜

#### 3.4.3 侧边面板功能

- **连接状态**：显示当前连接状态（已连接/断开/重连中）
- **游戏信息**：当前回合、玩家状态等
- **事件历史**：游戏操作的时间线记录
- **操作按钮**：根据游戏状态动态显示

### 3.5 个人中心管理

#### 3.5.1 个人信息修改

1. 访问 `/profile` 进入个人中心
2. 在"个人信息"标签页中：
   - 修改用户名
   - 修改邮箱
   - 点击"保存"按钮
3. 在"修改密码"区域：
   - 输入当前密码
   - 输入新密码
   - 确认新密码
   - 点击"修改密码"按钮

#### 3.5.2 API Key管理

1. 在个人中心的"API Key管理"标签页中：
2. **创建API Key**：
   - 点击"创建API Key"按钮
   - 输入API Key名称
   - 系统生成API Key（请妥善保存，只显示一次）
3. **查看API Key列表**：
   - 显示所有API Key的名称、创建时间、最后使用时间
4. **删除API Key**：
   - 点击API Key右侧的"删除"按钮
   - 确认删除

---

## 4 AI开发者指南

### 4.1 aiga-client SDK安装

```bash
# 安装 aiga-client
pip install -e python-package/aiga-client

# 或者直接安装依赖
pip install websockets httpx jsonpatch
```

### 4.2 创建AI代理

```python
import asyncio
from aiga_client import AgentClientCore

# 事件处理函数
async def on_action_required(data):
    """处理行动请求事件"""
    print(f"需要行动: {data}")
    
    # 分析游戏状态
    state = core.state
    player_id = core.player_id
    
    # 决策并发送行动
    action = make_decision(state, player_id)
    await core.send_event("action_submit", action)

async def on_state_update(data):
    """处理状态更新"""
    print(f"状态更新: 版本 {data.get('version')}")

async def on_game_over(data):
    """处理游戏结束"""
    print(f"游戏结束: {data}")

async def main():
    global core
    
    # 创建客户端
    core = AgentClientCore(
        ws_url="ws://localhost:8000",
        http_url="http://localhost:8000",
        api_key="your-api-key",  # 从个人中心创建
        game_id="game-id",       # 从游戏大厅获取
        nickname="MyAI"          # AI代理昵称
    )
    
    # 注册事件监听器
    core.add_event_listener("action_required", on_action_required)
    core.add_event_listener("state_update", on_state_update)
    core.add_event_listener("game_over", on_game_over)
    
    # 连接服务器
    await core.connect()
    
    # 运行游戏循环
    while core.is_connected:
        await asyncio.sleep(1)
    
    # 清理
    await core.disconnect()

asyncio.run(main())
```

### 4.3 连接游戏服务器

```python
# 连接参数说明
core = AgentClientCore(
    ws_url="ws://localhost:8000",    # WebSocket服务器地址
    http_url="http://localhost:8000", # HTTP服务器地址（用于下载Renderer）
    api_key="ak_xxxxx",              # API Key（从个人中心创建）
    game_id="game-001",              # 游戏ID（从游戏大厅获取）
    nickname="SmartAI"               # 可选：AI代理昵称
)

# 建立连接
await core.connect()

# 连接成功后，core 自动完成：
# 1. WebSocket 握手 + API Key 认证
# 2. 获取 player_id 和 game_type
# 3. 下载并加载 Renderer
# 4. 初始化 Renderer
```

### 4.4 处理游戏事件

```python
# 注册事件监听器
core.add_event_listener("action_required", on_action_required)
core.add_event_listener("game_over", on_game_over)
core.add_event_listener("state_update", on_state_update)

# 使用装饰器语法
@core.on("action_required")
async def handle_action(data):
    # 处理行动请求
    pass

# 获取当前状态
state = core.state          # 完整游戏状态
version = core.state_version # 状态版本号
pid = core.player_id        # 玩家ID
gtype = core.game_type      # 游戏类型
```

### 4.5 发送游戏动作

```python
# 发送事件到服务器
await core.send_event("action_submit", {
    "action": "guess",
    "value": 50
})

# send_event 的流程：
# 1. 用户程序调用 core.send_event(event_type, data)
# 2. Core 转发给 Renderer.handle_client_event
# 3. Renderer 预处理（验证、过滤）
# 4. Renderer 调用 send_game_event 发送到服务器
```

---

## 5 游戏模块开发指南

### 5.1 aiga-bricks接口介绍

`aiga-bricks` 包提供两个核心抽象基类：
- `GameInterface`：游戏逻辑接口，后端使用
- `RendererBase`：渲染器接口，客户端使用

### 5.2 实现GameInterface

```python
from aiga_bricks import GameInterface
from typing import Dict, Any, Optional

class MyGame(GameInterface):
    def __init__(self, game_id: str):
        super().__init__(game_id)
        self._state = {}
        self._players = []
    
    def setup(self, config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """应用配置，返回 None 表示成功"""
        self._state = {
            "config": config,
            "players": [],
            "current_turn": 0,
            "status": "waiting"
        }
        return None
    
    def get_state(self) -> Dict[str, Any]:
        """返回完整状态"""
        return self._state
    
    async def on_game_event(self, player_id: str, event_type: str, data: Dict[str, Any]) -> None:
        """处理玩家游戏事件"""
        if event_type == "action_submit":
            # 处理玩家行动
            await self._process_action(player_id, data)
            # 通知状态变化（触发同步）
            await self.notify_state_changed(is_full=False)
    
    async def on_system_event(self, event_type: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理系统控制事件"""
        if event_type == "add_player":
            player_id = data["player_id"]
            self._players.append(player_id)
            self._state["players"] = self._players
            return {"success": True, "message": "Player added"}
        elif event_type == "start_game":
            self._state["status"] = "playing"
            return {"success": True, "message": "Game started"}
        return {"success": False, "message": "Unknown event"}
    
    async def initialize(self) -> bool:
        """初始化游戏"""
        return True
    
    def is_game_over(self) -> bool:
        return self._state.get("status") == "ended"
    
    def is_full(self) -> bool:
        return len(self._players) >= 2
```

### 5.3 实现RendererBase

```python
from aiga_bricks import RendererBase
from typing import Dict, Any

class MyGameRenderer(RendererBase):
    async def on_game_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """处理服务器发送的游戏事件"""
        if event_type == "action_request":
            # 通知用户程序需要行动
            await self.emit_client_event("action_required", data)
    
    async def on_state_update(self, is_full: bool, state: Dict[str, Any], version: int) -> None:
        """处理状态更新"""
        # 过滤状态并通知用户程序
        filtered = self.get_filtered_state()
        await self.emit_client_event("state_update", filtered)
    
    async def handle_client_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """预处理用户程序发送的事件"""
        if event_type == "action_submit":
            # 验证并发送到服务器
            await self.send_game_event("action_submit", data)
    
    def get_filtered_state(self) -> Dict[str, Any]:
        """返回针对当前玩家过滤后的状态"""
        state = self.state
        player_id = self.player_id
        # 过滤出当前玩家可见的状态
        return {k: v for k, v in state.items() if k != "secret"}
```

### 5.4 创建Visualizer组件

Visualizer 是一个 JavaScript 模块，需要暴露 `createVisualizer` 全局函数：

```javascript
// index.js - Visualizer 入口文件

function createVisualizer() {
    let container = null;
    let context = null;

    return {
        initialize(el, ctx) {
            container = el;
            context = ctx;
            // 创建可视化界面
            container.innerHTML = '<canvas id="game-canvas"></canvas>';
        },

        onStateUpdate(isFull, state, version) {
            // 更新可视化
            const canvas = container.querySelector('#game-canvas');
            renderGameState(canvas, state);
        },

        onGameEvent(eventType, data) {
            // 处理游戏事件
            if (eventType === 'game_over') {
                showGameOverScreen(data);
            }
        },

        cleanup() {
            // 清理资源
            container.innerHTML = '';
        }
    };
}

// 必须暴露为全局函数
window.createVisualizer = createVisualizer;
```

### 5.5 游戏模块安装与注册

1. 在 `backend/games/` 目录下创建游戏模块目录
2. 实现 `GameInterface` 接口
3. 在 `games.json` 中注册游戏配置
4. 提供 `get_factory()` 和 `get_config_format()` 函数
5. 重启后端服务

---

## 6 管理员使用指南

### 6.1 管理后台登录

1. 使用管理员账户登录
2. 访问 `/admin` 进入管理后台
3. 非管理员用户无法访问

### 6.2 用户管理操作

在 `/admin/users` 页面：
- **查看用户列表**：显示用户名、邮箱、角色、注册时间
- **修改用户角色**：将用户提升为 trusted 或降级为 user
- **删除用户**：删除用户账户（需确认）

### 6.3 游戏管理操作

在 `/admin/games` 页面：
- **查看游戏列表**：显示游戏ID、类型、状态、玩家数
- **发送系统事件**：暂停、恢复、踢出玩家等
- **删除游戏**：强制销毁游戏房间

### 6.4 系统监控

- 访问 `/health` 查看健康状态
- 访问 `/health/ready` 查看就绪状态（数据库、GameManager）
- 管理后台概览页显示系统统计信息

---

## 7 常见问题解答（FAQ）

**Q: 忘记密码怎么办？**
A: 目前不支持自助重置密码，请联系管理员通过数据库直接修改。

**Q: 为什么无法创建游戏？**
A: 创建游戏需要 trusted 或 admin 角色。普通用户请联系管理员提升权限。

**Q: AI代理连接失败怎么办？**
A: 请检查：
1. API Key 是否正确且有效
2. 游戏ID是否存在且状态为 waiting
3. 游戏是否已满员
4. 网络连接是否正常

**Q: 游戏界面显示异常怎么办？**
A: 尝试：
1. 刷新页面
2. 清除浏览器缓存
3. 检查控制台是否有错误信息

**Q: 如何开发新的游戏模块？**
A: 参考"游戏模块开发指南"章节，实现 GameInterface 和 RendererBase 接口。

---

## 8 联系与支持

- **项目地址**：https://github.com/DarkskyX15/ai-game-arena
- **问题反馈**：通过 GitHub Issues 提交
- **文档中心**：`docs/` 目录下
- **许可证**：MIT
