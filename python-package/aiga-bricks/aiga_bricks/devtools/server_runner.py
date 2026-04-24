"""
Server Logic 运行器

负责加载和运行游戏模块的 Server Logic
"""

import logging
import uuid
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, Type, TYPE_CHECKING, Callable

from aiga_bricks import GameInterface

from .state_store import StateStore

if TYPE_CHECKING:
    from .renderer_runner import RendererRunner
    from .websocket_handler import WebSocketHandler

logger = logging.getLogger(__name__)


class PlayerType:
    """玩家类型常量"""
    HUMAN = "human"      # p_ 前缀
    AGENT = "agent"      # a_ 前缀
    VIEWER = "viewer"    # v_ 前缀


PLAYER_ID_PREFIXES = {
    PlayerType.HUMAN: "p_",
    PlayerType.AGENT: "a_",
    PlayerType.VIEWER: "v_",
}


@dataclass
class PlayerInfo:
    """玩家信息"""
    player_id: str            # 唯一标识（带前缀）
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
    3. 管理多个 Player（支持 AI、人类、观看者）
    4. 发送游戏事件和系统事件到游戏
    5. 同步状态到 StateStore
    6. 管理 Renderer 生命周期（通过 RendererRunner）

    架构特点：
    - 单 WS 连接，多 Player 共享
    - player_id 自动生成（带前缀）
    - 参考后端 GameSession 设计
    """

    def __init__(
        self,
        game_factory: Callable[[str], GameInterface],
        game_id: str,
        state_store: StateStore,
        ws_handler: "WebSocketHandler",
        renderer_runner: "RendererRunner"
    ):
        """
        初始化 ServerRunner

        Args:
            game_factory: GameInterface 工厂函数，签名为 (game_id) -> GameInterface
            game_id: 游戏实例 ID
            state_store: 状态存储中心
            ws_handler: WebSocketHandler 实例（用于发送消息）
            renderer_runner: RendererRunner 实例（用于管理 Renderer）
        """
        self._game_factory = game_factory
        self._game_id = game_id
        self._state_store = state_store
        self._ws_handler = ws_handler
        self._renderer_runner = renderer_runner

        # 游戏实例
        self._game: Optional[GameInterface] = None

        # 玩家管理
        self._players: Dict[str, PlayerInfo] = {}

        # 游戏状态（与后端保持一致：waiting/playing/paused/ended）
        self._status: str = GameStatus.WAITING

        logger.debug(f"ServerRunner initialized for game {game_id}")

    # ========== 生命周期管理 ==========

    @property
    def status(self) -> str:
        """获取当前游戏状态"""
        return self._status

    def _is_initialized(self) -> bool:
        """检查游戏是否已初始化（状态不是 waiting 或游戏实例存在）"""
        return self._game is not None

    async def initialize(self, config: Dict[str, Any]) -> bool:
        """
        初始化游戏

        流程：
        1. 检查是否已初始化
        2. 实例化 GameInterface
        3. 注册回调函数
        4. 调用 game.setup(config)
        5. 调用 game.initialize()

        Args:
            config: 游戏配置

        Returns:
            bool: 是否成功初始化
        """
        if self._is_initialized():
            logger.warning(f"Game {self._game_id} already initialized")
            return True

        try:
            # 1. 使用工厂函数创建 GameInterface 实例（只传入 game_id）
            self._game = self._game_factory(self._game_id)
            logger.debug(f"Game instance created for {self._game_id}")

            # 2. 调用 game.setup(config) 应用配置
            setup_result = self._game.setup(config)
            if setup_result is not None:
                logger.error(f"Game setup failed for {self._game_id}: {setup_result}")
                self._game = None
                return False
            logger.debug(f"Game setup completed for {self._game_id}")

            # 3. 注册回调函数
            self._register_callbacks()

            # 4. 调用 game.initialize()
            await self._game.initialize()

            # 状态保持为 waiting（默认值）
            logger.info(f"Game {self._game_id} initialized successfully")
            return True

        except Exception as e:
            logger.exception(f"Failed to initialize game {self._game_id}: {e}")
            self._game = None
            return False

    async def start(self) -> bool:
        """
        启动游戏

        触发初始状态同步（全量）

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
            # 发送 start_game 系统事件触发游戏逻辑开始
            result = await self._game.on_system_event("start_game", {})  # type: ignore
            if not result.get("success", True):
                logger.error(f"Failed to start game logic for {self._game_id}: {result.get('message', 'Unknown error')}")
                return False

            # 更新状态为 playing
            self._status = GameStatus.PLAYING

            # 触发初始状态同步（全量）
            await self._on_state_changed(is_full=True)

            logger.info(f"Game {self._game_id} started")
            return True

        except Exception as e:
            logger.exception(f"Failed to start game {self._game_id}: {e}")
            return False

    async def stop(self):
        """
        停止游戏

        流程：
        1. 发送 force_stop 系统事件（如果游戏在 waiting 或 playing 状态）
        2. 注销回调
        3. 清理所有 Player 和 Renderer
        4. 更新状态为 ended
        """
        if self._status == GameStatus.ENDED:
            return

        try:
            # 1. 发送 force_stop 系统事件（如果游戏在 waiting 或 playing 状态）
            if self._game and self._status in [GameStatus.WAITING, GameStatus.PLAYING]:
                try:
                    await self._game.on_system_event("force_stop", {
                        "game_id": self._game_id,
                        "reason": "session_stopped"
                    })
                    logger.info(f"Sent force_stop event to game {self._game_id}")
                except Exception as e:
                    logger.error(f"Error sending force_stop to game {self._game_id}: {e}")

            # 2. 注销回调
            self._unregister_callbacks()

            # 3. 清理所有 Renderer
            await self._renderer_runner.remove_all_renderers()

            # 4. 清理所有 Player
            self._players.clear()

        except Exception as e:
            logger.exception(f"Error stopping game {self._game_id}: {e}")

        finally:
            # 5. 更新状态为 ended
            self._status = GameStatus.ENDED
            self._game = None
            logger.info(f"Game {self._game_id} stopped")

    # ========== 玩家管理 ==========

    async def add_player(
        self,
        nickname: str,
        player_type: str = "human"
    ) -> Optional[str]:
        """
        添加玩家到游戏

        参考后端 GameSession.add_player() 设计

        Args:
            nickname: 玩家昵称
            player_type: 玩家类型，决定 player_id 前缀
                - "human": p_ 前缀
                - "agent": a_ 前缀
                - "viewer": v_ 前缀

        Returns:
            str: 生成的 player_id
            None: 游戏已满或已开始，无法加入

        流程：
        1. 检查游戏状态（必须为 waiting）
        2. 检查游戏是否已满
        3. 生成 player_id（带前缀）
        4. 创建 PlayerInfo
        5. 发送 add_player 系统事件给游戏
        6. 检查游戏逻辑是否接受
        7. 添加到 players 字典
        8. 创建对应的 Renderer
        """
        if not self._game:
            logger.error(f"Cannot add player: game {self._game_id} not initialized")
            return None

        # 1. 检查游戏状态（必须为 waiting）
        if self._status != GameStatus.WAITING:
            logger.warning(f"Cannot add player: game {self._game_id} is not waiting (status={self._status})")
            return None

        # 2. 检查游戏是否已满
        if self._game.is_full():
            logger.warning(f"Cannot add player: game {self._game_id} is full")
            return None

        # 3. 生成 player_id（带前缀）
        prefix = PLAYER_ID_PREFIXES.get(player_type, "p_")
        player_id = f"{prefix}{uuid.uuid4().hex[:8]}"

        # 4. 创建 PlayerInfo
        player = PlayerInfo(
            player_id=player_id,
            nickname=nickname,
            player_type=player_type,
            is_connected=True
        )

        # 5. 发送 add_player 系统事件给游戏
        try:
            result = await self._game.on_system_event("add_player", {
                "player_id": player_id,
                "nickname": nickname
            })

            # 6. 检查游戏逻辑是否接受
            if not result.get("success", False):
                logger.warning(
                    f"Game logic rejected player {player_id}: {result.get('message', 'Unknown reason')}"
                )
                return None

        except Exception as e:
            logger.exception(f"Error adding player {player_id} to game: {e}")
            return None

        # 7. 添加到 players 字典
        self._players[player_id] = player

        # 8. 创建对应的 Renderer
        await self._renderer_runner.create_renderer(player_id)

        logger.info(f"Player {player_id} ({nickname}) added to game {self._game_id}")
        return player_id

    async def disconnect_player(self, player_id: str) -> bool:
        """
        标记玩家为断线状态

        参考后端 GameSession.disconnect_player() 设计

        Args:
            player_id: 玩家ID

        Returns:
            bool: 是否成功处理

        流程：
        1. 查找玩家
        2. 标记 is_connected = False
        3. 发送 player_disconnect 系统事件给游戏
        """
        # 1. 查找玩家
        player = self._players.get(player_id)
        if not player:
            logger.warning(f"Disconnect: player {player_id} not found in game {self._game_id}")
            return False

        # 2. 标记为离线
        player.is_connected = False

        # 3. 发送 player_disconnect 系统事件给游戏
        if self._game:
            try:
                await self._game.on_system_event(
                    "player_disconnect",
                    {"player_id": player_id}
                )
                logger.info(f"Player {player_id} disconnected from game {self._game_id}")
                return True
            except Exception as e:
                logger.error(f"Error handling player_disconnect for {player_id}: {e}")
                return False

        return True

    def remove_player(self, player_id: str) -> bool:
        """
        从游戏中移除玩家

        供 GameInterface 回调使用（通过 on_remove_player）
        仅修改 ServerRunner 自身状态，不调用 GameInterface

        Args:
            player_id: 玩家ID

        Returns:
            bool: 是否成功移除

        流程：
        1. 移除对应的 Renderer
        2. 从 players 字典移除
        """
        # 1. 移除对应的 Renderer
        import asyncio
        try:
            asyncio.create_task(self._renderer_runner.remove_renderer(player_id))
        except Exception as e:
            logger.error(f"Error removing renderer for player {player_id}: {e}")

        # 2. 从 players 字典移除
        if player_id not in self._players:
            logger.warning(f"Remove: player {player_id} not found in game {self._game_id}")
            return False

        del self._players[player_id]

        logger.info(f"Player {player_id} removed from game {self._game_id}")
        return True

    def get_players(self) -> List[Dict[str, Any]]:
        """
        获取所有玩家信息

        Returns:
            List[{
                "player_id": str,
                "nickname": str,
                "player_type": str,
                "is_connected": bool
            }]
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

        流程：
        1. 验证 player_id 是否存在
        2. 调用 game.on_game_event(player_id, event_type, data)
        """
        # 1. 验证 player_id 是否存在
        if player_id not in self._players:
            logger.error(f"Cannot send game event: player {player_id} not found")
            return

        if not self._game:
            logger.error(f"Cannot send game event: game not initialized")
            return

        # 2. 调用 game.on_game_event()
        try:
            await self._game.on_game_event(player_id, event_type, data)

            logger.debug(f"Game event '{event_type}' from {player_id} handled")

        except Exception as e:
            logger.exception(f"Error handling game event from {player_id}: {e}")

    async def send_system_event(
        self,
        event_type: str,
        data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        发送系统事件到 Server Logic

        Args:
            event_type: 系统事件类型
            data: 事件数据

        Returns:
            游戏逻辑返回的结果

        流程：
        1. 调用 game.on_system_event(event_type, data)
        2. 返回结果
        """
        if not self._game:
            logger.error(f"Cannot send system event: game not initialized")
            return {
                "success": False,
                "error_code": "GAME_NOT_INITIALIZED",
                "error_message": "Game not initialized"
            }

        try:
            # 1. 调用 game.on_system_event()
            result = await self._game.on_system_event(event_type, data)

            # 2. 返回结果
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
        self._game.on_remove_player = self._on_remove_player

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

        由 GameInterface 调用，触发状态同步

        流程：
        1. 获取最新状态：game.get_state()
        2. 更新 StateStore
        3. 发送同步消息给 DevTool
        4. 通知 RendererRunner 更新 Renderer

        Args:
            is_full: 是否发送全量状态
        """
        if not self._game:
            return

        try:
            # 1. 获取最新状态
            new_state = self._game.get_state()

            # 2. 更新 StateStore，获取同步消息
            sync_message = self._state_store.update_state(new_state, is_full)

            # 3. 发送给 DevTool
            await self._ws_handler.send_message(sync_message)

            # 4. 通知 RendererRunner
            version = sync_message["payload"]["version"]
            await self._renderer_runner.send_state_update(new_state, version, is_full)

            logger.debug(f"State changed for game {self._game_id} (full={is_full})")

        except Exception as e:
            logger.exception(f"Error handling state change for game {self._game_id}: {e}")

    async def _on_send_game_event(
        self,
        player_id: str,
        event_type: str,
        data: Dict[str, Any]
    ):
        """
        发送游戏事件回调（S2C）

        由 GameInterface 调用，向指定玩家发送事件

        Args:
            player_id: 目标玩家（"*" 表示广播给所有玩家）
            event_type: 事件类型
            data: 事件数据

        流程：
        1. 构建 game_event 消息
        2. 通过 WebSocketHandler 发送给 DevTool
        3. 通知 RendererRunner 路由给 Renderer
        """
        try:
            target_player_id = None if player_id == "*" else player_id

            # 1. 构建 game_event 消息
            message = {
                "type": "game_event",
                "payload": {
                    "game_id": self._game_id,
                    "event_type": event_type,
                    "data": data,
                    "target_player_id": target_player_id
                }
            }

            # 2. 发送给 DevTool
            await self._ws_handler.send_message(message)

            # 3. 通知 RendererRunner
            await self._renderer_runner.send_game_event(event_type, data, target_player_id)

            logger.debug(f"Game event '{event_type}' sent to {player_id}")

        except Exception as e:
            logger.exception(f"Error sending game event to {player_id}: {e}")

    async def _on_remove_player(self, player_id: str):
        """
        移除玩家回调

        由 GameInterface 调用，通知移除指定玩家

        流程：
        1. 调用 remove_player(player_id)

        Args:
            player_id: 要移除的玩家ID
        """
        self.remove_player(player_id)
