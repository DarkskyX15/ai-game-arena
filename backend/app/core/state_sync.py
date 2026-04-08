"""
状态同步模块 - v2.0 校验版

负责游戏状态的版本控制、同步消息生成和状态校验。
支持全量状态（state_full）和增量更新（state_delta）。
新增状态校验机制，确保客户端状态一致性。

v2.0 架构:
- 状态计算和消息生成
- 状态哈希校验机制
- 通讯功能由 RoomManager 负责

依赖: pip install jsonpatch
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


class StateSync:
    """
    状态同步引擎 - v2.0 校验版
    
    负责游戏状态的版本控制、同步消息生成和状态校验。
    通讯功能由 RoomManager 负责。
    
    使用示例:
        state_sync = StateSync("game-001", validation_interval=100)
        
        # 更新状态
        old_snapshot = state_sync.update_state(new_game_state)
        
        # 生成增量消息（由 GameManager 通过 RoomManager 发送）
        delta_msg = state_sync.generate_delta_message(old_snapshot)
        
        # 检查是否需要发送校验请求
        if state_sync.increment_sync_counter():
            validation_msg = state_sync.generate_validation_request()
            # 通过 RoomManager 广播校验请求
    """
    
    def __init__(self, game_id: str, validation_interval: int = 100):
        """
        初始化状态同步引擎
        
        Args:
            game_id: 游戏ID
            validation_interval: 校验间隔（同步次数），默认100次
        """
        self.game_id = game_id
        self.validation_interval = validation_interval
        self._state: Dict[str, Any] = {}
        self._version: int = 0
        self._sync_count: int = 0  # 同步计数器
        self._state_hash: str = ""  # 状态哈希缓存
    
    # ========== 状态管理 ==========
    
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
    
    def update_state(self, new_state: Dict[str, Any]) -> StateSnapshot:
        """
        更新全量状态
        
        保存旧状态快照，更新为新状态，版本号递增，同时更新状态哈希。
        
        Args:
            new_state: 新的游戏状态
            
        Returns:
            StateSnapshot: 更新前的状态快照（用于生成增量）
        """
        old_snapshot = StateSnapshot(
            state=self.get_state(),
            version=self._version
        )
        
        self._state = new_state
        self._version += 1
        self._state_hash = self.compute_state_hash(new_state)  # 更新状态哈希
        
        logger.debug(
            f"State updated for game {self.game_id}: "
            f"version {old_snapshot.version} -> {self._version}, "
            f"hash: {self._state_hash}"
        )
        
        return old_snapshot
    
    def apply_delta(self, delta: List[Dict]) -> StateSnapshot:
        """
        应用增量更新
        
        使用 JSON Patch 格式应用状态变更。
        主要用于客户端或测试场景。
        
        Args:
            delta: JSON Patch 格式的增量列表
            
        Returns:
            StateSnapshot: 更新前的状态快照
            
        Raises:
            ValueError: 如果 patch 格式无效
        """
        old_snapshot = StateSnapshot(
            state=self.get_state(),
            version=self._version
        )
        
        try:
            # 使用 jsonpatch 库应用 patch
            patch = jsonpatch.JsonPatch(delta)
            self._state = patch.apply(self._state)
            
            self._version += 1
            
            logger.debug(
                f"Delta applied for game {self.game_id}: "
                f"version {old_snapshot.version} -> {self._version}"
            )
            
            return old_snapshot
            
        except Exception as e:
            logger.error(f"Failed to apply delta for game {self.game_id}: {e}")
            raise ValueError(f"Invalid delta format: {e}")
    
    # ========== 状态校验 ==========
    
    def compute_state_hash(self, state: Dict[str, Any]) -> str:
        """
        计算状态哈希值
        
        使用 MD5 哈希算法，取前8位作为校验值。
        
        Args:
            state: 状态字典
            
        Returns:
            str: 状态哈希值（前8位）
        """
        state_str = json.dumps(state, sort_keys=True, separators=(',', ':'))
        return hashlib.md5(state_str.encode()).hexdigest()[:8]
    
    def increment_sync_counter(self) -> bool:
        """
        增加同步计数器，返回是否需要进行校验
        
        Returns:
            bool: 是否达到校验间隔
        """
        self._sync_count += 1
        return self._sync_count % self.validation_interval == 0
    
    def generate_validation_request(self) -> Dict[str, Any]:
        """
        生成状态校验请求消息
        
        Returns:
            Dict: validation_request 消息
        """
        return create_validation_request_message(
            game_id=self.game_id,
            state_hash=self._state_hash,
            sync_count=self._sync_count
        )
    
    def get_sync_count(self) -> int:
        """获取当前同步计数"""
        return self._sync_count
    
    def get_state_hash(self) -> str:
        """获取当前状态哈希"""
        return self._state_hash
    
    # ========== 消息生成 ==========
    
    def generate_full_message(self) -> Dict[str, Any]:
        """
        生成全量状态消息
        
        使用 Pydantic 模型确保消息格式正确。
        
        Returns:
            Dict: state_full 格式的消息字典
        """
        return create_state_full_message(
            game_id=self.game_id,
            state=self.get_state(),
            version=self._version
        )
    
    def generate_delta_message(self, old_snapshot: StateSnapshot) -> Dict[str, Any]:
        """
        生成增量状态消息
        
        使用 jsonpatch 计算差异生成 JSON Patch 格式的增量。
        使用 Pydantic 模型确保消息格式正确。
        
        Args:
            old_snapshot: 更新前的状态快照
            
        Returns:
            Dict: state_delta 格式的消息字典
        """
        patch = self._compute_delta(old_snapshot.state, self._state)
        
        return create_state_delta_message(
            game_id=self.game_id,
            patch=patch,
            version=self._version
        )
    
    def _compute_delta(
        self,
        old_state: Dict[str, Any],
        new_state: Dict[str, Any]
    ) -> List[Dict]:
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
