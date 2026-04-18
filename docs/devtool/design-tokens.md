# DevTool 设计变量规范

本文档整理了 DevTool 前端项目中使用的所有设计变量，包括颜色、长度、字号、动画等，用于后续主题开发和设计系统维护。

**注意：具体色值请参考 CSS 文件：**
- 夜间模式：`src/styles/variables.css`
- 日间模式：`src/styles/variables-light.css`

---

## 1. 颜色系统

### 1.1 主色调

| 变量名 | 用途 |
|--------|------|
| `--color-primary` | 主强调色（按钮激活、标题、选中状态） |
| `--color-primary-hover` | 主色悬停状态 |
| `--color-secondary` | 次要色（边框、分隔线、悬停背景） |
| `--color-secondary-hover` | 次要色悬停状态 |

### 1.2 背景色

| 变量名 | 用途 |
|--------|------|
| `--color-bg-base` | 页面基础背景色 |
| `--color-bg-panel` | 面板背景色 |
| `--color-bg-container` | 容器背景色（工具栏切换按钮） |
| `--color-bg-card` | 卡片/列表项背景色 |
| `--color-bg-input` | 输入框背景色 |

### 1.3 边框色

| 变量名 | 用途 |
|--------|------|
| `--color-border-default` | 默认边框（面板分隔、区块分隔） |
| `--color-border-accent` | 强调边框（按钮、输入框） |

### 1.4 文字色

| 变量名 | 用途 |
|--------|------|
| `--color-text-primary` | 主要文字 |
| `--color-text-secondary` | 次要文字（标签、时间戳） |
| `--color-text-muted` | 弱化文字（占位符） |

### 1.5 状态色

| 变量名 | 用途 |
|--------|------|
| `--color-info` | 信息状态（C2S 方向、info 日志） |
| `--color-success` | 成功状态（S2C 方向） |
| `--color-warning` | 警告状态（warn 日志） |
| `--color-error` | 错误状态（error 日志） |

---

## 2. 长度/间距系统

### 2.1 布局尺寸

| 变量名 | 值 | 用途 |
|--------|-----|------|
| `--layout-panel-fixed-width` | `66.67vw` | 面板内容固定宽度 |
| `--layout-panel-collapsed` | `40px` | 面板收起状态宽度 |
| `--layout-toolbar-height` | `40px` | 工具栏高度 |
| `--layout-toolbar-btn-size` | `32px` / `36px` | 工具栏按钮尺寸 |

### 2.2 间距

| 变量名 | 值 | 用途 |
|--------|-----|------|
| `--space-xs` | `2px` | 极小间距（事件列表项间隙） |
| `--space-sm` | `4px` | 小间距（标签、内边距） |
| `--space-md` | `6px` / `8px` | 中间距（按钮组间隙、区块间距） |
| `--space-lg` | `10px` / `12px` | 大间距（面板内边距） |
| `--space-xl` | `16px` / `20px` | 极大间距（浮动工具栏定位） |

### 2.3 圆角

| 变量名 | 值 | 用途 |
|--------|-----|------|
| `--radius-sm` | `2px` | 小圆角（标签、日志级别） |
| `--radius-md` | `3px` / `4px` | 中圆角（按钮、输入框） |
| `--radius-lg` | `6px` / `8px` | 大圆角（容器、面板） |

---

## 3. 字号系统

| 变量名 | 值 | 用途 |
|--------|-----|------|
| `--font-size-xs` | `11px` | 超小字（时间戳、方向标签） |
| `--font-size-sm` | `12px` / `13px` | 小字（正文、按钮、列表项） |
| `--font-size-md` | `14px` | 中字（区块标题、游戏信息） |
| `--font-size-lg` | `16px` | 大字（切换按钮图标） |
| `--font-size-xl` | `36px` | 超大字（游戏棋盘格子） |

### 字重

| 变量名 | 值 | 用途 |
|--------|-----|------|
| `--font-weight-normal` | `400` / `500` | 正常文字 |
| `--font-weight-bold` | `600` / `700` | 粗体（标题、强调按钮） |

---

## 4. 动画系统

### 4.1 时长

| 变量名 | 值 | 用途 |
|--------|-----|------|
| `--duration-fast` | `0.15s` | 快速（按钮悬停、颜色变化） |
| `--duration-normal` | `0.2s` / `0.25s` | 正常（面板切换、工具栏展开） |
| `--duration-slow` | `0.3s` | 慢速（面板宽度变化） |

### 4.2 缓动函数

| 变量名 | 值 | 用途 |
|--------|-----|------|
| `--ease-default` | `ease` | 默认缓动 |
| `--ease-smooth` | `cubic-bezier(0.4, 0, 0.2, 1)` | 平滑缓动（Material Design 标准） |

