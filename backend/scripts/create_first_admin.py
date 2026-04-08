"""
创建首个管理员用户脚本

用于系统首次部署时创建第一个管理员账号。
使用方法:
    cd backend
    python scripts/create_first_admin.py

环境变量:
    ADMIN_USERNAME: 管理员用户名 (默认: admin)
    ADMIN_EMAIL: 管理员邮箱 (默认: admin@example.com)
    ADMIN_PASSWORD: 管理员密码 (默认: 随机生成并打印)
    DATABASE_PATH: 数据库文件路径 (默认: data/buckshot.db)
"""

import os
import sys
import asyncio
import uuid
import bcrypt
from datetime import datetime, timezone
from pathlib import Path

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import Database, init_database
from app.models.user import UserRole


def hash_password(password: str) -> str:
    """
    使用 bcrypt 哈希密码
    
    使用 SHA-256 预哈希处理长密码，避免 bcrypt 72字节限制
    同时防止具有相同前缀的长密码产生相同哈希值
    """
    import hashlib
    password_bytes = password.encode('utf-8')
    
    # 如果密码超过72字节，使用 SHA-256 预哈希
    if len(password_bytes) > 72:
        password_bytes = hashlib.sha256(password_bytes).digest()
    
    salt = bcrypt.gensalt(rounds=12)
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode('utf-8')


def get_database_path() -> str:
    """获取数据库路径"""
    # 优先从环境变量获取
    db_path = os.getenv("DATABASE_PATH")
    if db_path:
        return db_path
    
    # 默认路径：相对于 backend 目录
    backend_dir = Path(__file__).parent.parent
    default_path = backend_dir / "data" / "buckshot.db"
    return str(default_path)


async def create_first_admin():
    """创建首个管理员用户"""
    
    # 从环境变量获取配置
    username = os.getenv("ADMIN_USERNAME", "admin")
    email = os.getenv("ADMIN_EMAIL", "admin@example.com")
    password = os.getenv("ADMIN_PASSWORD")
    db_path = get_database_path()
    
    print(f"📁 数据库路径: {db_path}")
    
    # 检查数据库文件是否存在，不存在则初始化
    if not Path(db_path).exists():
        print(f"⚠️  数据库文件不存在，正在初始化...")
        try:
            await init_database()
            print("✅ 数据库初始化成功")
        except Exception as e:
            print(f"❌ 数据库初始化失败: {e}")
            return
    
    # 如果没有设置密码，生成随机密码（限制长度在72字节以内）
    if not password:
        import secrets
        # 生成16字节随机数据，base64编码后约22字符，确保不超过72字节
        password = secrets.token_urlsafe(16)[:22]
        print(f"⚠️  未设置 ADMIN_PASSWORD 环境变量，已生成随机密码")
    
    # 初始化数据库
    db = Database(db_path)
    
    try:
        # 检查是否已存在管理员用户
        check_query = "SELECT COUNT(*) FROM users WHERE role = 'admin'"
        result = await db.fetch_one(check_query)
        admin_count = result[0] if result else 0
        
        if admin_count > 0:
            print(f"⚠️  系统中已存在 {admin_count} 个管理员用户")
            print("   如需创建新的管理员，请使用前端管理后台或 API")
            return
        
        # 检查用户名是否已存在
        check_user_query = "SELECT user_id FROM users WHERE username = ? OR email = ?"
        existing = await db.fetch_one(check_user_query, (username, email))
        if existing:
            print(f"❌ 用户名 '{username}' 或邮箱 '{email}' 已存在")
            print("   请修改 ADMIN_USERNAME 或 ADMIN_EMAIL 环境变量")
            return
        
        # 生成密码哈希
        hashed_password = hash_password(password)
        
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
        
        print("✅ 首个管理员用户创建成功！")
        print(f"   用户名: {username}")
        print(f"   邮箱: {email}")
        print(f"   密码: {password}")
        print(f"   用户ID: {user_id}")
        print("\n⚠️  请立即登录并修改默认密码！")
        
        # 如果密码是随机生成的，建议保存到文件
        if not os.getenv("ADMIN_PASSWORD"):
            credentials_file = "admin_credentials.txt"
            with open(credentials_file, "w") as f:
                f.write(f"Username: {username}\n")
                f.write(f"Email: {email}\n")
                f.write(f"Password: {password}\n")
                f.write(f"UserID: {user_id}\n")
                f.write(f"Created: {now}\n")
            print(f"\n📝 凭证已保存到: {credentials_file}")
            print("   请妥善保管并删除该文件！")
        
    finally:
        # Database 类使用上下文管理器，不需要显式关闭
        pass


if __name__ == "__main__":
    print("=" * 50)
    print("AI Game Arena - 创建首个管理员用户")
    print("=" * 50)
    print()
    
    asyncio.run(create_first_admin())
