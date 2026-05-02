# 游戏模块调试标记（Markers）设计方案

> **版本**: v1.0  
> **更新日期**: 2026-04-27  
> **状态**: 待审核

---

## 一、背景与动机

### 1.1 当前问题

DevTool 前端中，多个组件的调试配置是**硬编码**的：

| 位置 | 硬编码内容 | 问题 |
|------|-----------|------|
| [RendererView.vue](file:///c:/Users/Darksky/Desktop/Ds_Projects/FullStack/ai-game-arena/frontend-devtool/src/components/RendererView.vue#L147-L154) | `clientEventTypes` 事件列表 | 每个游戏的客户端事件不同，硬编码无法覆盖 |
| [RendererView.vue](file:///c:/Users/Darksky/Desktop/Ds_Projects/FullStack/ai-game-arena/frontend-devtool/src/components/RendererView.vue#L168-L183) | `watch(selectedClientEventType)` 默认数据 | 事件默认包体因游戏而异 |
| [RendererView.vue](file:///c:/Users/Darksky/Desktop/Ds_Projects/FullStack/ai-game-arena/frontend-devtool/src/components/RendererView.vue#L113-L116) | `stateInfoData` 仅含 `PlayerID`/`Nickname` | 无法展示游戏特定的状态速查字段 |
| [RendererView.vue](file:///c:/Users/Darksky/Desktop/Ds_Projects/FullStack/ai-game-arena/frontend-devtool/src/components/RendererView.vue#L253-L256) | `getEventPreview()` 用 `JSON.stringify` 截断 | 事件副标题不精炼，无关键字段提取 |
| [RightPanel.vue](file:///c:/Users/Darksky/Desktop/Ds_Projects/FullStack/ai-game-arena/frontend-devtool/src/components/RightPanel.vue#L151-L162) | `eventTypes` system/game 事件列表 | 自定义 game 事件无法声明 |
| [RightPanel.vue](file:///c:/Users/Darksky/Desktop/Ds_Projects/FullStack/ai-game-arena/frontend-devtool/src/components/RightPanel.vue#L83-L91) | `stateInfoData` 仅含 `GameID`/`Status`/`Version`/`Players` | 无法展示游戏特定的服务端状态字段 |

### 1.2 目标

允许游戏模块开发者在 `server.py` / `renderer.py` 中**声明式注册**调试标记信息，DevServer 通过 HTTP API 交付给 DevTool 前端，前端按需消费以替换所有硬编码。

---

## 二、命名约定

| 概念 | 名称 |
|------|------|
| Python 模块 | `aiga_bricks.utils.markers` |
| HTTP 端点 | `GET /api/markers` |
| 前端 Store 方法 | `fetchMarkers()` |
| 注册函数前缀 | `mark_` |
| 注册表重置函数 | `reset_markers()` |
| 注册表获取函数 | `get_markers()` |

---

## 三、架构概览

```
┌─ 游戏模块 server.py ──────────────────────────────────────────────┐
│  from aiga_bricks.utils.markers import (                          │
│      mark_event_descriptor, mark_server_descriptor,              │
│      mark_renderer_descriptor, mark_client_actions,              │
│      mark_game_actions,                                          │
│  )                                                                │
│                                                                    │
│  mark_event_descriptor({              # → EventInspector 副标题   │
│      "guess_result": ["player_id", "result"],                    │
│      "round_started": ["round"],                                 │
│  })                                                               │
│                                                                    │
│  mark_server_descriptor([             # → RightPanel StateInsp.  │
│      ("round", "当前回合"),            #    侧边栏速查列表         │
│      ("status", "游戏状态"),                                     │
│  ])                                                               │
│                                                                    │
│  mark_game_actions({                  # → RightPanel 事件模拟     │
│      "round_started": {"round": 1, "target_range": [1,100]},    │
│      "guess_result":   {"player_id": "p1", "result": "too_low"},│
│  })                                                               │
└───────────────────────────────────────────────────────────────────┘

┌─ 游戏模块 renderer.py ────────────────────────────────────────────┐
│  from aiga_bricks.utils.markers import (                          │
│      mark_renderer_descriptor, mark_client_actions,              │
│  )                                                                │
│                                                                    │
│  mark_renderer_descriptor([           # → RendererView StateInsp.│
│      ("is_my_turn", "是否我方回合"),                               │
│      ("remaining_guesses", "剩余次数"),                           │
│  ])                                                               │
│                                                                    │
│  mark_client_actions({                # → RendererView 事件模拟   │
│      "action_submit": ("game",        # group → GroupedList 分组  │
│          {"guess": 50}),              # default_data → 编辑器预填  │
│      "leave": ("system", {}),                                    │
│  })                                                               │
└───────────────────────────────────────────────────────────────────┘

        ▼ 模块 import 时自动注册到全局单例

┌─ aiga_bricks.utils.markers ───────────────────────────────────────┐
│                                                                    │
│  _registry: MarkersRegistry  (全局单例, threading.Lock 保护)      │
│  ├─ event_descriptor:    dict[str, list[str]]                    │
│  ├─ server_descriptor:   list[tuple[str,str]]                    │
│  ├─ renderer_descriptor: list[tuple[str,str]]                    │
│  ├─ visualizer_descriptor: list[tuple[str,str]]                  │
│  ├─ client_actions:      dict[str, tuple[str, dict]]             │
│  └─ game_actions:        dict[str, dict]                         │
│                                                                    │
│  reset_markers()  → 清空注册表 (reload 时调用)                    │
│  get_markers()    → 返回注册表快照                                │
└───────────────────────────────────────────────────────────────────┘

        ▼ DevServer._load_game_module() 后收集

┌─ DevServer (devtools/server.py) ──────────────────────────────────┐
│                                                                    │
│  _load_game_module():                                             │
│    reset_markers()              # ← 清空旧数据                    │
│    ModuleLoader.load_module()   # → import 触发 mark_xxx 注册     │
│                                                                    │
│  _register_routes():                                              │
│    @app.get("/api/markers")     # ← HTTP 端点                     │
│    async def markers():                                           │
│        return asdict(get_markers())                               │
└───────────────────────────────────────────────────────────────────┘

        ▼ HTTP GET /api/markers

┌─ DevTool 前端 ────────────────────────────────────────────────────┐
│                                                                    │
│  websocket.ts store:                                              │
│    markers: ref<MarkersPayload | null>                            │
│    fetchMarkers()  →  GET /api/markers  →  markers.value = resp  │
│                                                                    │
│  RendererView.vue:                                                │
│    clientEventTypes ← markers.client_actions                     │
│    stateInfoData    ← markers.renderer_descriptor                 │
│    事件 subtitle    ← markers.event_descriptor                    │
│                                                                    │
│  RightPanel.vue:                                                  │
│    事件模拟类型     ← markers.game_actions                         │
│    stateInfoData    ← markers.server_descriptor                   │
│    事件 subtitle    ← markers.event_descriptor                    │
│                                                                    │
│  VisualizerView.vue:                                              │
│    stateInfoData    ← markers.visualizer_descriptor               │
│    事件 subtitle    ← markers.event_descriptor                    │
└───────────────────────────────────────────────────────────────────┘
```

---

## 四、核心实现

### 4.1 文件结构

```
python-package/aiga-bricks/aiga_bricks/
├── utils/
│   ├── __init__.py               # 导出 markers 模块的公共符号
│   ├── relog.py                  # 日志捕获（已有）
│   └── markers.py                # ★ 新建：调试标记注册系统
```

### 4.2 `aiga_bricks/utils/markers.py`

```python
"""
调试标记注册系统

提供游戏模块向 DevTool 前端声明调试配置和模板的注册函数。
借鉴 relog.py 的全局注册表 + 线程锁模式。

设计原则：
- 零侵入：不注册的模块不受影响，前端回退到默认行为
- 声明式：在模块顶层调用 mark_xxx 函数，import 时自动注册
- 热重载兼容：reset_markers() 清空旧数据
- REST 交付：DevServer 通过 HTTP API 暴露给前端
"""

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional, Tuple
import threading


@dataclass
class MarkersRegistry:
    """
    游戏模块调试标记注册表

    字段说明：
    - event_descriptor:  事件副标题提取规则
    - server_descriptor: 服务端游戏状态速查字段（→ RightPanel StateInspector）
    - renderer_descriptor: Renderer 状态速查字段（→ RendererView StateInspector）
    - visualizer_descriptor: Visualizer 状态速查字段（→ VisualizerView）
    - client_actions:  Renderer 客户端可发送的自定义事件（→ RendererView 事件模拟）
    - game_actions:      服务端可模拟的游戏事件（→ RightPanel 事件模拟）
    """
    event_descriptor: Dict[str, List[str]] = field(default_factory=dict)
    server_descriptor: List[Tuple[str, str]] = field(default_factory=list)
    renderer_descriptor: List[Tuple[str, str]] = field(default_factory=list)
    visualizer_descriptor: List[Tuple[str, str]] = field(default_factory=list)
    client_actions: Dict[str, Tuple[str, Dict[str, Any]]] = field(default_factory=dict)
    game_actions: Dict[str, Dict[str, Any]] = field(default_factory=dict)


# 全局注册表（线程安全）
_registry: Optional[MarkersRegistry] = None
_lock = threading.Lock()


def _get_registry() -> MarkersRegistry:
    """获取全局注册表（懒初始化）"""
    global _registry
    with _lock:
        if _registry is None:
            _registry = MarkersRegistry()
        return _registry


def reset_markers() -> None:
    """清空注册表（DevServer reload 前调用）"""
    global _registry
    with _lock:
        _registry = None


def get_markers() -> MarkersRegistry:
    """获取当前注册表快照（DevServer HTTP API 调用）"""
    return _get_registry()


# ========== 注册函数（供游戏模块使用） ==========


def mark_event_descriptor(descriptor: Dict[str, List[str]]) -> None:
    """
    注册事件副标题提取规则

    用于 EventInspector 中事件卡片的 subtitle 生成。
    匹配字典键的事件会从消息包体中取出对应列表中的字段值，
    以逗号拼接后显示为副标题预览。

    Args:
        descriptor: {event_type: [field_name, ...]}

    Example:
        mark_event_descriptor({
            "guess_result": ["player_id", "result"],
            "round_started": ["round"],
        })
        # 收到 guess_result 事件 data={"player_id":"p1","result":"too_low",...}
        # → 副标题显示: "p1, too_low"
    """
    registry = _get_registry()
    registry.event_descriptor.update(descriptor)


def mark_server_descriptor(descriptor: List[Tuple[str, str]]) -> None:
    """
    注册服务端游戏状态速查字段列表

    用于 RightPanel 中 StateInspector 侧边栏的 infoData 生成。
    列表中每项为 (state_key, display_label)。

    Args:
        descriptor: [(state_key, display_label), ...]

    Example:
        mark_server_descriptor([
            ("round", "当前回合"),
            ("status", "游戏状态"),
            ("total_rounds", "总轮数"),
        ])
    """
    registry = _get_registry()
    registry.server_descriptor.extend(descriptor)


def mark_renderer_descriptor(descriptor: List[Tuple[str, str]]) -> None:
    """
    注册 Renderer 状态速查字段列表

    用于 RendererView 中 StateInspector 侧边栏的 infoData 生成。
    列表中每项为 (state_key, display_label)。

    Args:
        descriptor: [(state_key, display_label), ...]

    Example:
        mark_renderer_descriptor([
            ("is_my_turn", "是否我方回合"),
            ("remaining_guesses", "剩余猜测次数"),
        ])
    """
    registry = _get_registry()
    registry.renderer_descriptor.extend(descriptor)


def mark_visualizer_descriptor(descriptor: List[Tuple[str, str]]) -> None:
    """
    注册 Visualizer 状态速查字段列表

    用于 VisualizerView 中信息面板的 infoData 生成。
    列表中每项为 (state_key, display_label)。

    Args:
        descriptor: [(state_key, display_label), ...]

    Example:
        mark_visualizer_descriptor([
            ("current_player", "当前玩家"),
            ("move_count", "已走步数"),
        ])
    """
    registry = _get_registry()
    registry.visualizer_descriptor.extend(descriptor)


def mark_client_actions(actions: Dict[str, Tuple[str, Dict[str, Any]]]) -> None:
    """
    注册 Renderer 客户端可发送的自定义事件

    用于 RendererView 中客户端事件模拟面板。
    - 字典键：事件名称（用作 GroupedList 的 key/label）
    - Tuple[0]：分组名（"game" / "system"，用于 GroupedList 分组）
    - Tuple[1]：示例包体（选中后预填到 CodeMirrorEditor）

    Args:
        actions: {event_name: (group_name, example_payload)}

    Example:
        mark_client_actions({
            "action_submit": ("game", {"guess": 50}),
            "leave": ("system", {}),
        })
    """
    registry = _get_registry()
    registry.client_actions.update(actions)


def mark_game_actions(actions: Dict[str, Dict[str, Any]]) -> None:
    """
    注册服务端可模拟的游戏事件

    用于 RightPanel 中事件模拟面板的 "game" 分组。
    - 字典键：事件名称（显示在 GroupedList 中）
    - 字典值：示例包体（选中后预填到 CodeMirrorEditor）

    注意：system 类型的事件（start_game, force_stop, force_pause 等）
    由 DevTool 前端内置，不需要通过此函数注册。

    Args:
        actions: {event_type: example_payload}

    Example:
        mark_game_actions({
            "round_started": {"round": 1, "target_range": [1, 100]},
            "guess_result": {"player_id": "p1", "result": "too_low"},
        })
    """
    registry = _get_registry()
    registry.game_actions.update(actions)
```

### 4.3 更新 `aiga_bricks/utils/__init__.py`

```python
"""
AIGA 工具函数子包

提供日志捕获、调试标记等通用工具。
"""

from .relog import relog, capture_log, irelog, capture_ilog
from .markers import (
    # 注册表管理
    reset_markers,
    get_markers,
    # 注册函数
    mark_event_descriptor,
    mark_server_descriptor,
    mark_renderer_descriptor,
    mark_visualizer_descriptor,
    mark_client_actions,
    mark_game_actions,
    # 类型
    MarkersRegistry,
)

__all__ = [
    # relog
    "relog", "capture_log", "irelog", "capture_ilog",
    # markers - 管理
    "reset_markers", "get_markers",
    # markers - 注册函数
    "mark_event_descriptor",
    "mark_server_descriptor",
    "mark_renderer_descriptor",
    "mark_visualizer_descriptor",
    "mark_client_actions",
    "mark_game_actions",
    # markers - 类型
    "MarkersRegistry",
]
```

### 4.4 DevServer 集成（`devtools/server.py`）

**变更 A**：`_load_game_module()` 开头调用 `reset_markers()`：

```python
async def _load_game_module(self) -> bool:
    from aiga_bricks.utils.markers import reset_markers
    reset_markers()  # 清除上一次加载的标记数据
    # ... 原有逻辑 ...
```

**变更 B**：`_register_routes()` 中新增 HTTP 端点：

```python
from aiga_bricks.utils.markers import get_markers
from dataclasses import asdict

@app.get(self._get_api_path("/markers"))
async def markers_endpoint():
    """返回游戏模块注册的调试标记信息"""
    info = get_markers()
    return {
        "event_descriptor": info.event_descriptor,
        "server_descriptor": info.server_descriptor,
        "renderer_descriptor": info.renderer_descriptor,
        "visualizer_descriptor": info.visualizer_descriptor,
        "client_actions": {
            k: {"group": v[0], "default_data": v[1]}
            for k, v in info.client_actions.items()
        },
        "game_actions": info.game_actions,
    }
```

> **说明**：`client_actions` 的 tuple 在序列化时转为带 key 的 dict，方便前端消费。
> `MarkersRegistry` 使用 `list[tuple]` 而非 `list[dict]`，因为 `dataclasses.asdict` 对 tuple 的处理不理想，
> 所以这里手动构造 JSON-serializable 的返回值。

### 4.5 前端接入（`websocket.ts` store）

**新增方法**：

```typescript
// 类型定义
interface MarkersPayload {
  event_descriptor: Record<string, string[]>;
  server_descriptor: [string, string][];
  renderer_descriptor: [string, string][];
  visualizer_descriptor: [string, string][];
  client_actions: Record<string, { group: string; default_data: Record<string, any> }>;
  game_actions: Record<string, Record<string, any>>;
}

// State
const markers = ref<MarkersPayload | null>(null);

// Action
async function fetchMarkers(): Promise<void> {
  try {
    const resp = await fetch(`${API_BASE}/markers`);
    if (resp.ok) {
      markers.value = await resp.json();
    }
  } catch (e) {
    console.error('[WS] Failed to fetch markers:', e);
  }
}
```

**调用时机**：在 `connect()` 成功后调用 `fetchMarkers()`，在 `reload` 成功后重新调用。

### 4.6 前端组件消费

#### RendererView.vue

```typescript
// 客户端事件类型 → 从 markers.client_actions 构建
const clientEventTypes = computed<ClientEventTypeItem[]>(() => {
  const actions = wsStore.markers?.client_actions;
  if (actions) {
    return Object.entries(actions).map(([key, val]) => ({
      key,
      label: key,
      group: val.group as 'game' | 'system',
    }));
  }
  // 回退到默认列表
  return DEFAULT_CLIENT_EVENT_TYPES;
});

// 选中事件时预填默认数据 → 从 markers.client_actions 查找
watch(selectedClientEventType, (type) => {
  const actions = wsStore.markers?.client_actions;
  if (actions && actions[type]) {
    clientEventData.value = JSON.stringify(actions[type].default_data, null, 2);
  } else {
    // 回退到硬编码逻辑
    applyHardcodedDefault(type);
  }
}, { immediate: true });

// 状态速查 → markers.renderer_descriptor
const stateInfoData = computed(() => {
  const baseData: Record<string, string | number> = {
    PlayerID: instanceData.value?.playerId || '-',
    Nickname: instanceData.value?.nickname || '-',
  };
  const desc = wsStore.markers?.renderer_descriptor;
  if (desc && instanceData.value?.filteredState) {
    for (const [key, label] of desc) {
      const val = instanceData.value.filteredState[key];
      if (val !== undefined) {
        baseData[label] = typeof val === 'object' ? JSON.stringify(val) : val;
      }
    }
  }
  return baseData;
});

// 事件副标题 → markers.event_descriptor
function getEventPreview(event: DevEvent): string {
  const desc = wsStore.markers?.event_descriptor;
  if (desc && desc[event.type]) {
    const fields = desc[event.type];
    const parts = fields
      .map(f => event.data?.[f])
      .filter(v => v !== undefined && v !== null);
    if (parts.length > 0) {
      return parts.map(String).join(', ');
    }
  }
  // 回退：JSON 截断
  if (event.data && Object.keys(event.data).length > 0) {
    const preview = JSON.stringify(event.data).slice(0, 50);
    return preview.length >= 50 ? preview + '...' : preview;
  }
  return '{}';
}
```

#### RightPanel.vue

```typescript
// 事件类型列表 → system 内置 + markers.game_actions 动态追加
const eventTypes = computed<EventTypeItem[]>(() => {
  const systemEvents: EventTypeItem[] = [
    { key: 'start_game', label: 'start_game', group: 'system' },
    { key: 'force_stop', label: 'force_stop', group: 'system' },
    { key: 'force_pause', label: 'force_pause', group: 'system' },
    { key: 'force_end', label: 'force_end', group: 'system' },
    { key: 'add_player', label: 'add_player', group: 'system' },
    { key: 'kick_player', label: 'kick_player', group: 'system' },
    { key: 'player_disconnect', label: 'player_disconnect', group: 'system' },
  ];
  const gameActions = wsStore.markers?.game_actions;
  if (gameActions) {
    const gameEvents: EventTypeItem[] = Object.keys(gameActions).map(key => ({
      key,
      label: key,
      group: 'game' as const,
    }));
    return [...systemEvents, ...gameEvents];
  }
  // 回退
  return [...systemEvents, { key: 'custom', label: 'custom', group: 'game' as const }];
});

// 选中事件时预填默认数据
watch(selectedEventType, (type) => {
  // 先查 game_actions
  const gameActions = wsStore.markers?.game_actions;
  if (gameActions && gameActions[type]) {
    eventData.value = JSON.stringify(gameActions[type], null, 2);
    return;
  }
  // 回退: system 事件硬编码
  applyHardcodedDefault(type);
}, { immediate: true });

// 状态速查 → markers.server_descriptor
// (类似 RendererView 的 stateInfoData 逻辑)
```

---

## 五、数据流时序

```
1. Python 进程启动
   DevServer.create_app() → lifespan → _startup()

2. _load_game_module()
   ├─ from aiga_bricks.utils.markers import reset_markers
   ├─ reset_markers()                      # 清空注册表
   ├─ ModuleLoader.load_module("server")
   │   └─ import server.py
   │       └─ mark_event_descriptor({...})     # ✨ 模块顶层自动注册
   │       └─ mark_server_descriptor([...])
   │       └─ mark_game_actions({...})
   ├─ ModuleLoader.load_module("renderer")
   │   └─ import renderer.py
   │       └─ mark_renderer_descriptor([...])
   │       └─ mark_client_actions({...})
   └─ get_markers()  → 包含全部注册数据

3. DevTool 前端连接
   ├─ WebSocket 连接成功
   └─ fetchMarkers() → HTTP GET /api/markers → markers.value 填充

4. 热重载 DevServer.reload()
   ├─ reset_markers()                      # 旧数据清除
   ├─ ModuleLoader.reload_all()
   │   └─ 模块重新 import → 自动重新注册
   └─ 前端监听到 reload 完成事件 → 重新调用 fetchMarkers()
```

---

## 六、游戏模块使用示例（猜数字）

在 `build-module/guess-number/server.py` 中添加：

```python
from aiga_bricks.utils.markers import (
    mark_event_descriptor,
    mark_server_descriptor,
    mark_game_actions,
)

# 1. 事件副标题提取规则
mark_event_descriptor({
    "round_started": ["round", "current_player"],
    "guess_result":   ["guess", "result"],
    "round_ended":    ["winner", "target"],
    "game_ended":     ["winner", "final_score"],
    "game_over":      ["winner"],
})

# 2. 服务端状态速查字段
mark_server_descriptor([
    ("round",          "当前回合"),
    ("status",         "游戏状态"),
    ("total_rounds",   "总轮数"),
    ("target_wins",    "目标胜场"),
    ("guess_count",    "已猜次数"),
    ("max_guesses",    "最大猜测次数"),
])

# 3. 可模拟的游戏事件
mark_game_actions({
    "round_started": {"round": 1, "target_range": [1, 100], "current_player": "player_1"},
    "guess_result":  {"player_id": "player_1", "guess": 50, "result": "too_low"},
    "turn_switched": {"current_player": "player_2"},
    "round_ended":   {"winner": "player_1", "target": 42, "round": 1},
    "game_ended":    {"winner": "player_1", "final_score": {"player_1": 2, "player_2": 0}},
})
```

在 `build-module/guess-number/renderer/renderer.py` 中添加：

```python
from aiga_bricks.utils.markers import (
    mark_renderer_descriptor,
    mark_client_actions,
)

# 4. Renderer 状态速查字段
mark_renderer_descriptor([
    ("is_my_turn",        "是否我方回合"),
    ("remaining_guesses", "剩余猜测次数"),
    ("valid_range",       "有效范围"),
    ("last_result",       "上次结果"),
])

# 5. 客户端可发送的事件
mark_client_actions({
    "action_submit": ("game",    {"guess": 50}),
    "ready":         ("system",  {}),
    "leave":         ("system",  {}),
})
```

---

## 七、向后兼容

| 场景 | 行为 |
|------|------|
| 游戏模块未注册任何 mark | `GET /api/markers` 返回空默认值 |
| 前端 `markers` 为 null | 组件回退到现有硬编码逻辑 |
| reload 后重新注册 | `reset_markers()` 清空 + 新 import 注册 |

---

## 八、与现有机制的对比

| 维度 | `game.json` 的 `config` 段 | `utils/markers.py` |
|------|--------------------------|---------------------|
| **用途** | 游戏运行时配置参数 | DevTool 调试标记信息 |
| **消费者** | 主前端 config-form 组件 | DevTool 前端调试面板 |
| **定义位置** | JSON 静态文件 | Python 代码中动态注册 |
| **内容** | 参数类型/范围/默认值 | 事件副标题/状态速查/事件模板 |
| **热重载** | 读取 dev.json 覆盖 | `reset_markers()` + 重新 import |
| **传递方式** | 服务端内部使用 | HTTP REST API 传给前端 |

---

## 九、实现清单

| 序号 | 任务 | 文件 | 类型 |
|------|------|------|------|
| 1 | 创建 `utils/markers.py` | `python-package/aiga-bricks/aiga_bricks/utils/markers.py` | 新建 |
| 2 | 更新 `utils/__init__.py` 导出 | `python-package/aiga-bricks/aiga_bricks/utils/__init__.py` | 修改 |
| 3 | `_load_game_module()` 开头调用 `reset_markers()` | `python-package/aiga-bricks/aiga_bricks/devtools/server.py` | 修改 |
| 4 | `_register_routes()` 新增 `GET /api/markers` | `python-package/aiga-bricks/aiga_bricks/devtools/server.py` | 修改 |
| 5 | 前端 ws store 新增 `fetchMarkers()` + `markers` ref | `frontend-devtool/src/stores/websocket.ts` | 修改 |
| 6 | 前端 ts 类型新增 `MarkersPayload` | `frontend-devtool/src/types/` | 修改 |
| 7 | RendererView.vue 消费 markers | `frontend-devtool/src/components/RendererView.vue` | 修改 |
| 8 | RightPanel.vue 消费 markers | `frontend-devtool/src/components/RightPanel.vue` | 修改 |
| 9 | VisualizerView.vue 消费 markers | `frontend-devtool/src/components/VisualizerView.vue` | 修改 |
| 10 | 猜数字 server.py 注册标记 | `build-module/guess-number/server.py` | 修改 |
| 11 | 猜数字 renderer.py 注册标记 | `build-module/guess-number/renderer/renderer.py` | 修改 |
