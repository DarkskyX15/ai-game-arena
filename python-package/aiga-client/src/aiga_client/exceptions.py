"""
AIGA Client 异常定义模块

定义客户端使用的所有自定义异常类
"""


class AIGAClientError(Exception):
    """AIGA Client 基础异常类"""
    
    def __init__(self, message: str = "", code: str = None):
        super().__init__(message)
        self.message = message
        self.code = code


class ConnectionError(AIGAClientError):
    """连接错误"""
    pass


class AuthenticationError(AIGAClientError):
    """认证错误"""
    pass


class StateSyncError(AIGAClientError):
    """状态同步错误"""
    pass


class RendererLoadError(AIGAClientError):
    """Renderer 加载错误"""
    pass


class FileDownloadError(AIGAClientError):
    """文件下载错误"""
    pass
