"""
猜数字 Pro Plus 游戏核心模块

实现 GameInterface 接口，提供完整的多轮猜数字游戏逻辑。
"""

import logging
import asyncio
from typing import Dict, Any, Optional

from aiga_bricks import GameInterface

from .types import PlayerId, GameStatus, GameConfig, RoundStatus
from .state import GameState
from .actions import GuessHandler

logger = logging.getLogger(__name__)


class NumberGuessGame(GameInterface):
    """
    猜数字 Pro Plus 游戏实现类

    实现 GameInterface 接口，支持：
    - 多轮游戏机制
    - 共享猜测次数
    - 范围衰减
    - 目标胜场判定
    """

    def __init__(self, game_id: str) -> None:
        """
        初始化游戏

        Args:
            game_id: 游戏唯一ID
        """
        super().__init__(game_id)
        self.game_id: str = game_id
        self.state: GameState = GameState(game_id)
        self.guess_handler: GuessHandler = GuessHandler(self.state)
        
        # 异步任务
        self._turn_timer_task: Optional[asyncio.Task] = None

        logger.info(f"NumberGuessGame initialized: {game_id}")

    def setup(self, config: Dict[str, Any]) -> None:
        """
        设置游戏配置

        Args:
            config: 游戏配置字典
        """
        game_config = GameConfig.from_dict(config)
        self.state.setup(game_config)
        logger.info(f"Game {self.game_id} configured: {game_config}")

    def get_state(self) -> Dict[str, Any]:
        """
        获取当前游戏状态（完整状态）

        Returns:
            Dict[str, Any]: 游戏状态字典
        """
        return self.state.to_dict()



    async def initialize(self) -> bool:
        """
        初始化游戏

        在游戏会话启动时调用，初始化游戏状态。

        Returns:
            bool: 是否成功初始化
        """
        self.state.status = GameStatus.WAITING
        logger.info(f"Game {self.game_id} initialized")
        return True

    def is_game_over(self) -> bool:
        """
        检查游戏是否结束

        Returns:
            bool: 游戏是否已结束
        """
        return self.state.status == GameStatus.FINISHED

    def is_full(self) -> bool:
        """
        检查游戏是否满员

        Returns:
            bool: 如果玩家数达到2人返回 True
        """
        return len(self.state.players) >= 2

    async def on_game_event(self, player_id: str, event_type: str, data: Dict[str, Any]) -> None:
        """
        处理游戏事件

        Args:
            player_id: 发送事件的玩家ID
            event_type: 事件类型
            data: 事件数据
        """
        logger.debug(f"Game event from {player_id}: {event_type}, data={data}")

        if event_type == "guess":
            await self._handle_guess_event(player_id, data)
        else:
            logger.warning(f"Unknown game event: {event_type}")

    async def on_system_event(self, event_type: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理系统事件

        Args:
            event_type: 系统事件类型
            data: 事件数据

        Returns:
            Dict[str, Any]: 处理结果，包含 success 和 message 字段
        """
        logger.debug(f"System event: {event_type}, data={data}")

        if event_type == "start_game":
            return await self._handle_start_game()

        elif event_type == "force_end":
            return await self._handle_force_end()

        elif event_type == "next_round":
            return await self._handle_next_round()

        elif event_type == "player_disconnect":
            # 处理玩家断线事件
            player_id = data.get("player_id")
            if player_id:
                logger.info(f"Player {player_id} disconnected from game {self.game_id}")
                # 游戏逻辑可以在这里处理断线（如暂停游戏、标记玩家离线等）
                # 注意：玩家仍保留在 GameSession.players 列表中，只是 is_connected=False
                # 如果需要移除玩家，应调用 self._notify_remove_player(player_id)
            return {
                "success": True,
                "message": "Player disconnect handled"
            }

        elif event_type == "force_stop":
            # 处理强制停止事件（游戏会话停止时调用）
            return await self._handle_force_stop()

        elif event_type == "add_player":
            # 处理添加玩家事件
            return await self._handle_add_player(data)

        return {
            "success": False,
            "message": f"未知的系统事件类型: {event_type}"
        }

    async def _handle_start_game(self) -> Dict[str, Any]:
        """
        处理开始游戏事件
        
        Returns:
            Dict[str, Any]: 处理结果
        """
        # 检查玩家数量
        if len(self.state.players) < 2:
            return {
                "success": False,
                "message": "玩家数量不足，需要2名玩家才能开始游戏"
            }
        
        # 开始第一轮
        self.state.status = GameStatus.PLAYING
        if not self.state.start_new_round():
            return {
                "success": False,
                "message": "开始第一轮失败"
            }
        
        # 启动回合定时器
        self._start_turn_timer()
        
        # 通知状态变化
        await self.notify_state_changed()
        
        # 发送游戏开始事件
        current_player = self.state.get_current_player()
        await self.emit_game_event("*", "game_started", {
            "game_id": self.game_id,
            "current_player_id": current_player.player_id if current_player else None,
            "current_player_nickname": current_player.nickname if current_player else None,
            "total_rounds": self.state.config.total_rounds,
            "target_wins": self.state.config.target_wins,
            "message": "游戏开始！"
        })
        logger.info(f"Game {self.game_id} started event emitted")
        
        return {
            "success": True,
            "message": "游戏已开始"
        }

    async def _handle_force_end(self) -> Dict[str, Any]:
        """
        处理强制结束事件

        Returns:
            Dict[str, Any]: 处理结果
        """
        self.state.status = GameStatus.FINISHED

        # 取消定时器
        if self._turn_timer_task:
            self._turn_timer_task.cancel()
            self._turn_timer_task = None

        await self.notify_state_changed()

        # 发送游戏结束事件
        data = self.guess_handler.get_game_end_data()
        await self.emit_game_event("*", "game_end", data)
        logger.info(f"Game {self.game_id} over, winner: {self.state.game_winner_id}")

        return {
            "success": True,
            "message": "游戏已强制结束"
        }

    async def _handle_force_stop(self) -> Dict[str, Any]:
        """
        处理强制停止事件（游戏会话停止时调用）

        游戏会话停止时调用，进行游戏清理工作。

        Returns:
            Dict[str, Any]: 处理结果
        """
        # 停止定时器
        if self._turn_timer_task:
            self._turn_timer_task.cancel()
            self._turn_timer_task = None

        # 设置游戏状态为结束
        self.state.status = GameStatus.FINISHED

        # 广播游戏停止事件
        await self.emit_game_event("*", "game_stopped", {
            "reason": "session_stopped",
            "message": "游戏会话已停止"
        })

        logger.info(f"Game {self.game_id} force stopped")

        return {
            "success": True,
            "message": "游戏已停止"
        }

    async def _handle_add_player(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理添加玩家事件

        Args:
            data: 包含 player_id, user_id, nickname 的事件数据

        Returns:
            Dict[str, Any]: 处理结果
        """
        player_id = data.get("player_id")
        user_id = data.get("user_id")
        nickname = data.get("nickname")

        if not player_id or not user_id or not nickname:
            return {
                "success": False,
                "message": "Missing required fields: player_id, user_id, nickname"
            }

        # 调用 state 添加玩家
        result = self.state.add_player(player_id, user_id, nickname)

        if result:
            logger.info(f"Player {player_id} ({nickname}) added to game {self.game_id}")
            return {
                "success": True,
                "message": f"Player {nickname} added successfully"
            }
        else:
            logger.warning(f"Failed to add player {player_id} to game {self.game_id}")
            return {
                "success": False,
                "message": "Failed to add player (game may be full or player already exists)"
            }

    async def _handle_next_round(self) -> Dict[str, Any]:
        """
        处理进入下一轮事件
        
        Returns:
            Dict[str, Any]: 处理结果
        """
        # 检查游戏是否已结束
        if self.state.status == GameStatus.FINISHED:
            return {
                "success": False,
                "message": "游戏已结束"
            }
        
        # 尝试进入下一轮
        has_next = self.state.end_round()
        
        if not has_next:
            # 游戏结束
            data = self.guess_handler.get_game_end_data()
            await self.emit_game_event("*", "game_end", data)
            logger.info(f"Game {self.game_id} over, winner: {self.state.game_winner_id}")
            return {
                "success": True,
                "message": "游戏已结束",
                "game_over": True
            }
        
        # 开始新一轮
        if not self.state.start_new_round():
            return {
                "success": False,
                "message": "开始新一轮失败"
            }
        
        # 重置定时器
        self._start_turn_timer()
        
        # 通知状态变化
        await self.notify_state_changed()
        
        # 发送轮次开始事件
        current_player = self.state.get_current_player()
        await self.emit_game_event("*", "round_started", {
            "round_number": self.state.current_round,
            "current_player_id": current_player.player_id if current_player else None,
            "current_player_nickname": current_player.nickname if current_player else None,
            "current_range": self.state.round_state.current_range if self.state.round_state else None,
        })
        logger.info(f"Round {self.state.current_round} started")
        
        return {
            "success": True,
            "message": f"第 {self.state.current_round} 轮开始"
        }

    async def _handle_guess_event(self, player_id: str, data: Dict[str, Any]) -> None:
        """
        处理猜测事件

        Args:
            player_id: 发送事件的玩家ID
            data: 事件数据
        """
        number = data.get("number")

        if number is None:
            logger.warning(f"Missing number in guess event from {player_id}")
            return

        # 执行猜测
        result = self.guess_handler.execute(player_id, number)

        if result.success:
            # 广播猜测结果
            await self.emit_game_event("*", "guess_result", result.data)
            logger.debug(f"Emitted guess_result event: {result.data}")
            
            # 通知状态变化
            await self.notify_state_changed()

            # 如果本轮结束
            round_state = self.state.round_state
            if round_state and round_state.status in (RoundStatus.FINISHED, RoundStatus.DRAW):
                # 取消定时器
                if self._turn_timer_task:
                    self._turn_timer_task.cancel()
                    self._turn_timer_task = None
                
                # 发送轮次结束事件
                round_end_data = self.guess_handler.get_round_end_data()
                await self.emit_game_event("*", "round_end", round_end_data)
                logger.info(f"Round {self.state.current_round} ended")
                
                # 检查游戏是否结束
                if self.state.status == GameStatus.FINISHED:
                    game_end_data = self.guess_handler.get_game_end_data()
                    await self.emit_game_event("*", "game_end", game_end_data)
                    logger.info(f"Game {self.game_id} over, winner: {self.state.game_winner_id}")
        else:
            # 发送错误给该玩家
            await self.emit_game_event(player_id, "error", {"message": result.error_message or "猜测失败"})
            logger.warning(f"Error sent to {player_id}: {result.error_message or '猜测失败'}")

    def _start_turn_timer(self) -> None:
        """
        启动回合定时器
        """
        # 取消之前的定时器
        if self._turn_timer_task:
            self._turn_timer_task.cancel()
        
        # 启动新的定时器
        self._turn_timer_task = asyncio.create_task(self._turn_timer())

    async def _turn_timer(self) -> None:
        """
        回合定时器协程
        
        处理回合超时逻辑
        """
        timeout = self.state.config.guess_timeout
        
        try:
            await asyncio.sleep(timeout)
            
            # 超时处理：自动切换到下一个玩家
            if (self.state.round_state and 
                self.state.round_state.status == RoundStatus.ONGOING):
                
                current_player = self.state.get_current_player()
                if current_player:
                    logger.info(f"Player {current_player.player_id} turn timeout")
                    
                    # 切换玩家
                    self.state.round_state.current_player_idx = (
                        self.state.round_state.current_player_idx + 1
                    ) % len(self.state.players)
                    
                    # 通知状态变化
                    await self.notify_state_changed()
                    
                    # 发送回合切换事件
                    next_player = self.state.get_current_player()
                    if next_player:
                        import time
                        await self.emit_game_event("*", "turn_changed", {
                            "previous_player_id": current_player.player_id,
                            "current_player_id": next_player.player_id,
                            "current_player_nickname": next_player.nickname,
                            "timeout_at": time.time() + self.state.config.guess_timeout
                        })
                        logger.debug(f"Turn changed to {next_player.player_id}")
                    
                    # 重启定时器
                    self._start_turn_timer()
                    
        except asyncio.CancelledError:
            logger.debug("Turn timer cancelled")
            raise
