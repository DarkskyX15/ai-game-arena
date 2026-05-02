"""
日志注入与捕获工具

提供将标准 logging.Logger 接入自定义回调的机制，
用于 DevServer 捕获 GameInterface / RendererBase 的日志输出。

设计原则：
- 零侵入: 不修改 Logger，不依赖 monkey-patch
- Zero cleanup: 不需要 release_log 或 close()
"""

import logging
import threading
from typing import Callable, Dict, Optional, Tuple

# 日志回调类型：(source_type, level, message, timestamp)
LogCallback = Callable[[str, str, str, float], None]

# 全局注册表：source_type -> (logger_name, CallbackHandler)
_registry: Dict[str, Tuple[str, "CallbackHandler"]] = {}
_registry_lock = threading.Lock()


class CallbackHandler(logging.Handler):
    """
    回调式日志处理器

    将日志记录转发到注册的回调函数。
    Handler 本身不持有任何需释放的资源，不需要 close()。

    capture_log() 的覆盖语义保证旧回调被替换后旧对象可正常 GC。
    """

    def __init__(self, source_type: str, level: int = logging.NOTSET):
        super().__init__(level)
        self._source_type = source_type
        self._callback: Optional[LogCallback] = None
        self.setFormatter(logging.Formatter("%(message)s"))

    def set_callback(self, callback: Optional[LogCallback]) -> None:
        """设置回调"""
        self._callback = callback

    def emit(self, record: logging.LogRecord) -> None:
        if self._callback is None:
            return
        try:
            message = self.format(record)
            self._callback(self._source_type, record.levelname.lower(), message, record.created)
        except Exception:
            self.handleError(record)


def relog(logger: logging.Logger, source_type: str) -> logging.Logger:
    """
    注册 Logger 用于日志捕获。

    重复调用相同 (source_type, logger_name) 是幂等的，不会重复添加 Handler。

    Args:
        logger: Logger 实例（通常为 logging.getLogger(__name__)）
        source_type: 来源类型（"server" / "renderer"）

    Returns:
        传入的 Logger 实例（便于链式调用: logger = relog(getLogger(...), "server")）
    """
    with _registry_lock:
        existing = _registry.get(source_type)
        if existing and existing[0] == logger.name:
            return logger

    handler = CallbackHandler(source_type)
    logger.addHandler(handler)

    with _registry_lock:
        old = _registry.get(source_type)
        if old:
            old_logger = logging.getLogger(old[0])
            old_logger.removeHandler(old[1])
        _registry[source_type] = (logger.name, handler)

    return logger


def capture_log(source_type: str, callback: LogCallback) -> bool:
    """
    为指定 source_type 设置日志回调。

    只有通过 relog() 注册过的 source_type 才能被捕获。
    重复调用会覆盖旧回调，旧引用被切断后自动可 GC。
    设置回调后自动将 Logger 级别设为 DEBUG，确保所有级别日志均被捕获。

    Returns:
        bool: False 表示未找到对应 source_type
    """
    with _registry_lock:
        entry = _registry.get(source_type)
    if entry is None:
        return False
    logger = logging.getLogger(entry[0])
    logger.setLevel(logging.DEBUG)
    entry[1].set_callback(callback)
    return True


# ========== 逐实例日志捕获（供 Renderer 使用） ==========

from typing import Tuple as _Tuple

# 带 lid 的回调类型：(source_type, lid, level, message, timestamp)
LidLogCallback = Callable[[str, Optional[str], str, str, float], None]

# 独立注册表：(source_type, lid) -> (sub_logger_name, LidCallbackHandler)
_ilog_registry: Dict[_Tuple[str, str], _Tuple[str, "LidCallbackHandler"]] = {}
_ilog_registry_lock = threading.Lock()


