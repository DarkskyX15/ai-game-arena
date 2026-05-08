"""
Server Logic 运行器

负责加载和运行游戏模块的 Server Logic
"""

import logging
import asyncio
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, Type, TYPE_CHECKING, Callable

from aiga_bricks import GameInterface

if TYPE_CHECKING:
    from .renderer_runner import RendererRunner
    from .websocket_handler import WebSocketHandler

logger = logging.getLogger(__name__)


@dataclass
class PlayerInfo:
    """玩家信息"""
    player_id: str            # 唯一标识（由前端生成）
    nickname: str             # 显示名称
    player_type: str          # "human", "agent", "viewer"
    is_connected: bool = True # 是否在线


class GameStatus:
    """游戏状态常量（与后端保持一致）"""
    WAITING = "waiting"    # 等待中，可添加玩家
    PLAYING = "playing"    # 游戏中
    PAUSED = "paused"      # 暂停
    ENDED = "ended"        # 已结束


class ServerRunner:
    """
    Server Logic 运行器

    职责：
    1. 加载和实例化 GameInterface
    2. 管理游戏生命周期
    3. 管理多个 Player
    4. 发送游戏事件和系统事件到游戏
    5. 同步状态到 WebSocket（直接推送 state_sync）
    6. 管理 Renderer 生命周期（通过 RendererRunner）

    架构特点：
    - 单 WS 连接，多 Player 共享
    - player_id 由前端生成
    - 状态同步直接生成 state_sync 消息，不再经过 StateStore
    """

    def __init__(
        self,
        game_factory: Callable[[str], GameInterface],
        game_id: str,
        ws_handler: "WebSocketHandler",
        renderer_runner: "RendererRunner"
    ):
        """
        初始化 ServerRunner

        Args:
            game_factory: GameInterface 工厂函数，签名为 (game_id) -> GameInterface
            game_id: 游戏实例 ID
            ws_handler: WebSocketHandler 实例（用于发送消息）
            renderer_runner: RendererRunner 实例（用于管理 Renderer）
        """
        self._game_factory = game_factory
        self._game_id = game_id
        self._ws_handler = ws_handler
        self._renderer_runner = renderer_runner

        # 游戏实例
        self._game: Optional[GameInterface] = None

        # 玩家管理
        self._players: Dict[str, PlayerInfo] = {}

        # 游戏状态（与后端保持一致：waiting/playing/paused/ended）
        self._status: str = GameStatus.WAITING

        # 状态版本号（简单自增，替代 StateStore）
        self._state_version: int = 0

        # 添加日志捕获 Handler，将 server_runner 内部日志通过 WS 转发到前端
        self._log_handler = _ServerLogHandler(self._on_log)
        logger.addHandler(self._log_handler)

        logger.debug(f"ServerRunner initialized for game {game_id}")

    # ========== 生命周期管理 ==========

    @property
    def status(self) -> str:
        """获取当前游戏状态"""
        return self._status

    def _is_initialized(self) -> bool:
        """检查游戏是否已初始化"""
        return self._game is not None

    async def initialize(self, config: Dict[str, Any]) -> bool:
        """
        初始化游戏

        Args:
            config: 游戏配置

        Returns:
            bool: 是否成功初始化
        """
        if self._is_initialized():
            logger.warning(f"Game {self._game_id} already initialized")
            return True

        try:
            self._game = self._game_factory(self._game_id)
            logger.debug(f"Game instance created for {self._game_id}")

            setup_result = self._game.setup(config)
            if setup_result is not None:
                logger.error(f"Game setup failed for {self._game_id}: {setup_result}")
                self._game = None
                return False
            logger.debug(f"Game setup completed for {self._game_id}")

            self._register_callbacks()

            await self._game.initialize()

            logger.info(f"Game {self._game_id} initialized successfully")
            return True

        except Exception as e:
            logger.exception(f"Failed to initialize game {self._game_id}: {e}")
            self._game = None
            return False

    async def start(self) -> bool:
        """
        启动游戏

        Returns:
            bool: 是否成功启动
        """
        if not self._is_initialized():
            logger.error(f"Cannot start game {self._game_id}: not initialized")
            return False

        if self._status != GameStatus.WAITING:
            logger.warning(f"Cannot start game {self._game_id}: status is {self._status}")
            return False

        try:
            result = await self.send_system_event("start_game", {})
            if not result.get("success", True):
                logger.error(f"Failed to start game logic for {self._game_id}: {result.get('message', 'Unknown error')}")
                return False

            self._status = GameStatus.PLAYING

            await self._on_state_changed(is_full=True)

            logger.info(f"Game {self._game_id} started")
            return True

        except Exception as e:
            logger.exception(f"Failed to start game {self._game_id}: {e}")
            return False

    async def stop(self):
        """
        停止游戏
        """
        if self._status == GameStatus.ENDED:
            return

        try:
            if self._game and self._status in [GameStatus.WAITING, GameStatus.PLAYING]:
                try:
                    await self.send_system_event("force_stop", {
                        "game_id": self._game_id,
                        "reason": "session_stopped"
                    })
                    logger.info(f"Sent force_stop event to game {self._game_id}")
                except Exception as e:
                    logger.error(f"Error sending force_stop to game {self._game_id}: {e}")

            self._unregister_callbacks()

            await self._renderer_runner.remove_all_renderers()

            self._players.clear()

        except Exception as e:
            logger.exception(f"Error stopping game {self._game_id}: {e}")

        finally:
            self._status = GameStatus.ENDED
            logger.info(f"Game {self._game_id} stopped")

    def cleanup(self):
        """
        清理 ServerRunner 资源（与游戏生命周期无关）。

        移除日志捕获 Handler，避免在 reload 时 Handler 累积。
        """
        self._game = None
        logger.removeHandler(self._log_handler)

    # ========== 玩家管理 ==========

    def _get_player_type_from_id(self, player_id: str) -> str:
        """
        根据 player_id 前缀自动判断玩家类型

        - a_ 开头: agent (Renderer)
        - p_ 开头: player (Visualizer Player 模式)
        - v_ 开头: viewer (Visualizer Viewer 模式)
        - 其他: 默认为 agent
        """
        if player_id.startswith('a_'):
            return "agent"
        elif player_id.startswith('p_'):
            return "player"
        elif player_id.startswith('v_'):
            return "viewer"
        else:
            return "agent"

    async def add_player(
        self,
        player_id: str,
        nickname: str
    ) -> bool:
        """
        添加玩家到游戏

        player_id 由前端生成，不再由服务端自动生成。
        player_type 通过 player_id 前缀自动判断。

        Args:
            player_id: 由前端生成的玩家唯一标识
            nickname: 玩家昵称

        Returns:
            bool: 是否成功添加
        """
        if not self._game:
            logger.error(f"Cannot add player: game {self._game_id} not initialized")
            return False

        # 重连检测（在状态/满员检查之前）
        if player_id in self._players:
            existing = self._players[player_id]
            if existing.is_connected:
                logger.warning(f"Player {player_id} already connected, rejecting duplicate")
                return False
            # 离线玩家，允许重连
            existing.is_connected = True
            try:
                await self.send_system_event(
                    "player_reconnect",
                    {"player_id": player_id},
                    source=player_id
                )
            except Exception as e:
                logger.error(f"Error sending player_reconnect for {player_id}: {e}")
            logger.info(f"Player {player_id} reconnected to game {self._game_id}")
            return True

        if self._status != GameStatus.WAITING:
            logger.warning(f"Cannot add player: game {self._game_id} is not waiting (status={self._status})")
            return False

        if self._game.is_full():
            logger.warning(f"Cannot add player: game {self._game_id} is full")
            return False

        player_type = self._get_player_type_from_id(player_id)

        try:
            result = await self.send_system_event("add_player", {
                "player_id": player_id,
                "nickname": nickname,
                "player_type": player_type
            }, source=player_id)

            if not result.get("success", False):
                logger.warning(
                    f"Game logic rejected player {player_id}: {result.get('message', 'Unknown reason')}"
                )
                return False

        except Exception as e:
            logger.exception(f"Error adding player {player_id} to game: {e}")
            return False

        player = PlayerInfo(
            player_id=player_id,
            nickname=nickname,
            player_type=player_type,
            is_connected=True
        )
        self._players[player_id] = player

        if player_type == "agent":
            await self._renderer_runner.create_renderer(player_id)

        logger.info(f"Player {player_id} ({nickname}) added to game {self._game_id}")
        return True

    async def disconnect_player(self, player_id: str) -> bool:
        """
        标记玩家为断线状态

        Args:
            player_id: 玩家ID

        Returns:
            bool: 是否成功处理
        """
        player = self._players.get(player_id)
        if not player:
            logger.warning(f"Disconnect: player {player_id} not found in game {self._game_id}")
            return False

        player.is_connected = False

        if self._game:
            try:
                await self.send_system_event(
                    "player_disconnect",
                    {"player_id": player_id},
                    source=player_id
                )
                logger.info(f"Player {player_id} disconnected from game {self._game_id}")
                return True
            except Exception as e:
                logger.error(f"Error handling player_disconnect for {player_id}: {e}")
                return False

        return True

    async def connect_player(self, player_id: str) -> bool:
        """
        重新连接玩家（标记为在线）

        Args:
            player_id: 玩家ID

        Returns:
            bool: 是否成功处理
        """
        player = self._players.get(player_id)
        if not player:
            logger.warning(f"Connect: player {player_id} not found in game {self._game_id}")
            return False

        player.is_connected = True
        if self._game:
            try:
                await self.send_system_event(
                    "player_reconnect",
                    {"player_id": player_id},
                    source=player_id
                )
            except Exception as e:
                logger.error(f"Error sending player_reconnect for {player_id}: {e}")
        logger.info(f"Player {player_id} reconnected to game {self._game_id}")
        return True

    async def remove_player(self, player_id: str) -> bool:
        """
        从游戏中移除玩家

        Args:
            player_id: 玩家ID

        Returns:
            bool: 是否成功移除
        """
        try:
            await self._renderer_runner.remove_renderer(player_id)
        except Exception as e:
            logger.error(f"Error removing renderer for player {player_id}: {e}")

        if player_id not in self._players:
            logger.warning(f"Remove: player {player_id} not found in game {self._game_id}")
            return False

        del self._players[player_id]

        self._ws_handler.send_message({
            "type": "game_comm",
            "payload": {
                "direction": "C2S",
                "event_type": "player_left",
                "source": player_id,
                "data": {"player_id": player_id}
            }
        })

        logger.info(f"Player {player_id} removed from game {self._game_id}")
        return True

    def get_players(self) -> List[Dict[str, Any]]:
        """
        获取所有玩家信息

        Returns:
            List[{player_id, nickname, player_type, is_connected}]
        """
        return [
            {
                "player_id": p.player_id,
                "nickname": p.nickname,
                "player_type": p.player_type,
                "is_connected": p.is_connected
            }
            for p in self._players.values()
        ]

    # ========== 事件发送 ==========

    async def send_game_event(
        self,
        player_id: str,
        event_type: str,
        data: Dict[str, Any]
    ):
        """
        发送游戏事件到 Server Logic（C2S）

        由 WebSocketHandler 调用，转发 DevTool 发送的玩家事件

        Args:
            player_id: 发送事件的玩家标识
            event_type: 事件类型
            data: 事件数据
        """
        if player_id not in self._players:
            logger.error(f"Cannot send game event: player {player_id} not found")
            return

        if not self._game:
            logger.error(f"Cannot send game event: game not initialized")
            return

        try:
            await self._game.on_game_event(player_id, event_type, data)
            self._ws_handler.send_message({
                "type": "game_comm",
                "payload": {
                    "direction": "C2S",
                    "event_type": event_type,
                    "source": player_id,
                    "data": data,
                }
            })
            if self._get_player_type_from_id(player_id) == "agent":
                await self._renderer_runner.send_renderer_comm(
                    player_id, "C2S", event_type, data
                )
            else:
                self._ws_handler.send_message({
                    "type": "visualizer_comm",
                    "payload": {
                        "player_id": player_id,
                        "event_type": event_type,
                        "data": data,
                    }
                })
            logger.debug(f"Game event '{event_type}' from {player_id} handled")
        except Exception as e:
            logger.exception(f"Error handling game event from {player_id}: {e}")

    async def send_system_event(
        self,
        event_type: str,
        data: Dict[str, Any],
        source: str = "simulated"
    ) -> Dict[str, Any]:
        """
        发送系统事件到 Server Logic

        Args:
            event_type: 系统事件类型
            data: 事件数据

        Returns:
            游戏逻辑返回的结果
        """
        try:
            result = await self._game.on_system_event(event_type, data)
            self._ws_handler.send_message({
                "type": "game_comm",
                "payload": {
                    "direction": "C2S",
                    "event_type": event_type,
                    "source": source,
                    "data": data,
                }
            })
            logger.debug(f"System event '{event_type}' handled")
            return result
        except Exception as e:
            logger.exception(f"Error handling system event {event_type}: {e}")
            return {
                "success": False,
                "error_code": "SYSTEM_EVENT_ERROR",
                "error_message": str(e)
            }

    # ========== 状态访问 ==========

    def get_state(self) -> Optional[Dict[str, Any]]:
        """
        获取当前游戏状态

        Returns:
            游戏状态字典，或 None（如果游戏未初始化）
        """
        if not self._game:
            return None
        return self._game.get_state()

    # ========== 回调函数（注入到 GameInterface） ==========

    def _register_callbacks(self):
        """向 Game 注册回调函数"""
        if not self._game:
            return

        self._game.on_state_changed = self._on_state_changed
        self._game.send_game_event = self._on_send_game_event
        self._game.on_remove_player = self.remove_player

        logger.debug(f"Callbacks registered for game {self._game_id}")

    def _unregister_callbacks(self):
        """注销 Game 的回调函数"""
        if not self._game:
            return

        self._game.on_state_changed = None
        self._game.send_game_event = None
        self._game.on_remove_player = None

        logger.debug(f"Callbacks unregistered for game {self._game_id}")

    async def _on_state_changed(self, is_full: bool = False):
        """
        游戏状态变化回调

        由 GameInterface 调用，触发状态同步。
        直接构建 state_sync 消息，不再经过 StateStore。

        Args:
            is_full: 是否发送全量状态
        """
        if not self._game:
            return

        try:
            new_state = self._game.get_state()

            message = {
                "type": "state_sync",
                "payload": {
                    "game_id": self._game_id,
                    "status": self._status,
                    "version": self._state_version,
                    "players": self.get_players(),
                    "state": new_state
                }
            }

            self._state_version += 1

            self._ws_handler.send_message(message)

            await self._renderer_runner.send_state_update(new_state, self._state_version)

            logger.debug(f"State changed for game {self._game_id} (version={self._state_version})")

        except Exception as e:
            logger.exception(f"Error handling state change for game {self._game_id}: {e}")

    # ---------- 选择器解析 ----------

    _PREFIX_MAP = {"a": "a_", "p": "p_", "v": "v_"}

    def _resolve_selector(self, player_id: str) -> List[str]:
        """
        将事件目标选择器解析为具体 player_id 列表。

        支持:
          "*"  → [None] (广播，由调用方特殊处理)
          "@a" → 所有 agent
          "@p" → 所有 player
          "@v" → 所有 viewer
          "@ap" / "@av" / "@pv" / "@apv" → 组合
          具体 ID → [player_id]
          其他 → [] (不转发)
        """
        if player_id == "*":
            return [None]
        if player_id.startswith("@"):
            prefixes = set()
            for ch in player_id[1:]:
                if ch in self._PREFIX_MAP:
                    prefixes.add(self._PREFIX_MAP[ch])
                else:
                    return []
            if not prefixes:
                return []
            return [pid for pid in self._players
                    if any(pid.startswith(pf) for pf in prefixes)]
        return [player_id]

    # ---------- 游戏回调 ----------

    async def _on_send_game_event(
        self,
        player_id: str,
        event_type: str,
        data: Dict[str, Any]
    ):
        """
        发送游戏事件回调（S2C）

        由 GameInterface 调用，向指定玩家发送事件。
        支持选择器 "*" / "@a" / "@p" / "@v" / "@ap" / "@av" / "@pv" / "@apv"。
        同时通过 game_comm 记录通讯事件。
        """
        try:
            targets = self._resolve_selector(player_id)
            for target_player_id in targets:
                await self._send_game_event_to_target(target_player_id, event_type, data)

            self._ws_handler.send_message({
                "type": "game_comm",
                "payload": {
                    "direction": "S2C",
                    "event_type": event_type,
                    "source": player_id,
                    "data": data
                }
            })

            logger.debug(f"Game event '{event_type}' sent to {player_id}")

        except Exception as e:
            logger.exception(f"Error sending game event to {player_id}: {e}")

    async def _send_game_event_to_target(self, target_player_id, event_type, data):
        """向单个目标发送 game_event"""
        message = {
            "type": "game_event",
            "payload": {
                "game_id": self._game_id,
                "event_type": event_type,
                "data": data,
                "target_player_id": target_player_id
            }
        }
        self._ws_handler.send_message(message)

        if target_player_id is None or self._get_player_type_from_id(target_player_id) == "agent":
            await self._renderer_runner.send_game_event(event_type, data, target_player_id)

    def _on_log(self, source_type: str, level: str, message: str, timestamp: float) -> None:
        """
        日志捕获回调

        由 CallbackHandler 调用，通过 game_log 转发到 WebSocket。

        Args:
            source_type: 来源类型（"server" / "renderer"）
            level: 日志级别
            message: 日志消息
            timestamp: 时间戳
        """
        if not self._ws_handler:
            return

        self._ws_handler.send_message({
            "type": "game_log",
            "payload": {
                "source_type": source_type,
                "level": level,
                "message": message,
                "timestamp": timestamp
            }
        })


class _ServerLogHandler(logging.Handler):
    """将 server_runner 内部日志通过 WS 转发到前端"""

    def __init__(self, on_log_callback):
        super().__init__()
        self._on_log = on_log_callback
        self.setFormatter(logging.Formatter("%(message)s"))

    def emit(self, record):
        try:
            self._on_log("runner", record.levelname.lower(),
                         self.format(record), record.created)
        except Exception:
            self.handleError(record)
