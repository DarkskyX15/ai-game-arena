#!/usr/bin/env python3
"""
CLI create 子命令实现

提供 create-module 和 create-vue 子命令的实现。

使用方式：
    from aiga_bricks.scripts.create import create_module, create_vue_project
"""

from pathlib import Path
from typing import Dict, List, Optional, Set
import shutil
import re


def render_template_string(content: str, context: Dict[str, str]) -> str:
    """
    对字符串内容进行模板变量替换

    Args:
        content: 原始内容
        context: 模板变量替换映射

    Returns:
        替换后的内容
    """
    result = content
    for key, value in context.items():
        pattern = r'\{\{\s*' + re.escape(key) + r'\s*\}\}'
        result = re.sub(pattern, str(value), result)
    return result


def _prompt_overwrite(target_dir: Path) -> bool:
    """
    提示用户处理已存在的目录

    Args:
        target_dir: 已存在的目标目录

    Returns:
        True 表示清空并继续，False 表示取消创建
    """
    print(f"⚠️  Directory already exists: {target_dir}")
    print()
    print("Options:")
    print("  [Y] Clear and continue (default)")
    print("  [n] Cancel creation")
    print()

    while True:
        try:
            response = input("Your choice [Y/n]: ").strip().lower()
            if response in ('', 'y', 'yes'):
                # 清空目录
                print(f"  Clearing {target_dir}...")
                shutil.rmtree(target_dir)
                return True
            elif response in ('n', 'no'):
                print("  Cancelled.")
                return False
            else:
                print("  Please enter 'Y' or 'n'")
        except (KeyboardInterrupt, EOFError):
            print("\nAborted.")
            return False


def copy_template(
    template_dir: Path,
    target_dir: Path,
    context: Dict[str, str],
    *,
    skip_patterns: Optional[List[str]] = None,
    binary_extensions: Optional[Set[str]] = None
) -> None:
    """
    复制模板目录到目标路径，并进行字符串替换

    Args:
        template_dir: 模板源目录
        target_dir: 目标目录
        context: 模板变量替换映射
        skip_patterns: 跳过的文件/目录模式（glob 格式）
        binary_extensions: 视为二进制的文件扩展名

    Raises:
        FileNotFoundError: 模板目录不存在
        ValueError: 目标目录已存在且用户选择取消
    """
    if not template_dir.exists():
        raise FileNotFoundError(f"Template directory not found: {template_dir}")

    if target_dir.exists():
        # 提示用户选择
        if not _prompt_overwrite(target_dir):
            raise ValueError(f"Creation cancelled by user")

    skip_patterns = skip_patterns or []
    binary_extensions = binary_extensions or {
        '.png', '.jpg', '.jpeg', '.gif', '.ico', '.svg',
        '.woff', '.woff2', '.ttf', '.eot',
        '.mp3', '.mp4', '.ogg', '.wav',
        '.zip', '.tar', '.gz', '.rar',
        '.pdf', '.doc', '.docx', '.xls', '.xlsx'
    }

    # 创建目标目录
    target_dir.mkdir(parents=True, exist_ok=False)

    for source_path in template_dir.rglob('*'):
        # 检查是否跳过
        relative = source_path.relative_to(template_dir)
        should_skip = any(relative.match(pattern) for pattern in skip_patterns)
        if should_skip:
            continue

        target_path = target_dir / relative

        if source_path.is_dir():
            target_path.mkdir(parents=True, exist_ok=True)
        else:
            target_path.parent.mkdir(parents=True, exist_ok=True)

            # 检查是否为二进制文件
            ext = source_path.suffix.lower()
            if ext in binary_extensions:
                # 直接复制二进制文件
                shutil.copy2(source_path, target_path)
            else:
                # 读取、替换、写入
                content = source_path.read_text(encoding='utf-8')
                rendered = render_template_string(content, context)
                target_path.write_text(rendered, encoding='utf-8')


def _to_pascal_case(name: str) -> str:
    """将 snake_case 或 kebab-case 转换为 PascalCase"""
    return ''.join(word.capitalize() for word in re.split(r'[-_]', name))


def _get_package_root() -> Path:
    """获取 aiga_bricks 包根目录"""
    return Path(__file__).parent.parent


def _prepare_module_context(module_name: str, author: str) -> Dict[str, str]:
    """准备 create-module 的上下文（snake_case 变量）"""
    from datetime import datetime

    return {
        "module_name": module_name,
        "game_type": module_name.replace("_", "-"),
        "game_name": module_name.replace("_", " ").title(),
        "class_name": _to_pascal_case(module_name),
        "author": author,
        "year": str(datetime.now().year)
    }


