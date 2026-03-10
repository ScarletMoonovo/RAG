"""知识库相关模型定义。"""

from __future__ import annotations

from typing import Any, Optional

from sqlalchemy import BigInteger, Index, Integer, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, BigIntPrimaryKeyMixin, SoftDeleteMixin, TimestampMixin


class KnowledgeBase(Base, BigIntPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
    """定义知识库主表。"""

    __tablename__ = "knowledge_base"
    __table_args__ = (
        Index("idx_knowledge_base_owner_id", "owner_id"),
        Index("idx_knowledge_base_status", "status"),
    )

    # 定义知识库名称，用于前端展示和业务检索。
    name: Mapped[str] = mapped_column(String(128), nullable=False, comment="知识库名称")
    # 定义知识库编码，用于唯一标识知识库。
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, comment="知识库编码")
    # 定义知识库描述，便于维护人员理解用途。
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="知识库描述")
    # 定义知识库所有者，后续可扩展权限体系。
    owner_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True, comment="所有者 ID")
    # 定义知识库状态，控制是否允许写入与检索。
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default=text("'active'"),
        comment="知识库状态",
    )
    # 定义知识库可见性，预留后续权限控制能力。
    visibility: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default=text("'private'"),
        comment="知识库可见性",
    )
    # 定义默认生成模型 Provider，支持本地与云端切换。
    default_chat_provider: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default=text("'ollama'"),
        comment="默认生成模型 Provider",
    )
    # 定义默认生成模型名称，便于知识库级别定制。
    default_chat_model: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        server_default=text("'qwen3:8b'"),
        comment="默认生成模型名称",
    )
    # 定义默认 Embedding Provider，便于后续索引版本切换。
    default_embed_provider: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default=text("'ollama'"),
        comment="默认向量模型 Provider",
    )
    # 定义默认 Embedding 模型名称，用于索引构建配置。
    default_embed_model: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        server_default=text("'qwen3-embedding:4b'"),
        comment="默认向量模型名称",
    )
    # 记录当前生效的索引版本，用于检索切换。
    active_index_version: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, comment="生效索引版本")
    # 存放知识库级扩展字段，便于后续低成本演进。
    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
        comment="扩展元数据",
    )

    # 关联知识库下的文档，便于后续级联查询。
    documents = relationship("Document", back_populates="knowledge_base")
    # 关联知识库下的索引任务，便于追踪构建过程。
    index_tasks = relationship("IndexTask", back_populates="knowledge_base")
    # 关联知识库下的会话，便于问答追踪。
    chat_sessions = relationship("ChatSession", back_populates="knowledge_base")