### 4.3 动画效果

| 动画名 | 效果 | 用途 |
|--------|------|------|
| `panel-slide` | 左右滑动 + 淡入淡出 | Renderer/Visualizer 切换 |
| `toolbar-expand` | max-width + opacity 变化 | 工具栏展开/收起 |
| `icon-rotate` | rotate(180deg) | 切换按钮箭头旋转 |

---

## 5. 组件颜色映射

组件样式仅使用上述颜色系统中的变量，不单独定义颜色。

### 5.1 浮动工具栏 (FloatingToolbar)

| 元素 | 背景色 | 边框色 | 文字色 |
|------|--------|--------|--------|
| 容器 | `--color-bg-panel` | `--color-border-accent` | - |
| 切换按钮 | `--color-bg-container` | - | `--color-text-primary` |
| 功能按钮（默认） | transparent | `--color-border-accent` | `--color-text-primary` |
| 功能按钮（激活） | `--color-primary` | `--color-primary` | `--color-text-primary` |

### 5.2 面板 (LeftPanel/RightPanel)

| 元素 | 背景色 | 边框色 | 文字色 |
|------|--------|--------|--------|
| 面板容器 | `--color-bg-panel` | `--color-border-default` | - |
| 区块标题 | - | `--color-border-default` | `--color-primary` |
| 内容区域 | `--color-bg-card` | - | `--color-text-primary` |

### 5.3 事件列表

| 元素 | 背景色 | 边框色 | 文字色 |
|------|--------|--------|--------|
| 列表项（默认） | `--color-bg-card` | - | `--color-text-primary` |
| 列表项（悬停） | `--color-secondary` | - | `--color-text-primary` |
| 列表项（激活） | `--color-primary` | - | `--color-text-primary` |
| 方向标签 C2S | `--color-info` | - | `--color-text-primary` |
| 方向标签 S2C | `--color-success` | - | `--color-text-primary` |

### 5.4 控制台输出

| 元素 | 背景色 | 边框色 | 文字色 |
|------|--------|--------|--------|
| 容器 | `--color-bg-card` | - | `--color-text-primary` |
| 时间戳 | - | - | `--color-text-secondary` |
| 日志级别 info | `--color-info` | - | `--color-text-primary` |
| 日志级别 warn | `--color-warning` | - | `--color-text-primary` |
| 日志级别 error | `--color-error` | - | `--color-text-primary` |

### 5.5 按钮

| 类型 | 背景色 | 边框色 | 文字色 |
|------|--------|--------|--------|
| 默认 | `--color-bg-container` | `--color-border-accent` | `--color-text-primary` |
| 悬停 | `--color-secondary` | `--color-border-accent` | `--color-text-primary` |
| 危险 | `--color-primary` | `--color-primary` | `--color-text-primary` |
| 标签（默认） | `--color-bg-card` | - | `--color-text-primary` |
| 标签（激活） | `--color-primary` | - | `--color-text-primary` |

### 5.6 Visualizer 预览区

| 元素 | 背景色 | 边框色 | 文字色 |
|------|--------|--------|--------|
| 预览容器 | `--color-bg-container` | - | - |
| 游戏棋盘 | `--color-secondary` | - | - |
| 棋盘格子 | `--color-bg-base` | - | `--color-text-primary` |
| 游戏信息 | - | - | `--color-text-primary` |

---

## 6. 主题适配

### 6.1 夜间模式（当前默认）

- 主色调：蓝色系（开发者工具风格）
- 背景：深灰色系
- 文字：浅灰色系

**参考文件：** `src/styles/variables.css`

### 6.2 日间模式 (Light Theme)

- 主强调色：青绿色 `#39c5bb`
- 背景：浅灰色系
- 文字：深灰色系

**参考文件：** `src/styles/variables-light.css`

**主题切换方式：**

```css
/* 夜间模式（默认） */
:root { ... }

/* 日间模式 */
:root[data-theme="light"] { ... }
```

通过 JavaScript 设置 `data-theme` 属性切换：

```javascript
// 切换到日间模式
document.documentElement.setAttribute('data-theme', 'light');

// 切换到夜间模式
document.documentElement.removeAttribute('data-theme');
```

---

## 7. 文件关联

| 文件 | 主要使用变量 |
|------|-------------|
| `FloatingToolbar.vue` | 颜色系统、间距、圆角、动画时长 |
| `LeftPanel.vue` | 背景色、切换动画 |
| `RightPanel.vue` | 颜色系统、间距、字号 |
| `RendererView.vue` | 颜色系统、间距、字号、圆角 |
| `VisualizerView.vue` | 颜色系统、间距、字号 |
| `DevToolsLayout.vue` | 背景色、边框色 |
| `App.vue` | 背景色、文字色 |