def _prepare_vue_context(project_name: str, author: str, game_name: str = "") -> Dict[str, str]:
    """准备 create-vue 的上下文（camelCase 变量）"""
    from datetime import datetime

    if project_name:
        stripped = project_name.replace("@aiga/", "")
        game_type = stripped.replace("_", "-")
        default_game_name = stripped.replace("-", " ").title()
        class_name = _to_pascal_case(stripped)
    else:
        game_type = "custom-game"
        default_game_name = "Custom Game"
        class_name = "CustomGame"

    return {
        "projectName": project_name,
        "gameName": game_name or default_game_name,
        "gameType": game_type,
        "className": class_name,
        "author": author,
        "year": str(datetime.now().year)
    }


def create_module(
    module_name: str,
    target_dir: Optional[Path],
    author: str
) -> int:
    """
    create-module 子命令实现

    Args:
        module_name: 游戏模块名称（snake_case）
        target_dir: 目标目录
        author: 作者名

    Returns:
        退出码（0 表示成功，1 表示失败）
    """
    # 验证模块名
    if not re.match(r'^[a-z][a-z0-9_]*$', module_name):
        print(f"❌ Invalid module name: {module_name}")
        print("   Module name must be snake_case, start with lowercase letter")
        return 1

    # 准备上下文
    context = _prepare_module_context(module_name, author)

    # 确定模板目录
    template_dir = _get_package_root() / "templates" / "module"
    if not template_dir.exists():
        print(f"❌ Template directory not found: {template_dir}")
        return 1

    # 确定目标目录
    if target_dir is None:
        target_dir = Path.cwd() / module_name

    try:
        # 复制模板
        copy_template(template_dir, target_dir, context)

        print(f"✓ Created game module: {module_name}")
        print(f"  Location: {target_dir}")
        print(f"  Files:")
        print(f"    ├── game.json")
        print(f"    ├── server.py")
        print(f"    ├── renderer/")
        print(f"    │   ├── __init__.py")
        print(f"    │   └── renderer.py")
        print(f"    └── visualizer/")
        print(f"        └── visualizer.js")
        print()
        print("Next steps:")
        print(f"  1. cd {target_dir}")
        print("  2. Edit game.json to configure your game")
        print("  3. Implement game logic in server.py")
        print("  4. Implement state rendering in renderer/renderer.py")
        print("  5. Replace visualizer/visualizer.js with your UI code")

        return 0

    except FileNotFoundError as e:
        print(f"❌ Error: {e}")
        return 1
    except ValueError as e:
        print(f"❌ Error: {e}")
        return 1
    except Exception as e:
        print(f"❌ Failed to create module: {e}")
        return 1


def create_vue_project(
    project_name: str,
    target_dir: Optional[Path],
    author: str
) -> int:
    """
    create-vue 子命令实现

    Args:
        project_name: Vue 项目名称（可选，可为空字符串）
        target_dir: 目标目录
        author: 作者名

    Returns:
        退出码（0 表示成功，1 表示失败）
    """
    # 准备上下文（project_name 可能为空）
    context = _prepare_vue_context(project_name or "", author)

    # 确定模板目录
    template_dir = _get_package_root() / "templates" / "vue"
    if not template_dir.exists():
        print(f"❌ Template directory not found: {template_dir}")
        return 1

    # 确定目标目录
    if target_dir is None:
        if project_name:
            # 有项目名时，使用 {name}-visualizer 格式
            dir_name = project_name.replace("@aiga/", "").replace("@", "")
            target_dir = Path.cwd() / f"{dir_name}-visualizer"
        else:
            # 无项目名时，默认 visualizer
            target_dir = Path.cwd() / "visualizer"

    try:
        # 复制模板
        copy_template(template_dir, target_dir, context)

        print(f"✓ Created Vue project: {project_name}")
        print(f"  Location: {target_dir}")
        print(f"  Files:")
        print(f"    ├── package.json")
        print(f"    ├── vite.config.ts")
        print(f"    ├── tsconfig.json")
        print(f"    ├── index.html")
        print(f"    └── src/")
        print(f"        ├── main.ts")
        print(f"        ├── visualizer.ts")
        print(f"        ├── App.vue")
        print(f"        └── components/")
        print(f"            └── GameBoard.vue")
        print()
        print("Next steps:")
        print(f"  1. cd {target_dir}")
        print("  2. npm install")
        print("  3. npm run dev")
        print("  4. Edit src/ to implement your game visualizer")

        return 0

    except FileNotFoundError as e:
        print(f"❌ Error: {e}")
        return 1
    except ValueError as e:
        print(f"❌ Error: {e}")
        return 1
    except Exception as e:
        print(f"❌ Failed to create Vue project: {e}")
        return 1
