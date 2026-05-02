"""
FastAPI 应用主入口

创建和配置 FastAPI 应用，提供 HTTP API 和 WebSocket 端点
"""

import json
import logging
import shutil
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional, Type, Callable

from fastapi import FastAPI, WebSocket, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

import aiga_bricks
from aiga_bricks import GameInterface, RendererBase
from aiga_bricks.install import load_game_config, GameConfigError
from aiga_bricks.loader import ModuleLoader, get_game_factory, get_export_renderer

from .renderer_runner import RendererRunner
from .server_runner import ServerRunner
from .websocket_handler import WebSocketHandler

logger = logging.getLogger(__name__)


class DevServer:
    """
    DevServer 主类

    管理整个开发服务器的生命周期，包括：
    - FastAPI 应用
    - ServerRunner（游戏运行）
    - RendererRunner（Renderer 管理）
    - WebSocket 连接
    - 游戏模块加载与重载

    使用示例:
        server = DevServer(
            game_path=Path("./my_game"),
            static_dir="/path/to/frontend",
            load_js=True,
            config_path=Path("./.dev.json"),
            api_prefix="/api",
            host="127.0.0.1",
            port=8715
        )
        server.run()
    """

    def __init__(
        self,
        game_path: Path,
        static_dir: str,
        load_js: bool,
        config_path: Path,
        api_prefix: str,
        host: str,
        port: int
    ):
        """
        初始化 DevServer

        Args:
            game_path: 游戏包路径
            static_dir: DevTool 前端静态文件目录
            load_js: 是否加载 JavaScript（False 表示使用 HMR 模式）
            config_path: 开发配置文件路径
            api_prefix: API 路由前缀（为空字符串表示无前缀）
            host: 监听地址
            port: 监听端口
        """
        self._game_path = game_path
        self._static_dir = Path(static_dir)
        self._load_js = load_js
        self._config_path = config_path
        self._api_prefix = api_prefix.rstrip("/")  # 移除末尾的斜杠
        self._host = host
        self._port = port

        # 游戏模块相关（在 _load_game_module 中加载）
        self._game_factory: Optional[Callable[[str], GameInterface]] = None
        self._renderer_class: Optional[Type[RendererBase]] = None
        self._module_loader: Optional[ModuleLoader] = None
        self._game_type: str = ""
        self._game_config_default: Dict[str, Any] = {}  # game.json 中的默认配置
        self._game_config: Dict[str, Any] = {}  # 合并后的配置
        self._game_id: str = ""
        self._files_dir: Optional[Path] = None

        # 核心组件（在 startup 中初始化）
        self._server_runner: Optional[ServerRunner] = None
        self._renderer_runner: Optional[RendererRunner] = None
        self._websocket_handler: Optional[WebSocketHandler] = None

        # FastAPI 应用（在 create_app 中创建）
        self._app: Optional[FastAPI] = None

        # Visualizer 文件列表（在 _load_game_module 中填充）
        self._visualizer_file_entries: List[Dict[str, str]] = []

        logger.debug(f"DevServer initialized for game path {game_path}")

    def _get_temp_dir(self) -> Path:
        """
        获取 aiga_bricks 模块根目录下的 temp 文件夹路径

        Returns:
            Path: temp 目录路径
        """
        bricks_path = Path(aiga_bricks.__file__).parent
        return bricks_path / "temp"

    def _clear_and_create_temp_dir(self) -> Path:
        """
        清空并创建 temp 目录结构

        Returns:
            Path: temp 目录路径
        """
        temp_dir = self._get_temp_dir()

        # 如果存在，清空目录
        if temp_dir.exists():
            logger.debug(f"Clearing existing temp directory: {temp_dir}")
            shutil.rmtree(temp_dir, ignore_errors=True)

        # 创建目录结构
        server_dir = temp_dir / "server"
        renderer_dir = temp_dir / "renderer"
        files_dir = temp_dir / "files"

        server_dir.mkdir(parents=True, exist_ok=True)
        renderer_dir.mkdir(parents=True, exist_ok=True)
        files_dir.mkdir(parents=True, exist_ok=True)

        logger.debug(f"Created temp directory structure: {temp_dir}")
        return temp_dir

    def _load_config(self) -> Dict[str, Any]:
        """
        加载并合并配置

        1. 从 game.json 获取默认 config
        2. 如果 dev.json 存在，覆盖默认值
        3. 返回合并后的 config

        Returns:
            Dict[str, Any]: 合并后的配置
        """
        # 从 game.json 获取默认配置
        config = self._game_config_default.copy()

        # 加载 dev.json（如果存在）
        # 支持相对路径（相对于 game_path）和绝对路径
        config_file = self._config_path
        if not config_file.is_absolute():
            config_file = self._game_path / config_file

        if config_file.exists():
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    dev_config = json.load(f)
                # 覆盖默认配置
                config.update(dev_config)
                logger.info(f"Loaded dev config from {config_file}")
            except json.JSONDecodeError as e:
                logger.warning(f"Invalid dev config file {config_file}: {e}")
            except Exception as e:
                logger.warning(f"Failed to load dev config from {config_file}: {e}")
        else:
            logger.debug(f"Dev config file not found: {config_file}, using default config")

        return config

    async def _load_game_module(self, reload: bool = False) -> bool:
        """
        加载游戏模块

        流程:
        1. 解析 game.json 配置
        2. 清空并创建 temp 目录结构
        3. 复制文件到 temp 目录
        4. 使用 ModuleLoader 加载/重载模块
        5. 获取 game_factory 和 ExportRenderer

        Args:
            reload: 是否为重载模式。

        Returns:
            bool: 是否成功加载
        """
        from aiga_bricks.utils.markers import reset_markers
        reset_markers()

        if not self._game_path.exists():
            logger.error(f"Game path not found: {self._game_path}")
            return False

        try:
            # 1. 解析 game.json
            try:
                config = load_game_config(self._game_path)
            except GameConfigError as e:
                logger.error(f"Failed to load game config: {e}")
                return False

            self._game_type = config.get("type", self._game_path.name)
            self._game_config_default = config.get("default_config", {})
            self._game_id = f"dev-{self._game_type}"

            # 加载并合并 dev.json 配置
            self._game_config = self._load_config()

            # 2. 清空并创建 temp 目录
            temp_dir = self._clear_and_create_temp_dir()
            server_dir = temp_dir / "server"
            renderer_dir = temp_dir / "renderer"
            files_dir = temp_dir / "files"
            self._files_dir = files_dir

            # 3. 复制服务端文件 (files.backend)
            backend_files = config.get("files", {}).get("backend", [])
            for file_path in backend_files:
                src = self._game_path / file_path
                dst = server_dir / file_path
                if src.exists():
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dst)

            # 4. 复制客户端文件 (files.client)
            client_files = config.get("files", {}).get("client", [])
            self._visualizer_file_entries = []
            for entry in client_files:
                file_path = entry.get("path", "")
                file_type = entry.get("type", "")
                prefix = entry.get("prefix", "")

                src = self._game_path / file_path

                if file_type == "renderer":
                    # Renderer 文件复制到 renderer 目录
                    relative_path = file_path[len(prefix):] if file_path.startswith(prefix) else file_path
                    dst = renderer_dir / relative_path
                    if src.exists():
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(src, dst)
                elif file_type.startswith("visualizer"):
                    relative_path = file_path[len(prefix):] if file_path.startswith(prefix) else file_path
                    dst = files_dir / relative_path
                    if src.exists():
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(src, dst)
                    self._visualizer_file_entries.append({
                        "type": file_type,
                        "path": relative_path
                    })

            if not reload:
                with ModuleLoader(temp_dir) as loader:
                    server_module = loader.load_module("server")
                    renderer_module = loader.load_module("renderer")
                    self._game_factory = get_game_factory(server_module)
                    if self._game_factory is None:
                        logger.error("game_factory not found in server module")
                        return False
                    self._renderer_class = get_export_renderer(renderer_module)
                    if self._renderer_class is None:
                        logger.error("ExportRenderer not found in renderer module")
                        return False
                    self._module_loader = loader
            else:
                if self._module_loader is None:
                    logger.error("ModuleLoader not available for reload")
                    return False
                self._module_loader.reload_all(keep_cache=False)
                server_module = self._module_loader.get_module("server")
                renderer_module = self._module_loader.get_module("renderer")
                if server_module is None or renderer_module is None:
                    logger.error("Module not found in loader after reload")
                    return False
                self._game_factory = get_game_factory(server_module)
                self._renderer_class = get_export_renderer(renderer_module)
                if self._game_factory is None:
                    logger.error("game_factory not found in server module after reload")
                    return False
                if self._renderer_class is None:
                    logger.error("ExportRenderer not found in renderer module after reload")
                    return False

            logger.info(f"Loaded game module: {self._game_type} from {self._game_path}")
            return True

        except Exception as e:
            logger.exception(f"Failed to load game module: {e}")
            return False

    async def reload(self) -> bool:
        """
        热重载游戏模块

        流程:
        1. 停止当前游戏
        2. 重新加载游戏模块（会重新读取 dev.json）
        3. 重新初始化 ServerRunner 和 RendererRunner
        4. 通知客户端重载完成

        Returns:
            bool: 是否成功重载
        """
        logger.info("Reloading game module...")

        # 1. 停止当前游戏
        if self._server_runner:
            await self._server_runner.stop()
            self._server_runner.cleanup()
            self._server_runner = None

        if self._renderer_runner:
            self._renderer_runner.cleanup()
        self._renderer_runner = None

        # 2. 重新加载游戏模块（内部会重新调用 _load_config() 读取 dev.json）
        success = await self._load_game_module(reload=True)
        if not success:
            logger.error("Failed to reload game module")
            return False

        # 3. 重新创建组件
        self._renderer_runner = RendererRunner(
            renderer_class=self._renderer_class,
            game_type=self._game_type,
            ws_handler=self._websocket_handler,
            server_runner=None
        )
        logger.debug("RendererRunner recreated")

        self._server_runner = ServerRunner(
            game_factory=self._game_factory,
            game_id=self._game_id,
            ws_handler=self._websocket_handler,
            renderer_runner=self._renderer_runner
        )
        logger.debug(f"ServerRunner recreated for game {self._game_id}")

        # 4. 设置 RendererRunner 的 server_runner
        self._renderer_runner.set_server_runner(self._server_runner)

        # 5. 重新初始化游戏
        success = await self._server_runner.initialize(self._game_config)
        if not success:
            logger.error("Failed to initialize game after reload")
            return False

        logger.info(f"Game module reloaded successfully: {self._game_type}")
        return True

    def create_app(self) -> FastAPI:
        """
        创建并配置 FastAPI 应用

        Returns:
            FastAPI 应用实例
        """

        @asynccontextmanager
        async def lifespan(app: FastAPI):
            """应用生命周期管理"""
            # 启动时初始化
            await self._startup()
            yield
            # 关闭时清理
            await self._shutdown()

        app = FastAPI(
            title="AIGA DevServer",
            description="AI Game Arena Development Server",
            version="1.0.0",
            lifespan=lifespan
        )

        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

        # 注册路由
        self._register_routes(app)

        self._app = app
        return app

    def _get_api_path(self, path: str) -> str:
        """
        获取带 API 前缀的路径

        Args:
            path: 原始路径（如 "/ws"）

        Returns:
            str: 带前缀的路径（如 "/api/ws"）或原始路径（如果前缀为空）
        """
        if self._api_prefix:
            return f"{self._api_prefix}{path}"
        return path

    def _register_routes(self, app: FastAPI) -> None:
        """
        注册路由

        Args:
            app: FastAPI 应用实例
        """
        from aiga_bricks.utils.markers import get_markers

        # -1. /config — 服务器运行配置
        @app.get(self._get_api_path("/config"))
        async def config_endpoint():
            return {
                "load_js": self._load_js,
                "game_type": self._game_type,
                "game_id": self._game_id,
                "host": self._host,
                "port": self._port,
                "api_prefix": self._api_prefix,
            }

        # 0. 调试标记 HTTP 端点
        @app.get(self._get_api_path("/markers"))
        async def markers_endpoint():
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

        # 1. /files/index — 文件列表
        @app.get(self._get_api_path("/files/index"))
        async def files_index_endpoint():
            return {"files": self._visualizer_file_entries}

        # 2. /files/{filepath:path} — 文件服务
        @app.get(self._get_api_path("/files/{filepath:path}"))
        async def files_endpoint(filepath: str):
            if not self._files_dir or not self._files_dir.exists():
                raise HTTPException(status_code=404, detail="Files directory not found")
            file_path = self._files_dir / filepath
            if not file_path.exists() or not file_path.is_file():
                raise HTTPException(status_code=404, detail="File not found")
            return FileResponse(str(file_path))

        # 3. WebSocket 端点（带 API 前缀）
        @app.websocket(self._get_api_path("/ws"))
        async def websocket_endpoint(websocket: WebSocket) -> None:
            """WebSocket 连接端点"""
            if self._websocket_handler:
                await self._websocket_handler.handle_connection(websocket)
            else:
                await websocket.close(code=1011, reason="Server not ready")

    async def _startup(self) -> None:
        """启动时初始化"""
        logger.info("DevServer starting up...")

        # 1. 创建 WebSocketHandler（无依赖）
        self._websocket_handler = WebSocketHandler()
        logger.debug("WebSocketHandler created")

        # 2. 加载游戏模块
        success = await self._load_game_module()
        if not success:
            logger.error("Failed to load game module")
            raise RuntimeError("Game module loading failed")

        # 3. 挂载 / 路由（DevTool 前端）
        if self._app and self._static_dir.exists():
            self._app.mount("/", StaticFiles(directory=self._static_dir, html=True), name="static")
            logger.debug(f"Mounted / from {self._static_dir}")

        # 4. 创建 RendererRunner（依赖 ws_handler）
        self._renderer_runner = RendererRunner(
            renderer_class=self._renderer_class,
            game_type=self._game_type,
            ws_handler=self._websocket_handler,
            server_runner=None  # 延迟设置
        )
        logger.debug("RendererRunner created")

        # 5. 创建 ServerRunner（依赖 ws_handler 和 renderer_runner）
        self._server_runner = ServerRunner(
            game_factory=self._game_factory,
            game_id=self._game_id,
            ws_handler=self._websocket_handler,
            renderer_runner=self._renderer_runner
        )
        logger.debug(f"ServerRunner created for game {self._game_id}")

        # 6. 设置 RendererRunner 的 server_runner（解决循环引用）
        self._renderer_runner.set_server_runner(self._server_runner)
        logger.debug("ServerRunner set in RendererRunner")

        # 7. 注册事件监听器
        self._register_event_listeners()
        logger.debug("Event listeners registered")

        # 8. 激活日志捕获
        from aiga_bricks.utils import capture_log

        for source_type, runner in [("server", self._server_runner),
                                      ("renderer", self._renderer_runner)]:
            if runner and hasattr(runner, "_on_log"):
                capture_log(source_type, runner._on_log)
                logger.debug("Log capture activated for '%s'", source_type)

        # 9. 初始化游戏
        success = await self._server_runner.initialize(self._game_config)
        if not success:
            logger.error("Failed to initialize game")
            raise RuntimeError("Game initialization failed")

        logger.info(f"DevServer started for game {self._game_id}")

    def _register_event_listeners(self) -> None:
        """注册 WebSocket 事件监听器"""
        if not self._websocket_handler or not self._server_runner:
            return

        ws = self._websocket_handler

        # Renderer 管理
        ws.add_event_listener("create_renderer", self._handle_create_renderer)
        ws.add_event_listener("remove_renderer", self._handle_remove_renderer)
        ws.add_event_listener("control_renderer", self._handle_control_renderer)
        ws.add_event_listener("request_renderer", self._renderer_runner.handle_request_renderer)

        # Visualizer 管理
        ws.add_event_listener("connect_visualizer", self._handle_connect_visualizer)
        ws.add_event_listener("disconnect_visualizer", self._handle_disconnect_visualizer)

        # 游戏逻辑管理
        ws.add_event_listener("game_event", self._handle_game_event)
        ws.add_event_listener("request_state", self._handle_request_state)
        ws.add_event_listener("control_game", self._handle_control_game)

        # 心跳
        ws.add_event_listener("ping", self._handle_ping)

        # 重载
        ws.add_event_listener("reload", self._handle_reload)

    # ========== 事件处理器 ==========

    async def _handle_create_renderer(self, payload: Dict[str, Any]) -> None:
        """处理 create_renderer 事件"""
        player_id = payload.get("player_id")
        nickname = payload.get("nickname")

        if not player_id or not nickname:
            if self._websocket_handler:
                await self._websocket_handler.send_error("MISSING_FIELD", "player_id and nickname are required")
            return

        success = await self._server_runner.add_player(player_id, nickname)

        if not success and self._websocket_handler:
            await self._websocket_handler.send_error("CREATE_RENDERER_FAILED", f"Failed to create renderer for {player_id}")

    async def _handle_remove_renderer(self, payload: Dict[str, Any]) -> None:
        """处理 remove_renderer 事件"""
        player_id = payload.get("player_id")

        if not player_id:
            if self._websocket_handler:
                await self._websocket_handler.send_error("MISSING_FIELD", "player_id is required")
            return

        success = await self._server_runner.remove_player(player_id)

        if not success and self._websocket_handler:
            await self._websocket_handler.send_error("PLAYER_NOT_FOUND", f"Player {player_id} not found")

    async def _handle_control_renderer(self, payload: Dict[str, Any]) -> None:
        """处理 control_renderer 事件"""
        player_id = payload.get("player_id")
        action = payload.get("action")
        data = payload.get("data", {})

        if not player_id or not action:
            if self._websocket_handler:
                await self._websocket_handler.send_error("MISSING_FIELD", "player_id and action are required")
            return

        if action == "connect":
            success = await self._server_runner.connect_player(player_id)
        elif action == "disconnect":
            success = await self._server_runner.disconnect_player(player_id)
        elif action == "act":
            event_type = data.get("event_type", "")
            action_data = data.get("data", {})
            await self._server_runner.send_game_event(player_id, event_type, action_data)
        else:
            if self._websocket_handler:
                await self._websocket_handler.send_error("INVALID_ACTION", f"Unknown action: {action}")

    async def _handle_connect_visualizer(self, payload: Dict[str, Any]) -> None:
        """处理 connect_visualizer 事件"""
        player_id = payload.get("player_id")
        nickname = payload.get("nickname")
        mode = payload.get("mode", "player")

        if not player_id or not nickname:
            if self._websocket_handler:
                await self._websocket_handler.send_error("MISSING_FIELD", "player_id and nickname are required")
            return

        if mode != "player":
            logger.debug(f"connect_visualizer: viewer mode, skipping add_player for {player_id}")
            return

        success = await self._server_runner.add_player(player_id, nickname)

        if not success and self._websocket_handler:
            await self._websocket_handler.send_error("CONNECT_VISUALIZER_FAILED", f"Failed to connect visualizer for {player_id}")
            return

        if success and self._websocket_handler:
            await self._websocket_handler.send_message({
                "type": "state_sync",
                "payload": {
                    "game_id": self._game_id,
                    "status": self._server_runner.status,
                    "version": self._server_runner._state_version,
                    "players": self._server_runner.get_players(),
                    "state": self._server_runner.get_state() or {}
                }
            })

    async def _handle_disconnect_visualizer(self, payload: Dict[str, Any]) -> None:
        """处理 disconnect_visualizer 事件"""
        player_id = payload.get("player_id")

        if not player_id:
            if self._websocket_handler:
                await self._websocket_handler.send_error("MISSING_FIELD", "player_id is required")
            return

        if not player_id.startswith("p_"):
            logger.debug(f"disconnect_visualizer: viewer mode, skipping for {player_id}")
            return

        success = await self._server_runner.disconnect_player(player_id)

        if not success and self._websocket_handler:
            await self._websocket_handler.send_error("PLAYER_NOT_FOUND", f"Player {player_id} not found")

    async def _handle_game_event(self, payload: Dict[str, Any]) -> None:
        """处理 game_event 事件（C2S: Visualizer 发送游戏事件）"""
        player_id = payload.get("player_id")
        event_type = payload.get("event_type")
        event_data = payload.get("data", {})

        if not player_id or not event_type:
            if self._websocket_handler:
                await self._websocket_handler.send_error("MISSING_FIELD", "player_id and event_type are required")
            return

        await self._server_runner.send_game_event(player_id, event_type, event_data)

    async def _handle_request_state(self, payload: Dict[str, Any]) -> None:
        """处理 request_state 事件"""
        if not self._websocket_handler:
            return

        state = self._server_runner.get_state()
        if state is not None:
            await self._websocket_handler.send_message({
                "type": "state_response",
                "payload": {
                    "game_id": self._game_id,
                    "status": self._server_runner.status,
                    "version": self._server_runner._state_version,
                    "players": self._server_runner.get_players(),
                    "state": state
                }
            })
        else:
            await self._websocket_handler.send_error("GAME_NOT_INITIALIZED", "Game not initialized")

    async def _handle_control_game(self, payload: Dict[str, Any]) -> None:
        """处理 control_game 事件"""
        action = payload.get("action")
        data = payload.get("data", {})

        if not action:
            if self._websocket_handler:
                await self._websocket_handler.send_error("MISSING_FIELD", "action is required")
            return

        if action == "game_event":
            # 模拟游戏事件
            player_id = data.get("player_id")
            event_type = data.get("event_type")
            event_data = data.get("data", {})

            if not player_id or not event_type:
                if self._websocket_handler:
                    await self._websocket_handler.send_error("MISSING_FIELD", "player_id and event_type are required")
                return

            await self._server_runner.send_game_event(player_id, event_type, event_data)

        elif action == "system_event":
            # 系统管理事件
            event_type = data.get("event_type")
            event_data = data.get("data", {})

            if not event_type:
                if self._websocket_handler:
                    await self._websocket_handler.send_error("MISSING_FIELD", "event_type is required")
                return

            if event_type == "start_game":
                await self._server_runner.start()
                return
            elif event_type == "force_stop":
                await self._server_runner.stop()
                return
            else:
                result = await self._server_runner.send_system_event(event_type, event_data)
                if not result.get("success", True) and self._websocket_handler:
                    await self._websocket_handler.send_error(
                        result.get("error_code", "SYSTEM_EVENT_FAILED"),
                        result.get("error_message", "System event failed")
                    )
        else:
            if self._websocket_handler:
                await self._websocket_handler.send_error("INVALID_ACTION", f"Unknown action: {action}")

    async def _handle_ping(self, payload: Dict[str, Any]) -> None:
        """处理 ping 事件"""
        import time
        ping_timestamp = payload.get("timestamp", 0)

        if self._websocket_handler:
            await self._websocket_handler.send_message({
                "type": "pong",
                "payload": {
                    "ping_timestamp": ping_timestamp,
                    "server_timestamp": time.time()
                }
            })

    async def _handle_reload(self, payload: Dict[str, Any]) -> None:
        """处理 reload 事件"""
        success = await self.reload()
        if success:
            if self._websocket_handler:
                await self._websocket_handler.send_message({
                    "type": "reloaded",
                    "payload": {
                        "game_type": self._game_type
                    }
                })
        else:
            if self._websocket_handler:
                await self._websocket_handler.send_error("RELOAD_FAILED", "Failed to reload game")

    async def _shutdown(self) -> None:
        """关闭时清理"""
        logger.info("DevServer shutting down...")

        # 停止游戏
        if self._server_runner:
            await self._server_runner.stop()
            self._server_runner.cleanup()
            self._server_runner = None

        # 清理其他组件
        if self._renderer_runner:
            self._renderer_runner.cleanup()
        self._renderer_runner = None
        self._websocket_handler = None

        logger.info("DevServer shut down")

    def run(self) -> None:
        """
        运行服务器（阻塞）

        使用 uvicorn 启动 FastAPI 应用
        """
        import uvicorn

        if not self._app:
            self.create_app()

        logger.info(f"Starting DevServer on {self._host}:{self._port}")
        uvicorn.run(
            self._app,  # type: ignore
            host=self._host,
            port=self._port,
            log_level="info"
        )

    # ========== 属性访问 ==========

    @property
    def server_runner(self) -> Optional[ServerRunner]:
        """获取 ServerRunner 实例"""
        return self._server_runner

    @property
    def renderer_runner(self) -> Optional[RendererRunner]:
        """获取 RendererRunner 实例"""
        return self._renderer_runner

    @property
    def websocket_handler(self) -> Optional[WebSocketHandler]:
        """获取 WebSocketHandler 实例"""
        return self._websocket_handler

    @property
    def game_type(self) -> str:
        """获取游戏类型"""
        return self._game_type

    @property
    def game_id(self) -> str:
        """获取游戏实例 ID"""
        return self._game_id
