# Frontend 文件概览

> 前端代码文件目录、功能说明和文件间引用关系

---

## 文件目录总览

```
frontend/src/
├── api/                    # API 接口模块
├── stores/                 # Pinia 状态管理
├── views/                  # 页面视图
├── components/             # 可复用组件
├── composables/            # 组合式函数
├── utils/                  # 工具函数
├── router/                 # 路由配置
├── types/                  # TypeScript 类型定义
├── layouts/                # 布局组件
├── plugins/                # 插件配置
├── App.vue                 # 根组件
├── main.ts                 # 入口文件
└── style.css               # 全局样式
```

---

## API 模块

**路径**: `api/`

### client.ts

**功能**: Axios HTTP 客户端配置

**主要内容**:
- 创建 axios 实例，配置 baseURL 和超时
- 请求拦截器：自动添加 JWT Token
- 响应拦截器：处理 401 错误，跳转登录页

### auth.ts

**功能**: 认证相关 API

**导出**:
- `authApi.login()` - 用户登录
- `authApi.register()` - 用户注册
- `authApi.getProfile()` - 获取用户信息
- `authApi.updateProfile()` - 更新用户信息
- `authApi.changePassword()` - 修改密码
- `apiKeyApi.getApiKeys()` - 获取 API Key 列表
- `apiKeyApi.createApiKey()` - 创建 API Key
- `apiKeyApi.deleteApiKey()` - 删除 API Key

### games.ts

**功能**: 游戏相关 API

**导出**:
- `gamesApi.getGames()` - 获取游戏列表
- `gamesApi.getGame()` - 获取游戏详情
- `gamesApi.createGame()` - 创建游戏
- `gamesApi.startGame()` - 启动游戏
- `gamesApi.destroyGame()` - 销毁游戏
- `visualizerApi.getVersion()` - 获取可视化版本
- `visualizerApi.getManifest()` - 获取文件清单
- `visualizerApi.getFile()` - 下载文件
- `gameTypesApi.getGameTypes()` - 获取游戏类型列表

### admin.ts

**功能**: 管理后台 API

**导出**:
- `adminApi.getUsersCount()` - 获取用户数量
- `adminApi.getUsers()` - 获取用户列表
- `adminApi.getUser()` - 获取用户详情
- `adminApi.updateUserRole()` - 更新用户角色
- `adminApi.deleteUser()` - 删除用户
- `adminApi.getGamesCount()` - 获取游戏数量
- `adminApi.getGames()` - 获取游戏列表
- `adminApi.getGame()` - 获取游戏详情
- `adminApi.updateGameStatus()` - 更新游戏状态
- `adminApi.deleteGame()` - 删除游戏

### index.ts

**功能**: API 模块入口，统一导出所有 API

---

## Store 模块

**路径**: `stores/`

### auth.ts

**功能**: 认证状态管理

**State**:
- `token` - JWT Token
- `user` - 用户信息
- `apiKeys` - API Key 列表
- `loading` - 加载状态
- `error` - 错误信息

**Getters**:
- `isLoggedIn` - 是否已登录
- `isAdmin` - 是否管理员
- `isTrusted` - 是否受信任用户

**Actions**:
- `login()` - 登录
- `register()` - 注册
- `fetchProfile()` - 获取用户信息
- `updateProfile()` - 更新用户信息
- `logout()` - 登出

### lobby.ts

**功能**: 游戏大厅状态管理

**State**:
- `games` - 游戏列表
- `skip/limit` - 分页参数
- `selectedStatus` - 状态筛选
- `selectedGameType` - 游戏类型筛选
- `hasMore` - 是否还有更多

**Getters**:
- `filteredGames` - 筛选后的游戏列表

**Actions**:
- `fetchGames()` - 获取游戏列表
- `refreshGames()` - 刷新游戏列表
- `loadMore()` - 加载更多
- `setStatusFilter()` - 设置状态筛选
- `setGameTypeFilter()` - 设置类型筛选

### websocket.ts

