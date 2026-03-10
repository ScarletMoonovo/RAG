"""Alembic 环境配置。"""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core.config import settings
from app.models import Base

# 读取 Alembic 配置对象，供迁移环境初始化。
config = context.config

# 使用应用配置覆盖默认数据库连接串，避免双份配置漂移。
config.set_main_option("sqlalchemy.url", settings.sqlalchemy_database_uri)

# 当 Alembic 配置了日志时，加载其日志配置。
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# 暴露模型元数据，供自动比较和迁移脚本生成使用。
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """在离线模式下运行迁移。"""
    # 读取当前数据库连接串，供 SQL 文本生成使用。
    database_url = config.get_main_option("sqlalchemy.url")
    # 配置离线模式上下文，生成不依赖实时连接的迁移 SQL。
    context.configure(
        url=database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )

    # 打开事务上下文并执行迁移。
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """在在线模式下运行迁移。"""
    # 构造数据库引擎配置，供 Alembic 在线执行迁移。
    alembic_section = config.get_section(config.config_ini_section, {})
    connectable = engine_from_config(
        alembic_section,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    # 建立连接并将其绑定到 Alembic 上下文。
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
        )

        # 在事务中执行迁移，确保脚本原子性。
        with context.begin_transaction():
            context.run_migrations()


# 根据当前执行模式选择对应的迁移入口。
if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
