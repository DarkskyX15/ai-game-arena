"""
游戏管理器模块

全局单例，管理所有游戏会话的生命周期。
负责创建、销毁游戏，以及玩家到游戏的映射。

新架构说明:
- GameInterface: 定义游戏必须实现的接口
- GameSession: 管理连接和状态同步
- 采用对等体+RPC思想进行通信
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
from app.repositories.user_repository import UserRepository
from app.models.messages import create_game_event_message
from app.core.message_bus import MessageBus, get_message_bus, Event, EventType
from app.utils.id_generator import generate_player_id
from app.core.constants import GameConstants

logger = logging.getLogger(__name__)


# ========== 回调函数类型定义 ==========

@dataclass
class GameSession:
    """
    游戏会话 - 新架构
    
    管理单个游戏的所有连接和状态同步。
    采用对等体思想：所有连接通过 full/delta 同步保持状态一致。
    
    Attributes:
        game_id: 游戏ID
        session_name: 会话名称
        game_type: 游戏类型
        game: 游戏实例 (GameInterface)
        state_sync: 状态同步实例
        room_manager: 房间管理器实例（兼容旧代码，将逐步移除）
        host_user_id: 房主用户 ID
        host_username: 房主用户名
        status: 游戏状态：waiting/playing/paused/ended
        players: 玩家列表
        created_at: 创建时间
        started_at: 开始时间
        finished_at: 结束时间
        config: 游戏配置
    """
    game_id: str
    session_name: str
    game_type: str
    game: GameInterface
    state_sync: StateSync
    room_manager: RoomManager
    host_user_id: str
    host_username: str
    status: str
    players: List[GamePlayer]
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    config: Dict[str, Any] = field(default_factory=dict)
    
    async def start(self) -> None:
        """
        启动游戏会话
        
        注册 Game 的回调函数，建立 Game 与 StateSync 的连接。
        调用 game.initialize() 初始化游戏逻辑。
        初始化完成后触发状态同步。
        """
        self._register_callbacks()
        await self.room_manager.start()
        
        # 调用游戏初始化
        await self.game.initialize()
        
        # 触发初始状态同步（全量广播）
        await self._on_state_changed(is_full=True)
        
        logger.info(f"Game session {self.game_id} started and initialized")
    
    async def stop(self) -> None:
        """
        停止游戏会话

        1. 发送 force_stop system_event 通知游戏逻辑
        2. 注销回调函数
        3. 停止 RoomManager
        """
        # 1. 通知游戏逻辑停止（如果游戏仍在运行）
        if self.status in ["waiting", "playing"]:
            try:
                await self.game.on_system_event("force_stop", {
                    "game_id": self.game_id,
                    "reason": "session_stopped"
                })
                logger.info(f"Sent force_stop event to game {self.game_id}")
            except Exception as e:
                logger.error(f"Error sending force_stop to game {self.game_id}: {e}")

        # 2. 注销回调函数
        self._unregister_callbacks()

        # 3. 停止 RoomManager
        await self.room_manager.stop()

        logger.info(f"Game session {self.game_id} stopped")
    
    async def add_player(
        self,
        user_id: str,
        nickname: str,
        api_key_id: Optional[str] = None
    ) -> Optional[str]:
        """
        添加玩家到游戏，返回 player_id

        统一玩家创建入口，包含重连逻辑。

        Args:
            user_id: 用户ID
            nickname: 玩家昵称
            api_key_id: API Key ID (Agent 使用)

        Returns:
            str: 新创建的 player_id 或重连的已有 player_id
            None: 游戏已满或已开始，无法加入
        """
        # 1. 检查是否已在游戏中（支持重连）
        for player in self.players:
            if player.user_id == user_id and not api_key_id:
                # 人类玩家通过 user_id 识别
                if player.is_connected:
                    # 玩家已在线，拒绝重复连接
                    logger.warning(f"Player {player.player_id} is already connected, rejecting duplicate connection")
                    return None
                # 玩家离线，允许重连
                player.is_connected = True
                try:
                    await self.game.on_system_event("player_reconnect", {
                        "player_id": player.player_id,
                        "user_id": user_id
                    })
                except Exception as e:
                    logger.error(f"Error sending player_reconnect for {player.player_id}: {e}")
                logger.info(f"Player {player.player_id} reconnected to game {self.game_id}")
                return player.player_id
            if api_key_id and player.api_key_id == api_key_id:
                # Agent 通过 api_key_id 识别
                if player.is_connected:
                    # Agent 已在线，拒绝重复连接
                    logger.warning(f"Agent {player.player_id} is already connected, rejecting duplicate connection")
                    return None
                # Agent 离线，允许重连
                player.is_connected = True
                try:
                    await self.game.on_system_event("player_reconnect", {
                        "player_id": player.player_id,
                        "user_id": player.user_id
                    })
                except Exception as e:
                    logger.error(f"Error sending player_reconnect for {player.player_id}: {e}")
                logger.info(f"Agent {player.player_id} reconnected to game {self.game_id}")
                return player.player_id

        # 2. 检查游戏状态
        if self.status != "waiting":
            logger.warning(f"Cannot add player: game {self.game_id} is not waiting")
            return None

        # 3. 检查游戏是否已满
        if self.game.is_full():
            logger.warning(f"Cannot add player: game {self.game_id} is full")
            return None

        # 4. 生成 player_id
        prefix = GameConstants.AGENT_ID_PREFIX if api_key_id else GameConstants.PLAYER_ID_PREFIX
        player_id = generate_player_id(prefix)

        # 5. 创建 GamePlayer
        player = GamePlayer(
            player_id=player_id,
            user_id=user_id,
            nickname=nickname,
            is_connected=True,
            api_key_id=api_key_id
        )

        # 6. 通过 system_event 通知游戏逻辑添加玩家
        result = await self.game.on_system_event("add_player", {
            "player_id": player_id,
            "user_id": user_id,
            "nickname": nickname
        })

        if not result.get("success", False):
            logger.warning(f"Game logic rejected player {player_id}: {result.get('message', 'Unknown reason')}")
            return None

        # 7. 添加到 players 列表
        self.players.append(player)

        logger.info(f"Player {player_id} ({nickname}) added to game {self.game_id}")
        return player_id

    def remove_player(self, player_id: str) -> bool:
        """
        从游戏中移除玩家

        仅修改 GameSession 自身状态，不调用 GameInterface。
        由 GameInterface 通过 notify_remove_player 回调触发。

        Args:
            player_id: 玩家ID

        Returns:
            bool: 是否成功移除
        """
        # 仅从 players 列表移除
        original_count = len(self.players)
        self.players = [p for p in self.players if p.player_id != player_id]

        if len(self.players) < original_count:
            logger.info(f"Player {player_id} removed from game {self.game_id}")
            return True
        return False

    async def disconnect_player(self, player_id: str) -> bool:
        """
        标记玩家为断线状态

        由 Handler 在 WS 断开时调用。
        发送 player_disconnect system_event 给 GameInterface，
        同时设置玩家的 is_connected=False。

        Args:
            player_id: 玩家ID

        Returns:
            bool: 是否成功处理
        """
        # 1. 查找玩家
        player = next((p for p in self.players if p.player_id == player_id), None)
        if not player:
            logger.warning(f"Disconnect: player {player_id} not found in game {self.game_id}")
            return False

        # 2. 标记为离线
        player.is_connected = False

        # 3. 发送 player_disconnect system_event 给 GameInterface
        try:
            await self.game.on_system_event(
                "player_disconnect",
                {"player_id": player_id, "user_id": player.user_id}
            )
            logger.info(f"Player {player_id} disconnected from game {self.game_id}")
            return True
        except Exception as e:
            logger.error(f"Error handling player_disconnect for {player_id}: {e}")
            return False
    
    def _register_callbacks(self) -> None:
        """向 Game 注册回调函数"""
        self.game.on_state_changed = self._on_state_changed
        self.game.send_game_event = self._send_game_event
        # 注册移除玩家回调
        self.game.on_remove_player = self._on_remove_player
        logger.debug(f"Callbacks registered for game {self.game_id}")

    def _unregister_callbacks(self) -> None:
        """注销 Game 的回调函数"""
        self.game.on_state_changed = None
        self.game.send_game_event = None
        self.game.on_remove_player = None
        logger.debug(f"Callbacks unregistered for game {self.game_id}")

    async def _on_remove_player(self, player_id: str) -> None:
        """
        GameInterface 通知移除玩家的回调

        Args:
            player_id: 要移除的玩家ID
        """
        self.remove_player(player_id)
    
    async def _on_state_changed(self, is_full: bool = False) -> None:
        """
        Game 状态变化回调
        
        触发状态同步，广播状态更新给所有客户端。
        定期发送状态校验请求以确保客户端一致性。
        
        通过 game.get_state() 自动获取最新状态。
        
        Args:
            is_full: 是否发送全量状态（True=全量，False=增量）
        """
        # 通过 game.get_state() 获取最新状态
        new_state = self.game.get_state()
        
        # 更新 StateSync 中的状态
        old_snapshot = self.state_sync.update_state(new_state)
        
        if is_full:
            # 发送全量状态
            full_msg = self.state_sync.generate_full_message()
            await self.room_manager.broadcast(full_msg)
            logger.info(f"State broadcasted (FULL) for game {self.game_id}")
        else:
            # 发送增量状态
            delta_msg = self.state_sync.generate_delta_message(old_snapshot)
            await self.room_manager.broadcast(delta_msg)
            logger.debug(f"State broadcasted (DELTA) for game {self.game_id}")
        
        # 检查是否需要发送状态校验请求
        if self.state_sync.increment_sync_counter():
            validation_msg = self.state_sync.generate_validation_request()
            await self.room_manager.broadcast(validation_msg)
            logger.debug(
                f"Validation request sent for game {self.game_id}: "
                f"sync_count={self.state_sync.get_sync_count()}, "
                f"hash={self.state_sync.get_state_hash()}"
            )
    
    # ---------- 选择器解析 ----------

    _PREFIX_MAP = {"a": "a_", "p": "p_", "v": "v_"}

    def _resolve_selector(self, player_id: str) -> List[str]:
        """
        将事件目标选择器解析为具体 player_id 列表。

        支持:
          "*"  → [None] (广播)
          "@a" → 所有 agent
          "@p" → 所有 player
          "@v" → 所有 viewer
          "@ap" / "@av" / "@pv" / "@apv" → 组合
          具体 ID → [player_id]
          其他 → []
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
            return [cid for cid in self.room_manager.get_connections()
                    if any(cid.startswith(pf) for pf in prefixes)]
        return [player_id]

    async def _send_game_event(self, player_id: str, event_type: str, data: Dict[str, Any]) -> None:
        """
        发送 game_event 到指定玩家

        支持选择器 "*" / "@a" / "@p" / "@v" / "@ap" / "@av" / "@pv" / "@apv"。

        Args:
            player_id: 目标玩家ID或选择器
            event_type: 事件类型
            data: 事件数据
        """
        targets = self._resolve_selector(player_id)
        message = create_game_event_message(
            game_id=self.game_id,
            event_type=event_type,
            data=data
        )
        for target_id in targets:
            if target_id is None:
                await self.room_manager.broadcast(message)
            else:
                self.room_manager.send_to(target_id, message)

        logger.debug(f"Game event '{event_type}' sent to {player_id} for game {self.game_id}")
    
    async def handle_game_event(self, player_id: str, event_type: str, data: Dict[str, Any]) -> None:
        """
        处理收到的 game_event
        
        转发给 Game 处理。
        
        Args:
            player_id: 发送事件的玩家ID
            event_type: 事件类型
            data: 事件数据
        """
        await self.game.on_game_event(player_id, event_type, data)
    
    async def handle_system_event(self, event_type: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理系统控制事件
        
        将系统事件转发给 Game 处理，并返回结果。
        此方法由管理 API 调用。
        
        Args:
            event_type: 系统事件类型 (如 "force_pause", "kick_player")
            data: 事件数据
            
        Returns:
            Dict[str, Any]: 处理结果字典
        """
        try:
            result = await self.game.on_system_event(event_type, data)
            return result
        except Exception as e:
            logger.error(f"Error handling system event {event_type}: {e}")
            return {
                "success": False,
                "error_code": "SYSTEM_EVENT_ERROR",
                "error_message": str(e)
            }


class GameManager:
    """
    游戏管理器
    
    全局单例，管理所有游戏会话：
    - 创建新游戏
    - 销毁游戏
    - 玩家到游戏的映射
    - 游戏查找
    
    使用示例:
        game_manager = GameManager()
        
        # 创建游戏
        session = await game_manager.create_game(
            game_id="game-001",
            game_type="buckshot",
            config={"max_players": 2},
            host_user_id="user-001"
        )
        
        # 获取游戏
        session = game_manager.get_game("game-001")
        
        # 销毁游戏
        await game_manager.destroy_game("game-001")
    """
    
    def __init__(self, message_bus: Optional[MessageBus] = None, db: Optional[Database] = None) -> None:
        """
        初始化游戏管理器
        
        Args:
            message_bus: 消息总线实例（可选，默认使用全局实例）
            db: 数据库实例（可选，用于查询用户信息）
        """
        self.message_bus = message_bus or get_message_bus()
        self.db = db
        
        # 游戏会话存储
        self.games: Dict[str, GameSession] = {}
        
        # 玩家到游戏的映射
        self.player_to_game: Dict[str, str] = {}
        
        # 游戏工厂注册
        self._game_factories: Dict[str, Callable[[str], GameInterface]] = {}

        # 配置格式注册表
        self._config_formats: Dict[str, Dict[str, Any]] = {}

        # 游戏信息注册表（存储 name, description, version 等元数据）
        self._game_info: Dict[str, Dict[str, Any]] = {}
        
        # 清理任务
        self._cleanup_task: Optional[asyncio.Task] = None
        self._cleanup_interval: float = 60.0
        self._is_running: bool = False
    
    # ========== 生命周期 ==========
    
    async def start(self) -> None:
        """启动游戏管理器"""
        if self._is_running:
            return
        
        self._is_running = True
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())
        logger.info("Game manager started")
    
    async def stop(self) -> None:
        """停止游戏管理器"""
        if not self._is_running:
            return
        
        self._is_running = False
        
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
            self._cleanup_task = None
        
        # 销毁所有游戏
        for game_id in list(self.games.keys()):
            await self.destroy_game(game_id)
        
        logger.info("Game manager stopped")
    
    # ========== 游戏工厂注册 ==========
    
    def register_game_factory(
        self,
        game_type: str,
        factory: Callable[[str], GameInterface]
    ) -> None:
        """
        注册游戏工厂
        
        Args:
            game_type: 游戏类型标识
            factory: 工厂函数，接收 game_id，返回 GameInterface 实例
        """
        self._game_factories[game_type] = factory
        logger.info(f"Game factory registered for type: {game_type}")
    
    def is_game_type_valid(self, game_type: str) -> bool:
        """
        检查游戏类型是否有效
        
        Args:
            game_type: 游戏类型标识
            
        Returns:
            bool: 如果游戏类型已注册返回 True
        """
        return game_type in self._game_factories
    
    def register_config_format(self, game_type: str, format: Dict[str, Any]) -> None:
        """
        注册游戏配置格式
        
        用于定义游戏配置的结构，供前端和游戏setup逻辑使用。
        后端不负责解析和验证，仅提供格式定义。
        
        Args:
            game_type: 游戏类型标识
            format: 配置格式定义（JSON Schema 或自定义格式）
        """
        self._config_formats[game_type] = format
        logger.info(f"Config format registered for game type: {game_type}")
    
    def get_config_format(self, game_type: str) -> Optional[Dict[str, Any]]:
        """
        获取指定游戏类型的配置格式
        
        Args:
            game_type: 游戏类型标识
            
        Returns:
            Optional[Dict[str, Any]]: 配置格式定义或 None
        """
        return self._config_formats.get(game_type)

    def register_game_info(self, game_type: str, info: Dict[str, Any]) -> None:
        """
        注册游戏信息（元数据）

        存储游戏的名称、描述、版本等信息，供前端展示使用。

        Args:
            game_type: 游戏类型标识
            info: 游戏信息字典，包含 name, description, version 等
        """
        self._game_info[game_type] = info
        logger.info(f"Game info registered for type: {game_type}")

    def get_game_info(self, game_type: str) -> Optional[Dict[str, Any]]:
        """
        获取指定游戏类型的信息

        Args:
            game_type: 游戏类型标识

        Returns:
            Optional[Dict[str, Any]]: 游戏信息字典或 None
        """
        return self._game_info.get(game_type)

    def list_game_types(self) -> List[str]:
        """
        列出所有可用的游戏类型

        Returns:
            List[str]: 游戏类型标识列表
        """
        return list(self._game_factories.keys())

    # ========== 游戏管理 ==========
    
    async def create_game(
        self,
        game_id: str,
        game_type: str,
        config: Dict[str, Any],
        host_user_id: str,
        session_name: Optional[str] = None
    ) -> Tuple[Optional[GameSession], Optional[Dict[str, Any]]]:
        """
        创建新游戏实例
        
        Args:
            game_id: 游戏ID
            game_type: 游戏类型（如 'buckshot'）
            config: 游戏配置（包含 max_players 等配置）
            host_user_id: 房主用户ID
            session_name: 会话名称（可选，默认为"房主名's 游戏类型"）
            
        Returns:
            Tuple[Optional[GameSession], Optional[Dict[str, Any]]]: 
                - 成功时: (GameSession, None)
                - 失败时: (None, error_dict) 其中 error_dict 包含 "code", "message" 和可选的 "details"
        """
        if game_type not in self._game_factories:
            return None, {
                "code": "INVALID_GAME_TYPE",
                "message": f"未知的游戏类型: {game_type}",
                "details": None
            }
        
        # 查询房主用户名
        host_username = "Unknown"
        if self.db:
            user_repo = UserRepository(self.db)
            user = await user_repo.get_by_user_id(host_user_id)
            if user:
                host_username = user.username
        
        # 使用提供的会话名称或生成默认名称
        if session_name is None:
            session_name = f"{host_username}'s {game_type}"
        
        # 创建游戏实例（工厂函数只接收 game_id）
        game = self._game_factories[game_type](game_id)
        
        # 调用 setup 方法应用配置
        try:
            setup_result = game.setup(config)
            # 如果 setup 返回字典，表示配置失败
            if setup_result is not None:
                logger.error(f"Game setup failed for {game_id}: {setup_result}")
                return None, {
                    "code": "SETUP_ERROR",
                    "message": "游戏配置初始化失败",
                    "details": setup_result
                }
        except Exception as e:
            logger.error(f"Error setting up game {game_id}: {e}")
            return None, {
                "code": "SETUP_ERROR",
                "message": "游戏配置初始化失败",
                "details": {"exception": str(e)}
            }
        
        # 创建状态同步（从配置获取校验间隔，默认100次）
        validation_interval = config.get("validation_interval", 100)
        state_sync = StateSync(game_id, validation_interval=validation_interval)
        
        # 创建房间管理器（v2.0：仅负责连接管理）
        room_manager = RoomManager(game_id, self.message_bus)
        
        # 创建游戏会话
        session = GameSession(
            game_id=game_id,
            session_name=session_name,
            game_type=game_type,
            game=game,
            state_sync=state_sync,
            room_manager=room_manager,
            host_user_id=host_user_id,
            host_username=host_username,
            status="waiting",
            players=[]
        )
        
        # 存储
        self.games[game_id] = session
        
        # 启动会话
        try:
            await session.start()
        except Exception as e:
            logger.error(f"Error starting game session {game_id}: {e}")
            # 清理已创建的游戏
            del self.games[game_id]
            return None, {
                "code": "SESSION_START_ERROR",
                "message": f"游戏会话启动失败: {str(e)}",
                "details": {"exception": str(e)}
            }
        
        # 发布游戏创建事件
        await self.message_bus.publish(Event(
            type=EventType.GAME_CREATED,
            data={
                "game_id": game_id,
                "game_type": game_type,
                "config": config,
                "host_id": host_user_id
            }
        ))
        
        logger.info(f"Game created: {game_id} (type: {game_type}, host: {host_username})")
        return session, None
    
    async def destroy_game(self, game_id: str, reason: str = "unknown") -> bool:
        """
        销毁游戏实例
        
        Args:
            game_id: 游戏ID
            reason: 销毁原因
            
        Returns:
            bool: 是否成功销毁
        """
        if game_id not in self.games:
            return False
        
        session = self.games[game_id]
        
        # 停止会话
        await session.stop()
        
        # 移除玩家映射
        for player_id, gid in list(self.player_to_game.items()):
            if gid == game_id:
                del self.player_to_game[player_id]
        
        # 移除游戏
        del self.games[game_id]
        
        # 发布游戏销毁事件
        await self.message_bus.publish(Event(
            type=EventType.GAME_DESTROYED,
            data={
                "game_id": game_id,
                "reason": reason
            }
        ))
        
        logger.info(f"Game destroyed: {game_id} (reason: {reason})")
        return True
    
    def get_game(self, game_id: str) -> Optional[GameSession]:
        """
        获取游戏会话
        
        Args:
            game_id: 游戏ID
            
        Returns:
            Optional[GameSession]: 游戏会话或 None
        """
        return self.games.get(game_id)
    
    def get_game_by_player(self, player_id: str) -> Optional[GameSession]:
        """
        通过玩家ID获取游戏会话
        
        Args:
            player_id: 玩家ID
            
        Returns:
            Optional[GameSession]: 游戏会话或 None
        """
        game_id = self.player_to_game.get(player_id)
        if game_id:
            return self.games.get(game_id)
        return None
    
    def count_games(self) -> int:
        """
        获取游戏总数
        
        Returns:
            int: 游戏总数
        """
        return len(self.games)
    
    def list_games(
        self,
        status: Optional[str] = None,
        game_type: Optional[str] = None,
        skip: int = 0,
        limit: int = 20
    ) -> List[GameSession]:
        """
        列出所有游戏
        
        Args:
            status: 按状态过滤（waiting/playing/paused/ended），可选
            game_type: 按游戏类型过滤，可选
            skip: 跳过数量，默认 0
            limit: 返回数量，默认 20
            
        Returns:
            List[GameSession]: 游戏会话列表
        """
        sessions = list(self.games.values())
        
        if status:
            sessions = [s for s in sessions if s.status == status]
        if game_type:
            sessions = [s for s in sessions if s.game_type == game_type]
        
        # 排序：按创建时间倒序
        sessions.sort(key=lambda s: s.created_at, reverse=True)
        
        # 分页
        sessions = sessions[skip:skip + limit]
        
        return sessions
    
    async def start_game(self, game_id: str) -> Tuple[bool, Optional[Dict[str, Any]]]:
        """
        启动游戏
        
        发送 start_game 类型的 system_event 给游戏，触发游戏逻辑开始。
        游戏初始化（initialize）已在 GameSession.start() 时完成。
        
        Args:
            game_id: 游戏ID
            
        Returns:
            Tuple[bool, Optional[Dict[str, Any]]]: 
                - bool: 是否成功启动
                - Dict: 失败时返回游戏的 system_event 响应，包含错误信息
        """
        if game_id not in self.games:
            return False, {"code": "GAME_NOT_FOUND", "message": "游戏不存在"}
        
        session = self.games[game_id]
        
        # 检查游戏状态
        if session.status != "waiting":
            return False, {"code": "GAME_NOT_WAITING", "message": "游戏状态不是等待中"}
        
        # 更新状态
        session.status = "playing"
        session.started_at = datetime.now(timezone.utc)
        
        # 发送 start_game system_event 触发游戏逻辑开始
        try:
            result = await session.game.on_system_event("start_game", {})
            if not result.get("success", True):
                logger.error(f"Failed to start game logic for {game_id}: {result.get('message', 'Unknown error')}")
                session.status = "waiting"
                session.started_at = None
                return False, {
                    "code": "GAME_INTERNAL",
                    "message": "游戏内部错误",
                    "internal": result
                }
        except Exception as e:
            logger.error(f"Failed to start game logic for {game_id}: {e}")
            session.status = "waiting"
            session.started_at = None
            return False, {"code": "INTERNAL_ERROR", "message": str(e)}
        
        logger.info(f"Game {game_id} started")
        return True, None
    
    # ========== 清理任务 ==========
    
    async def _cleanup_loop(self) -> None:
        """清理循环，定期检查并清理已结束的游戏"""
        while self._is_running:
            try:
                await asyncio.sleep(self._cleanup_interval)
                await self._cleanup_finished_games()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in cleanup loop: {e}")
    
    async def _cleanup_finished_games(self) -> None:
        """清理已结束的游戏"""
        finished_games = []
        
        for game_id, session in self.games.items():
            try:
                if session.game.is_game_over():
                    finished_games.append(game_id)
            except Exception as e:
                logger.error(f"Error checking game status for {game_id}: {e}")
        
        for game_id in finished_games:
            await self.destroy_game(game_id, "game_over")
            logger.info(f"Auto-destroyed finished game: {game_id}")
    
    # ========== 辅助方法 ==========
    
    def get_stats(self) -> Dict[str, Any]:
        """
        获取统计信息
        
        Returns:
            Dict[str, Any]: 统计信息
        """
        return {
            "total_games": len(self.games),
            "total_players": len(self.player_to_game),
            "games_by_type": self._count_games_by_type()
        }
    
    def _count_games_by_type(self) -> Dict[str, int]:
        """按类型统计游戏数量"""
        counts = {}
        for session in self.games.values():
            counts[session.game_type] = counts.get(session.game_type, 0) + 1
        return counts


# ========== 全局单例 ==========

_game_manager: Optional[GameManager] = None


def get_game_manager() -> GameManager:
    """
    获取全局游戏管理器实例
    
    Returns:
        GameManager: 全局游戏管理器实例
    """
    global _game_manager
    if _game_manager is None:
        _game_manager = GameManager()
    return _game_manager