class LidCallbackHandler(logging.Handler):
    """带 lid 的回调式日志处理器，emit() 时自动附加 lid"""

    def __init__(self, source_type: str, lid: str, level: int = logging.NOTSET):
        super().__init__(level)
        self._source_type = source_type
        self._lid = lid
        self._callback: Optional[LidLogCallback] = None
        self.setFormatter(logging.Formatter("%(message)s"))

    def set_callback(self, callback: Optional[LidLogCallback]) -> None:
        self._callback = callback

    def emit(self, record):
        if self._callback is None:
            return
        try:
            message = self.format(record)
            self._callback(self._source_type, self._lid,
                           record.levelname.lower(), message, record.created)
        except Exception:
            self.handleError(record)


# irelog 创建的子 Logger 的控制台输出级别（由 CLI 入口按 --verbose 设置）
_ilog_console_level: int = logging.INFO


def set_ilog_console_level(level: int) -> None:
    """
    设置所有 irelog 创建的子 Logger 的控制台输出级别。

    应在 DevServer 创建前调用。
    LidCallbackHandler（WS 转发）始终捕获所有级别，不受此设置影响。
    """
    global _ilog_console_level
    _ilog_console_level = level


class ILogConsoleHandler(logging.StreamHandler):
    """
    动态级别的控制台 Handler。

    每次 handle() 检查模块变量 _ilog_console_level，
    set_ilog_console_level() 调用后立即生效，无需遍历已创建的 Handler 实例。
    """

    def __init__(self):
        super().__init__()
        self.setFormatter(logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%H:%M:%S"
        ))

    def handle(self, record: logging.LogRecord) -> bool:
        if record.levelno >= _ilog_console_level:
            return super().handle(record)
        return False


class _ILoggerAdapter(logging.LoggerAdapter):
    """包装子 Logger 的适配器，提供与 Logger 相同的通用接口"""

    def __init__(self, sub_logger: logging.Logger, lid: str):
        super().__init__(sub_logger, {"lid": lid})

    def process(self, msg, kwargs):
        return msg, kwargs

    @property
    def name(self):
        return self.logger.name

    @property
    def level(self):
        return self.logger.level

    def setLevel(self, level):
        self.logger.setLevel(level)

    def addHandler(self, hdlr):
        self.logger.addHandler(hdlr)

    def removeHandler(self, hdlr):
        self.logger.removeHandler(hdlr)

    def isEnabledFor(self, level):
        return self.logger.isEnabledFor(level)

    def getChild(self, suffix):
        return self.logger.getChild(suffix)


def irelog(logger: logging.Logger, source_type: str, lid: str) -> _ILoggerAdapter:
    """
    为特定实例创建专属子 Logger。

    子 Logger propagation=False，不传播到父 Logger。
    LidCallbackHandler 将 lid 硬编码在 Handler 中，
    回调时自动附带 lid，实现逐实例日志追踪。

    Args:
        logger: 原始 Logger
        source_type: 来源类型（固定为 "renderer"）
        lid: 实例唯一 ID（如 player_id）

    Returns:
        _ILoggerAdapter: 包装子 Logger 的适配器
    """
    sub_logger_name = f"{logger.name}.{lid}"
    sub_logger = logging.getLogger(sub_logger_name)

    handler = LidCallbackHandler(source_type, lid)
    sub_logger.addHandler(handler)
    sub_logger.propagate = False
    sub_logger.setLevel(logging.DEBUG)

    # 添加控制台输出（propagation=False 后不再冒泡到父 Logger）
    if not any(isinstance(h, ILogConsoleHandler) for h in sub_logger.handlers):
        sub_logger.addHandler(ILogConsoleHandler())

    with _ilog_registry_lock:
        key = (source_type, lid)
        old = _ilog_registry.get(key)
        if old:
            old_logger = logging.getLogger(old[0])
            old_logger.removeHandler(old[1])
        _ilog_registry[key] = (sub_logger_name, handler)

    return _ILoggerAdapter(sub_logger, lid)


def capture_ilog(source_type: str, lid: str, callback: LidLogCallback) -> bool:
    """
    为指定 (source_type, lid) 的子 Logger 设置回调。

    Returns:
        bool: False 表示未找到对应条目
    """
    with _ilog_registry_lock:
        entry = _ilog_registry.get((source_type, lid))
    if entry is None:
        return False
    logging.getLogger(entry[0]).setLevel(logging.DEBUG)
    entry[1].set_callback(callback)
    return True
