#!/usr/bin/env python3
"""
CLI run 子命令实现

提供 DevServer 启动功能。

使用方式：
    from aiga_bricks.scripts.run_dev import run_devserver
    run_devserver(Path("./my_game"), load_js=True, port=8080,
                  host="127.0.0.1", open_browser=False,
                  config_path=Path("./.dev.json"), api_prefix="/api")
"""

import logging
import webbrowser
from pathlib import Path

import aiga_bricks
from aiga_bricks.devtools.server import DevServer

logger = logging.getLogger(__name__)


def run_devserver(
    game_path: Path,
    load_js: bool,
    port: int,
    host: str,
    open_browser: bool,
    config_path: Path,
    api_prefix: str
) -> int:
    """
    run 子命令实现

    Args:
        game_path: 游戏包路径
        load_js: 是否加载 JavaScript（False 表示使用 HMR 模式）
        port: 服务器端口
        host: 服务器主机
        open_browser: 是否自动打开浏览器
        config_path: 开发配置文件路径
        api_prefix: API 路由前缀

    Returns:
        退出码（0 表示成功，1 表示失败）
    """
    try:
        # 1. 获取 static_dir（frontend 目录）
        bricks_path = Path(aiga_bricks.__file__).parent
        static_dir = bricks_path / "frontend"

        logger.info(f"Loading game from: {game_path}")
        logger.info(f"Static directory: {static_dir}")
        logger.info(f"Config file: {config_path}")
        logger.info(f"API prefix: {api_prefix if api_prefix else '(none)'}")

        # 2. 创建 DevServer（游戏模块加载在 DevServer 内部完成）
        server = DevServer(
            game_path=game_path,
            static_dir=str(static_dir),
            load_js=load_js,
            config_path=config_path,
            api_prefix=api_prefix,
            host=host,
            port=port
        )

        # 3. 可选：打开浏览器
        if open_browser:
            url = f"http://{host}:{port}"
            logger.info(f"Opening browser: {url}")
            webbrowser.open(url)

        # 4. 启动服务器（在 _startup 中加载游戏模块）
        logger.info(f"Starting DevServer on {host}:{port}")
        server.run()

        return 0

    except FileNotFoundError as e:
        logger.error(f"File not found: {e}")
        return 1

    except ImportError as e:
        logger.error(f"Failed to import module: {e}")
        return 1

    except Exception as e:
        logger.exception(f"Failed to start DevServer: {e}")
        return 1


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="AIGA DevServer")
    parser.add_argument("game_path", type=Path, help="Path to game package")
    parser.add_argument("--port", "-p", type=int, default=8715, help="Server port")
    parser.add_argument("--host", "-H", type=str, default="127.0.0.1", help="Server host")
    parser.add_argument("--no-js", action="store_true", help="Disable JS loading (HMR mode)")
    parser.add_argument("--open", "-o", action="store_true", help="Open browser automatically")

    args = parser.parse_args()

    # 配置日志
    # root logger 设为 DEBUG 使所有消息可达，级别过滤交给 StreamHandler
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.ERROR)
    console_handler.setFormatter(logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    ))
    root_logger.addHandler(console_handler)

    # 设置 irelog 子 Logger 的控制台级别
    from aiga_bricks.utils import set_ilog_console_level
    set_ilog_console_level(logging.ERROR)

    exit_code = run_devserver(
        game_path=args.game_path,
        load_js=not args.no_js,
        port=args.port,
        host=args.host,
        open_browser=args.open,
        config_path=Path("./.dev.json"),
        api_prefix="/api"
    )

    exit(exit_code)
