#!/usr/bin/env python3
"""
CLI new-admin 子命令实现

提供创建首个管理员用户的功能。
功能从 backend/scripts/create_first_admin.py 迁移而来。

使用方式：
    from aiga_bricks.scripts.admin import create_first_admin
"""

import os
import sys
import asyncio
import uuid
import secrets
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


def _hash_password(password: str) -> str:
    """
    使用 bcrypt 哈希密码

    使用 SHA-256 预哈希处理长密码，避免 bcrypt 72字节限制
    同时防止具有相同前缀的长密码产生相同哈希值
    """
    import bcrypt
    password_bytes = password.encode('utf-8')

    # 如果密码超过72字节，使用 SHA-256 预哈希
    if len(password_bytes) > 72:
        password_bytes = hashlib.sha256(password_bytes).digest()

    salt = bcrypt.gensalt(rounds=12)
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode('utf-8')


def _get_database_path(backend_dir: Optional[Path] = None) -> Path:
    """获取数据库路径"""
    # 优先从环境变量获取
    db_path = os.getenv("DATABASE_PATH")
    if db_path:
        return Path(db_path)

    # 如果提供了 backend 目录，使用默认路径
    if backend_dir:
        return backend_dir / "data" / "buckshot.db"

    # 尝试自动检测 backend 目录
    cwd = Path.cwd()
    if (cwd / "data" / "buckshot.db").exists():
        return cwd / "data" / "buckshot.db"
    elif (cwd / "backend" / "data" / "buckshot.db").exists():
        return cwd / "backend" / "data" / "buckshot.db"

    # 默认使用当前目录
    return cwd / "data" / "buckshot.db"


def _get_backend_dir() -> Optional[Path]:
    """获取 backend 目录路径"""
    cwd = Path.cwd()

    # 检查当前目录是否是 backend
    if (cwd / "app" / "core").exists():
        return cwd

    # 检查上级目录是否有 backend
    if (cwd / "backend" / "app" / "core").exists():
        return cwd / "backend"

    return None


async def _init_database(db_path: Path) -> bool:
    """初始化数据库"""
    try:
        # 动态导入 backend 的数据库模块
        backend_dir = _get_backend_dir()
        if not backend_dir:
            print("❌ 无法找到 backend 目录")
            return False

        sys.path.insert(0, str(backend_dir))

        from app.core.database import init_database # type: ignore
        await init_database()
        return True
    except Exception as e:
        print(f"❌ 数据库初始化失败: {e}")
        return False


async def _create_admin_user(
    db_path: Path,
    username: str,
    email: str,
    password: str
) -> tuple[bool, Optional[str]]:
    """
    创建管理员用户

    Returns:
        (成功标志, 用户ID或错误信息)
    """
    try:
        # 动态导入 backend 的数据库模块
        backend_dir = _get_backend_dir()
        if not backend_dir:
            return False, "无法找到 backend 目录"

        sys.path.insert(0, str(backend_dir))

        from app.core.database import Database # type: ignore
        from app.models.user import UserRole # type: ignore

        db = Database(str(db_path))

        # 检查是否已存在管理员用户
        check_query = "SELECT COUNT(*) FROM users WHERE role = 'admin'"
        result = await db.fetch_one(check_query)
        admin_count = result[0] if result else 0

        if admin_count > 0:
            return False, f"系统中已存在 {admin_count} 个管理员用户"

        # 检查用户名是否已存在
        check_user_query = "SELECT user_id FROM users WHERE username = ? OR email = ?"
        existing = await db.fetch_one(check_user_query, (username, email))
        if existing:
            return False, f"用户名 '{username}' 或邮箱 '{email}' 已存在"

        # 生成密码哈希
        hashed_password = _hash_password(password)

        # 创建管理员用户
        user_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()

        insert_query = """
            INSERT INTO users (user_id, username, email, hashed_password, role, is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 1, ?, ?)
        """

        await db.execute(
            insert_query,
            (user_id, username, email, hashed_password, UserRole.ADMIN, now, now)
        )

        return True, user_id

    except Exception as e:
        return False, str(e)


def create_first_admin(
    backend_dir: Optional[Path] = None,
    username: Optional[str] = None,
    email: Optional[str] = None,
    password: Optional[str] = None,
    save_credentials: bool = False
) -> int:
    """
    new-admin 子命令实现

    创建首个管理员用户。如果系统中已存在管理员，则拒绝创建。

    Args:
        backend_dir: backend 目录路径（可选，默认自动检测）
        username: 管理员用户名（可选，默认从环境变量或 admin）
        email: 管理员邮箱（可选，默认从环境变量或 admin@example.com）
        password: 管理员密码（可选，默认从环境变量或随机生成）
        save_credentials: 是否将凭证保存到文件

    Returns:
        退出码（0 表示成功，1 表示失败）
    """
    print("=" * 50)
    print("AI Game Arena - 创建首个管理员用户")
    print("=" * 50)
    print()

    # 获取配置
    username = username or os.getenv("ADMIN_USERNAME", "admin")
    email = email or os.getenv("ADMIN_EMAIL", "admin@example.com")
    password = password or os.getenv("ADMIN_PASSWORD")

    # 获取 backend 目录
    if not backend_dir:
        backend_dir = _get_backend_dir()

    if not backend_dir:
        print("❌ 无法找到 backend 目录")
        print("   请在 backend 目录或其父目录中运行此命令")
        return 1

    # 获取数据库路径
    db_path = _get_database_path(backend_dir)
    print(f"📁 数据库路径: {db_path}")
    print(f"📁 Backend 目录: {backend_dir}")

    # 检查数据库文件是否存在，不存在则初始化
    if not db_path.exists():
        print(f"⚠️  数据库文件不存在，正在初始化...")
        success = asyncio.run(_init_database(db_path))
        if not success:
            return 1
        print("✅ 数据库初始化成功")

    # 如果没有设置密码，生成随机密码（限制长度在72字节以内）
    if not password:
        # 生成16字节随机数据，base64编码后约22字符，确保不超过72字节
        password = secrets.token_urlsafe(16)[:22]
        print(f"⚠️  未设置密码，已生成随机密码")

    # 创建管理员用户
    success, result = asyncio.run(_create_admin_user(db_path, username, email, password))

    if not success:
        print(f"❌ {result}")
        return 1

    user_id = result

    print()
    print("✅ 首个管理员用户创建成功！")
    print(f"   用户名: {username}")
    print(f"   邮箱: {email}")
    print(f"   密码: {password}")
    print(f"   用户ID: {user_id}")
    print("\n⚠️  请立即登录并修改默认密码！")

    # 如果密码是随机生成的或要求保存，保存到文件
    if (not os.getenv("ADMIN_PASSWORD") or save_credentials):
        credentials_file = "admin_credentials.txt"
        now = datetime.now(timezone.utc).isoformat()
        try:
            with open(credentials_file, "w") as f:
                f.write(f"Username: {username}\n")
                f.write(f"Email: {email}\n")
                f.write(f"Password: {password}\n")
                f.write(f"UserID: {user_id}\n")
                f.write(f"Created: {now}\n")
            print(f"\n📝 凭证已保存到: {credentials_file}")
            print("   请妥善保管并删除该文件！")
        except Exception as e:
            print(f"\n⚠️  无法保存凭证文件: {e}")

    return 0