**功能**: WebSocket 连接状态管理

**State**:
- `ws` - WebSocket 实例
- `status` - 连接状态
- `lastError` - 最后错误
- `reconnectAttempts` - 重连次数
- `currentGameId` - 当前游戏ID
- `currentConnectionType` - 连接类型

**Getters**:
- `isConnected` - 是否已连接
- `isConnecting` - 是否连接中
- `canReconnect` - 是否可以重连

**Actions**:
- `connect()` - 建立连接
- `disconnect()` - 断开连接
- `sendMessage()` - 发送消息
- `addMessageListener()` - 添加消息监听
- `requestState()` - 请求状态

### gameState.ts

**功能**: 游戏状态管理

**State**:
- `gameState` - 当前游戏状态
- `stateVersion` - 状态版本
- `stateHash` - 状态哈希
- `playerId` - 当前玩家ID
- `gameType` - 游戏类型
- `eventHistory` - 事件历史

**Getters**:
- `currentState` - 当前状态
- `hasState` - 是否有状态

**Actions**:
- `initialize()` - 初始化状态监听
- `handleServerMessage()` - 处理服务器消息
- `applyFullState()` - 应用全量状态
- `applyDeltaState()` - 应用增量状态（JSON Patch）
- `sendGameEvent()` - 发送游戏事件

---

## 视图模块

**路径**: `views/`

### lobby/

#### Lobby.vue

**功能**: 游戏大厅首页，显示游戏列表

**主要功能**:
- 游戏卡片列表展示
- 状态筛选（等待中/进行中/已结束）
- 游戏类型筛选
- 分页加载
- 创建游戏按钮

#### GameDetail.vue

**功能**: 游戏详情页

**主要功能**:
- 显示游戏详细信息
- 玩家列表
- 加入/观看按钮
- 游戏配置信息

#### CreateGame.vue

**功能**: 创建游戏页面

**主要功能**:
- 选择游戏类型
- 配置游戏参数
- 设置房间名称
- 创建游戏

### game/

#### GameRoom.vue

**功能**: 游戏房间页面（支持 play 和 watch 两种模式）

**主要功能**:
- WebSocket 连接管理
- 游戏状态显示
- 可视化渲染（全屏显示）
- 游戏事件发送
- 玩家交互
- 可展开侧边面板（SidePanel）
- 安全确认覆盖层（SecurityConfirmOverlay）

**模式区分**:
- `play` 模式：参与游戏，可以发送事件
- `watch` 模式：观看游戏，只接收状态

**全屏模式**:
- 通过路由 `meta.fullscreen: true` 设置
- 不显示 Header 和 Footer
- VisualizerLoader 占满整个视口
- 侧边面板悬浮覆盖在视口之上

### auth/

#### Login.vue

**功能**: 用户登录页面

#### Register.vue

**功能**: 用户注册页面

#### Profile.vue

**功能**: 个人资料页面

**主要功能**:
- 显示用户信息
- 修改用户名/邮箱
- 修改密码
- API Key 管理

### admin/

#### AdminLayout.vue

**功能**: 管理后台布局

#### AdminDashboard.vue

**功能**: 管理后台首页，显示统计数据

#### UserManagement.vue

**功能**: 用户管理页面

#### GameManagement.vue

**功能**: 游戏管理页面

---

## 组件模块

**路径**: `components/`

### game/

#### GameCard.vue

**功能**: 游戏卡片组件

**Props**:
- `game` - 游戏信息

**功能**:
- 显示游戏基本信息
- 显示玩家数量
- 点击进入详情

#### VisualizerLoader.vue

**功能**: 可视化加载器组件

**Props**:
- `gameType` - 游戏类型
- `gameId` - 游戏ID
- `mode` - 模式（'player' | 'viewer'）

**功能**:
- 加载游戏可视化组件
- 显示加载进度
- 错误处理和重试
- 渲染游戏状态

### 游戏房间组件

#### SidePanel.vue

**功能**: 可展开侧边面板组件

