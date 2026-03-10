"""SQLAlchemy 基础模型定义。"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, DateTime, MetaData, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# 统一定义约束命名规则，便于 Alembic 迁移和数据库排障。
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """声明式模型基类。"""

    # 统一注入带命名规则的元数据对象。
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class TimestampMixin:
    """为核心业务表提供统一的时间字段。"""

    # 记录数据创建时间，便于排序和追踪。
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        comment="创建时间",
    )
    # 记录数据更新时间，便于后续增量处理。
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        comment="更新时间",
    )


class SoftDeleteMixin:
    """为需要软删除的表提供删除时间字段。"""

    # 记录逻辑删除时间，未删除时保持为空。
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="逻辑删除时间",
    )


class BigIntPrimaryKeyMixin:
    """为核心表提供统一的大整数主键。"""

    # 使用大整数主键，便于后续数据规模增长。
    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
        comment="主键",
    )
