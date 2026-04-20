#!/usr/bin/env python3
"""
aiga_bricks 命令行入口

提供统一的 CLI 接口，支持以下子命令：
1. run - 运行 DevServer
2. install - 安装游戏模块
3. list - 列出已安装游戏
4. uninstall - 卸载游戏模块
5. create-module - 创建游戏模块
6. create-vue - 创建 Vue 前端项目

使用方式：
    aiga run ./build-module/guess-number --port 8080
    aiga install /path/to/game_package
    aiga list
    aiga uninstall <game_type>
    aiga create-module my-game ./modules
    aiga create-vue my-game-ui ./frontend
"""

import sys
import argparse
from pathlib import Path
from typing import Optional


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(
        description="AI Game Arena - Development Tools",
        prog="aiga"
    )

    # 全局选项
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose output"
    )
    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s 0.1.0"
    )

    # 子命令
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # run 子命令
    run_parser = subparsers.add_parser(
        "run",
        help="Run DevServer for game development"
    )
    run_parser.add_argument(
        "game_path",
        type=str,
        help="Path to game package directory"
    )
    run_parser.add_argument(
        "--no-js",
        dest="load_js",
        action="store_false",
        default=True,
        help="Disable JavaScript loading (use HMR mode)"
    )
    run_parser.add_argument(
        "--port",
        type=int,
        default=8080,
        help="Server port (default: 8080)"
    )
    run_parser.add_argument(
        "--host",
        type=str,
        default="127.0.0.1",
        help="Server host (default: 127.0.0.1)"
    )
    run_parser.add_argument(
        "--open",
        dest="open_browser",
        action="store_true",
        default=False,
        help="Open browser automatically"
    )

    # install 子命令
    install_parser = subparsers.add_parser(
        "install",
        help="Install a game module from a package directory"
    )
    install_parser.add_argument(
        "package_path",
        type=str,
        help="Path to game package directory"
    )
    install_parser.add_argument(
        "--registry",
        type=str,
        default=None,
        help="Path to games registry file (default: auto-detect)"
    )
    install_parser.add_argument(
        "--backend-dir",
        type=str,
        default=None,
        help="Backend games directory (default: auto-detect)"
    )
    install_parser.add_argument(
        "--static-dir",
        type=str,
        default=None,
        help="Static files directory (default: auto-detect)"
    )
    install_parser.add_argument(
        "--manifest-dir",
        type=str,
        default=None,
        help="Manifest files directory (default: auto-detect)"
    )

    # list 子命令
    list_parser = subparsers.add_parser(
        "list",
        help="List all installed games"
    )
    list_parser.add_argument(
        "--registry",
        type=str,
        default=None,
        help="Path to games registry file (default: auto-detect)"
    )

    # uninstall 子命令
    uninstall_parser = subparsers.add_parser(
        "uninstall",
        help="Uninstall a game module"
    )
    uninstall_parser.add_argument(
        "game_type",
        type=str,
        help="Game type identifier (e.g., 'test-game')"
    )
    uninstall_parser.add_argument(
        "--registry",
        type=str,
        default=None,
        help="Path to games registry file (default: auto-detect)"
    )
    uninstall_parser.add_argument(
        "--backend-dir",
        type=str,
        default=None,
        help="Backend games directory (default: auto-detect)"
    )
    uninstall_parser.add_argument(
        "--static-dir",
        type=str,
        default=None,
        help="Static files directory (default: auto-detect)"
    )
    uninstall_parser.add_argument(
        "--manifest-dir",
        type=str,
        default=None,
        help="Manifest files directory (default: auto-detect)"
    )

    # create-module 子命令
    create_module_parser = subparsers.add_parser(
        "create-module",
        help="Create a new game module from template"
    )
    create_module_parser.add_argument(
        "module_name",
        type=str,
        help="Name of the game module"
    )
    create_module_parser.add_argument(
        "target_dir",
        type=str,
        nargs="?",
        default=".",
        help="Target directory (default: current directory)"
    )
    create_module_parser.add_argument(
        "--template",
        type=str,
        default="default",
        choices=["default", "minimal", "full"],
        help="Template type (default: default)"
    )

    # create-vue 子命令
    create_vue_parser = subparsers.add_parser(
        "create-vue",
        help="Create a new Vue frontend project"
    )
    create_vue_parser.add_argument(
        "project_name",
        type=str,
        help="Name of the Vue project"
    )
    create_vue_parser.add_argument(
        "target_dir",
        type=str,
        nargs="?",
        default=".",
        help="Target directory (default: current directory)"
    )
    create_vue_parser.add_argument(
        "--typescript",
        dest="typescript",
        action="store_true",
        default=True,
        help="Use TypeScript (default: True)"
    )
    create_vue_parser.add_argument(
        "--no-typescript",
        dest="typescript",
        action="store_false",
        help="Use JavaScript instead of TypeScript"
    )
    create_vue_parser.add_argument(
        "--pinia",
        dest="pinia",
        action="store_true",
        default=True,
        help="Include Pinia for state management (default: True)"
    )
    create_vue_parser.add_argument(
        "--no-pinia",
        dest="pinia",
        action="store_false",
        help="Exclude Pinia"
    )

    # new-admin 子命令
    new_admin_parser = subparsers.add_parser(
        "new-admin",
        help="Create the first admin user for the system"
    )
    new_admin_parser.add_argument(
        "--backend-dir",
        type=str,
        default=None,
        help="Backend directory path (default: auto-detect)"
    )
    new_admin_parser.add_argument(
        "--username",
        type=str,
        default=None,
        help="Admin username (default: from env ADMIN_USERNAME or 'admin')"
    )
    new_admin_parser.add_argument(
        "--email",
        type=str,
        default=None,
        help="Admin email (default: from env ADMIN_EMAIL or 'admin@example.com')"
    )
    new_admin_parser.add_argument(
        "--password",
        type=str,
        default=None,
        help="Admin password (default: from env ADMIN_PASSWORD or random)"
    )
    new_admin_parser.add_argument(
        "--save-credentials",
        action="store_true",
        default=False,
        help="Save credentials to a file (default: False)"
    )

    args = parser.parse_args()

    # 如果没有指定子命令，显示帮助
    if args.command is None:
        parser.print_help()
        sys.exit(0)

    # 根据子命令分发到具体实现
    if args.command == "run":
        from .scripts.run_dev import run_devserver
        exit_code = run_devserver(
            game_path=Path(args.game_path),
            load_js=args.load_js,
            port=args.port,
            host=args.host,
            open_browser=args.open_browser
        )
    elif args.command == "install":
        from .scripts.manage import install_game
        exit_code = install_game(
            game_package_path=Path(args.package_path),
            registry_path=Path(args.registry) if args.registry else None,
            backend_dir=Path(args.backend_dir) if args.backend_dir else None,
            static_files_dir=Path(args.static_dir) if args.static_dir else None,
            manifest_dir=Path(args.manifest_dir) if args.manifest_dir else None
        )
    elif args.command == "list":
        from .scripts.manage import list_games
        exit_code = list_games(
            registry_path=Path(args.registry) if args.registry else None
        )
    elif args.command == "uninstall":
        from .scripts.manage import uninstall_game
        exit_code = uninstall_game(
            game_type=args.game_type,
            registry_path=Path(args.registry) if args.registry else None,
            backend_dir=Path(args.backend_dir) if args.backend_dir else None,
            static_files_dir=Path(args.static_dir) if args.static_dir else None,
            manifest_dir=Path(args.manifest_dir) if args.manifest_dir else None
        )
    elif args.command == "create-module":
        from .scripts.create import create_module
        exit_code = create_module(
            module_name=args.module_name,
            target_dir=Path(args.target_dir),
            template=args.template
        )
    elif args.command == "create-vue":
        from .scripts.create import create_vue_project
        exit_code = create_vue_project(
            project_name=args.project_name,
            target_dir=Path(args.target_dir),
            typescript=args.typescript,
            pinia=args.pinia
        )
    elif args.command == "new-admin":
        from .scripts.admin import create_first_admin
        exit_code = create_first_admin(
            backend_dir=Path(args.backend_dir) if args.backend_dir else None,
            username=args.username,
            email=args.email,
            password=args.password,
            save_credentials=args.save_credentials
        )
    else:
        parser.print_help()
        exit_code = 0

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