**Props**:
- `game` - 游戏信息
- `mode` - 模式（'player' | 'viewer'）
- `isHost` - 是否为房主
- `currentUserId` - 当前用户ID
- `isOpen` - 是否展开

**功能**:
- 显示平台 Logo 和当前模式
- 显示游戏房间基本信息
- 显示操作按钮（开始游戏、退出房间）
- 显示玩家列表和在线状态
- 支持手动刷新数据
- 展开/收起动画

#### SecurityConfirmOverlay.vue

**功能**: 安全确认覆盖层组件

**Props**:
- `gameType` - 游戏类型
- `visible` - 是否显示

**功能**:
- 显示安全警告信息
- 显示游戏类型和来源（当前 host）
- 确认/取消按钮
- 返回大厅功能

#### OpenPanelButton.vue

**功能**: 展开侧边面板按钮组件

**功能**:
- 悬浮在游戏视口上
- 点击展开侧边面板
- 面板展开时自动隐藏

### config-form/

#### ConfigItem.vue

**功能**: 配置项组件

### GameConfigForm.vue

**功能**: 游戏配置表单组件

---

## 组合式函数

**路径**: `composables/`

### useVisualizerLoader.ts

**功能**: 可视化加载逻辑

**导出**:
- `status` - 加载状态
- `progress` - 加载进度
- `error` - 错误信息
- `isLoading` - 是否加载中
- `isReady` - 是否就绪
- `loadVisualizer()` - 加载可视化
- `render()` - 渲染状态
- `updateState()` - 更新状态
- `cleanup()` - 清理资源
- `reload()` - 重新加载

---

## 工具函数

**路径**: `utils/`

### visualizerCache.ts

**功能**: 可视化组件缓存管理

**导出**:
- `visualizerCache.hasValidCache()` - 检查有效缓存
- `visualizerCache.getFile()` - 获取缓存文件
- `visualizerCache.saveFiles()` - 保存文件到缓存
- `visualizerCache.clearCache()` - 清除缓存

---

## 其他文件

### router/index.ts

**功能**: Vue Router 配置

**主要内容**:
- 路由定义
- 路由守卫（认证、权限）
- 动态路由参数

### types/index.ts

**功能**: TypeScript 类型定义

**主要类型**:
- `User` - 用户类型
- `Game` - 游戏类型
- `GameStatus` - 游戏状态
- `PlayerInfo` - 玩家信息
- `ClientMessage` - 客户端消息
- `ServerMessage` - 服务器消息
- 等等

### layouts/MainLayout.vue

**功能**: 主布局组件

**主要内容**:
- 导航栏
- 侧边栏
- 内容区域
- 页脚

### plugins/element-plus.ts

**功能**: Element Plus 插件配置

### App.vue

**功能**: 根组件

### main.ts

**功能**: 应用入口文件

### style.css

**功能**: 全局样式

---

## 文件引用关系

```
┌─────────────────────────────────────────────────────────┐
│                     文件引用关系                         │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  ┌─────────────┐                                         │
│  │   main.ts   │                                         │
│  └──────┬──────┘                                         │
│         │ 导入                                            │
│         ▼                                                 │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐   │
│  │   App.vue   │◄───│   Router    │◄───│   Stores    │   │
│  └─────────────┘    └─────────────┘    └──────┬──────┘   │
│                                               │          │
│         ┌─────────────────────────────────────┘          │
│         │                                                │
│         ▼                                                │
│  ┌─────────────┐    ┌─────────────┐                     │
│  │     API     │◄───│   Views     │                     │
│  └─────────────┘    └──────┬──────┘                     │
│                            │                            │
│                            ▼                            │
│                   ┌─────────────────┐                   │
│                   │   Components    │                   │
│                   │  Composables    │                   │
│                   └─────────────────┘                   │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

---

## 相关文档

| 文档 | 说明 |
|------|------|
| [README.md](./README.md) | 模块概览 |
| [important-systems.md](./important-systems.md) | 重要系统说明 |

---

*文档版本: 2026-04-06*
