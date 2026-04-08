"""
状态管理模块

处理游戏状态的全量同步和 JSON Patch 增量更新
"""

import json
import copy
import hashlib
import logging
from typing import Dict, Any, Optional, List

import jsonpatch

from aiga_client.exceptions import StateSyncError

logger = logging.getLogger(__name__)


class StateManager:
    """
    状态管理器
    
    维护游戏状态，处理全量同步和 JSON Patch 增量更新
    """
    
    def __init__(self):
        self._state: Optional[Dict[str, Any]] = None
        self._version: int = 0
        self._state_hash: str = ""
        self._sync_count: int = 0
    
    def apply_full_state(self, state: Dict[str, Any], version: int) -> None:
        """
        应用全量状态
        
        Args:
            state: 完整状态
            version: 状态版本号
        """
        self._state = copy.deepcopy(state)
        self._version = version
        self._state_hash = self._calculate_hash(state)
        self._sync_count += 1
        
        logger.debug(f"Applied full state, version={version}, hash={self._state_hash[:8]}")
    
    def apply_patch(self, patch: List[Dict[str, Any]], version: int) -> None:
        """
        应用 JSON Patch 增量更新
        
        使用 jsonpatch 库实现 RFC 6902 标准
        
        Args:
            patch: JSON Patch 操作列表
            version: 目标版本号
        """
        if self._state is None:
            raise StateSyncError("Cannot apply patch: no state initialized")
        
        # 版本检查
        if version != self._version + 1:
            logger.warning(
                f"Version mismatch: current={self._version}, received={version}"
            )
        
        try:
            # 应用 patch
            json_patch = jsonpatch.JsonPatch(patch)
            self._state = json_patch.apply(self._state)
            self._version = version
            self._state_hash = self._calculate_hash(self._state)
            self._sync_count += 1
            
            logger.debug(f"Applied patch, version={version}, hash={self._state_hash[:8]}")
        except jsonpatch.JsonPatchException as e:
            logger.exception(f"Failed to apply patch: {e}")
            raise StateSyncError(f"Patch application failed: {e}")
    
    def calculate_hash(self) -> str:
        """计算当前状态哈希（用于 validation_request）"""
        if self._state is None:
            return ""
        return self._calculate_hash(self._state)
    
    def _calculate_hash(self, state: Dict[str, Any]) -> str:
        """
        计算状态哈希（SHA256）
        
        Args:
            state: 状态字典
            
        Returns:
            十六进制哈希字符串
        """
        # 使用 canonical JSON 确保一致性
        state_json = json.dumps(state, sort_keys=True, separators=(',', ':'))
        return hashlib.sha256(state_json.encode('utf-8')).hexdigest()
    
    @property
    def state(self) -> Optional[Dict[str, Any]]:
        """获取当前状态副本"""
        if self._state is None:
            return None
        return copy.deepcopy(self._state)
    
    @property
    def version(self) -> int:
        """获取状态版本号"""
        return self._version
    
    @property
    def state_hash(self) -> str:
        """获取状态哈希"""
        return self._state_hash
    
    @property
    def sync_count(self) -> int:
        """获取同步次数"""
        return self._sync_count
    
    @property
    def is_initialized(self) -> bool:
        """状态是否已初始化"""
        return self._state is not None
    
    def reset(self) -> None:
        """重置状态"""
        self._state = None
        self._version = 0
        self._state_hash = ""
        self._sync_count = 0
        logger.debug("State reset")
