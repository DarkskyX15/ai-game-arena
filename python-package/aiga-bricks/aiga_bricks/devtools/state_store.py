"""
状态存储中心

管理游戏状态、生成状态同步消息（全量/增量）

设计原则：
- 参考后端 StateSync，但职责简化
- 不存储事件和日志（即时转发给 DevTool）
- 单连接场景，无需复杂校验机制

依赖: pip install jsonpatch
"""

import copy
import logging
from dataclasses import dataclass
from typing import Any, Dict, List

import jsonpatch

logger = logging.getLogger(__name__)


@dataclass
class StateSnapshot:
    """
    状态快照

    用于保存更新前的状态，以便生成增量。

    Attributes:
        state: 状态字典
        version: 状态版本号
    """
    state: Dict[str, Any]
    version: int


class StateStore:
    """
    状态存储中心（简化版 StateSync）

    职责：
    1. 管理游戏状态版本
    2. 生成全量/增量状态消息

    与后端 StateSync 的区别：
    - 不存储事件和日志（即时转发给 DevTool）
    - 不依赖 RoomManager
    - 简化校验机制（单连接场景）

    使用示例:
        state_store = StateStore("game-001")

        # 更新状态并获取消息
        message = state_store.update_state(new_game_state, is_full=True)
        # 通过 WebSocketHandler 发送 message 给 DevTool
    """

    def __init__(self, game_id: str):
        """
        初始化状态存储中心

        Args:
            game_id: 游戏ID
        """
        self._game_id = game_id
        self._state: Dict[str, Any] = {}
        self._version: int = 0

        logger.debug(f"StateStore initialized for game {game_id}")

    # ========== 状态访问 ==========

    def get_state(self) -> Dict[str, Any]:
        """
        获取当前状态的副本

        Returns:
            Dict[str, Any]: 当前状态的深拷贝
        """
        return copy.deepcopy(self._state)

    def get_version(self) -> int:
        """
        获取当前版本号

        Returns:
            int: 当前状态版本号
        """
        return self._version

    # ========== 状态更新 ==========

    def update_state(self, new_state: Dict[str, Any], is_full: bool = False) -> Dict[str, Any]:
        """
        更新游戏状态并生成同步消息

        Args:
            new_state: 新的游戏状态
            is_full: 是否发送全量状态（首次同步或出错恢复时使用）

        Returns:
            发送给 DevTool 的消息字典

        流程：
        1. 保存旧状态快照
        2. 更新为新状态，版本号递增
        3. 如果 is_full，生成 state_full 消息
           否则，计算 JSON Patch，生成 state_delta 消息
        """
        # 保存旧状态快照
        old_snapshot = StateSnapshot(
            state=self.get_state(),
            version=self._version
        )

        # 更新状态
        self._state = new_state
        self._version += 1

        logger.debug(
            f"State updated for game {self._game_id}: "
            f"version {old_snapshot.version} -> {self._version}"
        )

        # 生成消息
        if is_full or old_snapshot.version == 0:
            # 首次同步或要求全量
            return self._create_state_full_message(self._state, self._version)
        else:
            # 计算增量
            patch = self._compute_delta(old_snapshot.state, self._state)
            return self._create_state_delta_message(patch, self._version)

    def apply_delta(self, delta: List[Dict[str, Any]]) -> None:
        """
        应用增量更新

        使用 JSON Patch 格式应用状态变更。
        主要用于测试或特殊场景。

        Args:
            delta: JSON Patch 格式的增量列表

        Raises:
            ValueError: 如果 patch 格式无效
        """
        try:
            patch = jsonpatch.JsonPatch(delta)
            self._state = patch.apply(self._state)
            self._version += 1

            logger.debug(
                f"Delta applied for game {self._game_id}: "
                f"version incremented to {self._version}"
            )

        except Exception as e:
            logger.error(f"Failed to apply delta for game {self._game_id}: {e}")
            raise ValueError(f"Invalid delta format: {e}")

    # ========== 消息生成（内部方法） ==========

    def _create_state_full_message(self, state: Dict[str, Any], version: int) -> Dict[str, Any]:
        """
        生成全量状态消息

        Returns:
            {
                "type": "state_full",
                "payload": {
                    "game_id": str,
                    "state": Dict[str, Any],
                    "version": int
                }
            }
        """
        return {
            "type": "state_full",
            "payload": {
                "game_id": self._game_id,
                "state": copy.deepcopy(state),
                "version": version
            }
        }

    def _create_state_delta_message(self, patch: List[Dict[str, Any]], version: int) -> Dict[str, Any]:
        """
        生成增量状态消息

        Args:
            patch: JSON Patch 格式的差异列表
            version: 更新后的版本号

        Returns:
            {
                "type": "state_delta",
                "payload": {
                    "game_id": str,
                    "patch": List[Dict],
                    "version": int
                }
            }
        """
        return {
            "type": "state_delta",
            "payload": {
                "game_id": self._game_id,
                "patch": patch,
                "version": version
            }
        }

    def _compute_delta(self, old_state: Dict[str, Any], new_state: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        计算两个状态之间的差异

        使用 jsonpatch 库进行深度比较，生成 JSON Patch 格式的差异。

        Args:
            old_state: 旧状态
            new_state: 新状态

        Returns:
            List[Dict]: JSON Patch 格式的差异列表
        """
        return jsonpatch.make_patch(old_state, new_state).patch
