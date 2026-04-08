"""
FastAPI 应用入口

这是 AI 游戏竞技场后端服务的入口文件，负责：
1. 创建 FastAPI 应用实例
2. 注册所有路由（REST API + WebSocket）
3. 配置中间件（CORS、日志等）
4. 管理应用生命周期（启动/关闭）
5. 初始化核心组件（数据库、GameManager 等）

启动方式:
    uvicorn main:app --reload
    
或:
    python -m uvicorn main:app --host 0.0.0.0 --port 8000
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.routes import api_router
from app.core.database import init_database, db
from app.core.game_manager import GameManager
from app.api.websocket.manager import register_websocket_routes

# 配置日志
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
# 关闭 aiosqlite 的调试输出
logging.getLogger("aiosqlite").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

# 全局 GameManager 实例
game_manager: GameManager | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用生命周期管理器
    
    处理应用启动和关闭时的初始化/清理工作。
    
    启动流程:
        1. 初始化数据库表结构
        2. 创建并启动 GameManager
        3. 注册游戏工厂（后续实现具体游戏时添加）
    
    关闭流程:
        1. 停止 GameManager（清理所有游戏会话）
        2. 关闭数据库连接
    """
    global game_manager
    
    logger.info("=" * 50)
    logger.info("AI Game Arena Server Starting...")
    logger.info("=" * 50)
    
    # ===== 启动阶段 =====
    try:
        # 1. 初始化数据库
        logger.info("Initializing database...")
        await init_database()
        logger.info("Database initialized successfully")
        
        # 2. 创建并启动 GameManager
        logger.info("Starting GameManager...")
        game_manager = GameManager(db=db)
        await game_manager.start()
        logger.info("GameManager started successfully")
        
        # 3. 使用 GameLoader 动态加载所有注册的游戏
        from app.core.game_loader import GameLoader
        
        if settings.games_registry_path.exists():
            game_loader = GameLoader(settings.games_registry_path)
            try:
                game_loader.load_registry()
                # 注册所有游戏（工厂 + 配置格式）
                results = game_loader.register_all_games(game_manager)
                success_count = sum(1 for success in results.values() if success)
                logger.info(f"Registered {success_count}/{len(results)} games via GameLoader")
                
                # 记录失败的注册
                for game_type, success in results.items():
                    if not success:
                        logger.warning(f"Failed to register game: {game_type}")
            except Exception as e:
                logger.error(f"Failed to load games from registry: {e}")
        else:
            logger.warning(f"Games registry not found: {settings.games_registry_path}")
        
        # 4. 注册 WebSocket 路由
        logger.info("Registering WebSocket routes...")
        register_websocket_routes(app, game_manager)
        logger.info("WebSocket routes registered")
        
        logger.info("Server startup complete!")
        
    except Exception as e:
        logger.error(f"Failed to start server: {e}", exc_info=True)
        raise
    
    # 让应用运行
    yield
    
    # ===== 关闭阶段 =====
    logger.info("=" * 50)
    logger.info("AI Game Arena Server Shutting down...")
    logger.info("=" * 50)
    
    try:
        # 1. 停止 GameManager
        if game_manager:
            logger.info("Stopping GameManager...")
            await game_manager.stop()
            logger.info("GameManager stopped")
        
        logger.info("Server shutdown complete!")
        
    except Exception as e:
        logger.error(f"Error during shutdown: {e}", exc_info=True)


def create_application() -> FastAPI:
    """
    创建并配置 FastAPI 应用实例
    
    Returns:
        FastAPI: 配置好的应用实例
    """
    app = FastAPI(
        title="AI Game Arena",
        description="AI 游戏竞技场 - 支持 AI 智能体对战的平台",
        version="0.1.0",
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url="/redoc" if settings.DEBUG else None,
        lifespan=lifespan
    )
    
    # ===== 配置 CORS =====
    # 解析 CORS 来源（逗号分隔的字符串转为列表）
    cors_origins = [
        origin.strip()
        for origin in settings.CORS_ORIGINS.split(",")
    ] if settings.CORS_ORIGINS != "*" else ["*"]
    
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["*"],
    )
    logger.info(f"CORS configured with origins: {cors_origins}")
    
    # ===== 注册路由 =====
    # 1. REST API 路由
    app.include_router(api_router)
    logger.info("REST API routes registered")
    
    # 2. WebSocket 路由（在 lifespan 中注册，需要 game_manager）
    # 注意：WebSocket 路由在 lifespan 中注册，确保 game_manager 已初始化
    
    return app


# 创建应用实例
app = create_application()


# ===== 根路由 =====
@app.get("/")
async def root():
    """
    根路由 - 返回服务基本信息
    
    Returns:
        dict: 服务信息
    """
    return {
        "name": "AI Game Arena",
        "version": "0.1.0",
        "description": "AI 游戏竞技场 - 支持 AI 智能体对战的平台",
        "docs": "/docs" if settings.DEBUG else None,
        "health": "/health"
    }


if __name__ == "__main__":
    import uvicorn
    print(settings)
    logger.info("Starting server from __main__...")
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="debug" if settings.DEBUG else "info"
    )
