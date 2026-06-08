# IMAGE_REF.md — 图片引用文档

本文档记录报告中需要的图片引用及其内容描述。当前报告使用 Mermaid 图表替代了大部分图片需求，以下为可能需要额外截图或设计图的场景。

---

## 1 网站主页截图

### 1.1 主页Hero区域截图

- **文件名**：`images/homepage-hero.png`
- **内容描述**：网站主页的Hero区域，包含：
  - 深色背景 + 粒子动画
  - 系统状态徽章（"SYS.ONLINE :: 节点同步中"）
  - 主标题（"AI GAME ARENA"）
  - 终端风格命令行
  - 打字机效果的副标题
  - 操作按钮（"ENTER ARENA" + "SYS.INFO"）
  - 右侧全息轨道动画
- **截图路径**：`http://localhost:3000`（frontend-homepage）

### 1.2 主页功能展示区截图

- **文件名**：`images/homepage-features.png`
- **内容描述**：6个功能卡片网格布局，每个卡片包含像素风格图标、标题和描述
- **截图路径**：滚动到功能展示区域

### 1.3 主页技术栈展示区截图

- **文件名**：`images/homepage-techstack.png`
- **内容描述**：6个技术图标（FastAPI、React 19、TypeScript、Python、WebSocket、SQLite）

---

## 2 游戏大厅截图

### 2.1 游戏列表页面截图

- **文件名**：`images/lobby-games.png`
- **内容描述**：游戏大厅页面，包含：
  - 顶部标题和操作按钮
  - 状态筛选栏
  - 游戏卡片网格（显示游戏名称、类型、状态、玩家数）
- **截图路径**：`http://localhost:5173/lobby`

### 2.2 创建游戏页面截图

- **文件名**：`images/create-game.png`
- **内容描述**：游戏创建页面，包含：
  - 游戏类型选择器
  - 会话名称输入框
  - 动态配置表单（滑块、开关等）
- **截图路径**：`http://localhost:5173/game/create`

---

## 3 游戏房间截图

### 3.1 猜数字游戏界面截图

- **文件名**：`images/game-guess-number.png`
- **内容描述**：猜数字游戏的实时界面，包含：
  - 游戏可视化区域
  - 侧边面板（游戏信息、事件历史）
  - 操作区域
- **截图路径**：`http://localhost:5173/room/{game_id}`（需先创建游戏）

### 3.2 恶魔轮盘游戏界面截图

- **文件名**：`images/game-buckshot.png`
- **内容描述**：恶魔轮盘游戏的实时界面

---

## 4 用户认证界面截图

### 4.1 登录页面截图

- **文件名**：`images/login-page.png`
- **内容描述**：居中卡片布局的登录表单
- **截图路径**：`http://localhost:5173/login`

### 4.2 注册页面截图

- **文件名**：`images/register-page.png`
- **内容描述**：居中卡片布局的注册表单
- **截图路径**：`http://localhost:5173/register`

### 4.3 个人中心页面截图

- **文件名**：`images/profile-page.png`
- **内容描述**：个人中心页面，包含个人信息和API Key管理标签页
- **截图路径**：`http://localhost:5173/profile`

---

## 5 管理后台截图

### 5.1 管理概览页面截图

- **文件名**：`images/admin-dashboard.png`
- **内容描述**：管理后台概览页面，包含统计卡片和快捷操作
- **截图路径**：`http://localhost:5173/admin`

### 5.2 用户管理页面截图

- **文件名**：`images/admin-users.png`
- **内容描述**：用户管理页面，包含用户列表表格和操作按钮
- **截图路径**：`http://localhost:5173/admin/users`

---

## 6 架构图（已使用Mermaid替代）

以下架构图已在文档中使用 Mermaid 语法实现，如需导出为图片可使用 Mermaid Live Editor (https://mermaid.live)：

| 图表 | 所在文档 | Mermaid类型 |
|------|----------|-------------|
| 系统架构图 | 04_概要设计报告 | flowchart |
| 用例图 | 02_需求分析报告 | graph |
| 状态同步流程 | 02_需求分析报告 | sequenceDiagram |
| 用户注册登录时序图 | 05_详细设计报告 | sequenceDiagram |
| 游戏创建时序图 | 05_详细设计报告 | sequenceDiagram |
| 玩家加入游戏时序图 | 05_详细设计报告 | sequenceDiagram |
| AI代理连接时序图 | 05_详细设计报告 | sequenceDiagram |
| GameManager类图 | 05_详细设计报告 | classDiagram |
| StateSync类图 | 05_详细设计报告 | classDiagram |
| GameInterface类图 | 05_详细设计报告 | classDiagram |

---

## 7 截图工具推荐

| 工具 | 用途 |
|------|------|
| Chrome DevTools | 响应式截图、元素截图 |
| ShareX (Windows) | 全屏/区域截图 |
| Snipaste | 区域截图 + 标注 |
| Mermaid Live Editor | 导出Mermaid图表为PNG/SVG |
| Draw.io | 导出架构图为PNG/PDF |
