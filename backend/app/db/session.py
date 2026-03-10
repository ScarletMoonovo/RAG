"""数据库会话定义。"""

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

# 定义数据库引擎，后续仓储层与迁移工具都复用该对象。
engine = create_engine(
    settings.sqlalchemy_database_uri,
    echo=settings.app_debug,
    future=True,
    pool_pre_ping=True,
)

# 定义会话工厂，供请求作用域按需创建数据库会话。
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def get_db():
    """提供数据库会话依赖。"""
    # 创建新的数据库会话实例。
    database_session = SessionLocal()
    try:
        yield database_session
    finally:
        # 在请求结束后关闭数据库会话，避免连接泄漏。
        database_session.close()


def check_database_connection() -> tuple[bool, str]:
    """检测数据库连接是否可用。"""
    try:
        # 建立临时连接并执行最小探活查询。
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True, "数据库连接正常"
    except Exception as exc:  # noqa: BLE001
        # 捕获数据库连接异常，向健康检查返回简明错误信息。
        return False, f"数据库连接失败: {exc}"
