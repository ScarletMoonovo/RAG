"""文档与索引相关模型定义。"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, BigIntPrimaryKeyMixin, SoftDeleteMixin, TimestampMixin


class Document(Base, BigIntPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
    """定义原始文档主表。"""

    __tablename__ = "document"
    __table_args__ = (
        Index("idx_document_knowledge_base_id", "knowledge_base_id"),
        Index("idx_document_parse_status", "parse_status"),
        Index("idx_document_file_hash", "file_hash"),
    )

    # 记录文档所属知识库，支撑知识库级过滤。
    knowledge_base_id: Mapped[int] = mapped_column(
        ForeignKey("knowledge_base.id", ondelete="RESTRICT"),
        nullable=False,
        comment="所属知识库 ID",
    )
    # 记录文档标题，供前端管理页展示。
    title: Mapped[str] = mapped_column(String(255), nullable=False, comment="文档标题")
    # 记录文档来源类型，如文件、URL 或手工录入。
    source_type: Mapped[str] = mapped_column(String(32), nullable=False, comment="来源类型")
    # 记录文档来源地址，便于追溯原始文件。
    source_uri: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="来源地址")
    # 记录 MIME 类型，便于解析器路由。
    mime_type: Mapped[Optional[str]] = mapped_column(String(128), nullable=True, comment="MIME 类型")
    # 记录文件摘要，便于重复导入检测。
    file_hash: Mapped[Optional[str]] = mapped_column(String(128), nullable=True, comment="文件哈希")
    # 记录文件大小，便于基础运维观察。
    file_size: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True, comment="文件大小")
    # 记录文档语言，便于后续多语言优化。
    language: Mapped[Optional[str]] = mapped_column(String(32), nullable=True, comment="文档语言")
    # 记录解析状态，支撑文档管理页状态展示。
    parse_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default=text("'pending'"),
        comment="解析状态",
    )
    # 记录文档最新版本号，便于索引版本管理。
    latest_version_no: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default=text("1"),
        comment="最新版本号",
    )
    # 记录文档扩展元数据，用于解析补充信息。
    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
        comment="扩展元数据",
    )
    # 记录文档创建人，预留审计扩展能力。
    created_by: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True, comment="创建人 ID")

    # 关联所属知识库对象。
    knowledge_base = relationship("KnowledgeBase", back_populates="documents")
    # 关联文档切片集合。
    chunks = relationship("DocumentChunk", back_populates="document")
    # 关联索引任务集合。
    index_tasks = relationship("IndexTask", back_populates="document")


class DocumentChunk(Base, BigIntPrimaryKeyMixin):
    """定义文档切片表。"""

    __tablename__ = "document_chunk"
    __table_args__ = (
        UniqueConstraint("document_id", "index_version", "chunk_no", name="uq_document_chunk_version_no"),
        Index("idx_document_chunk_knowledge_base_id", "knowledge_base_id"),
        Index("idx_document_chunk_document_id", "document_id"),
        Index("idx_document_chunk_index_version", "index_version"),
    )

    # 记录切片所属知识库，便于跨文档检索过滤。
    knowledge_base_id: Mapped[int] = mapped_column(
        ForeignKey("knowledge_base.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属知识库 ID",
    )
    # 记录切片所属文档，便于回溯原文。
    document_id: Mapped[int] = mapped_column(
        ForeignKey("document.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属文档 ID",
    )
    # 记录索引版本，确保切片与向量版本一致。
    index_version: Mapped[int] = mapped_column(Integer, nullable=False, comment="索引版本")
    # 记录切片序号，保持切片顺序稳定。
    chunk_no: Mapped[int] = mapped_column(Integer, nullable=False, comment="切片序号")
    # 记录切片类型，预留表格、代码等扩展场景。
    chunk_type: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default=text("'text'"),
        comment="切片类型",
    )
    # 记录章节标题，便于引用展示。
    title: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, comment="小节标题")
    # 记录页码，便于 PDF 等文档回溯。
    page_no: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, comment="页码")
    # 记录 token 数量，便于切片策略优化。
    token_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, comment="Token 数量")
    # 记录字符数量，便于文本长度控制。
    char_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, comment="字符数量")
    # 记录切片正文，作为引用内容来源。
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="切片正文")
    # 记录切片预览，便于管理页摘要展示。
    content_preview: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="切片预览")
    # 记录原文起始偏移，便于定位。
    start_offset: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, comment="起始偏移")
    # 记录原文结束偏移，便于定位。
    end_offset: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, comment="结束偏移")
    # 记录切片扩展元数据，便于附加结构信息。
    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
        comment="扩展元数据",
    )
    # 记录切片创建时间，便于追踪索引构建过程。
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
        comment="创建时间",
    )

    # 关联文档对象。
    document = relationship("Document", back_populates="chunks")
    # 关联向量记录集合。
    embeddings = relationship("ChunkEmbedding", back_populates="document_chunk")


class IndexTask(Base, BigIntPrimaryKeyMixin, TimestampMixin):
    """定义索引任务表。"""

    __tablename__ = "index_task"
    __table_args__ = (
        UniqueConstraint("knowledge_base_id", "index_version", name="uq_index_task_kb_version"),
        Index("idx_index_task_document_id", "document_id"),
        Index("idx_index_task_status", "status"),
    )

    # 记录任务所属知识库。
    knowledge_base_id: Mapped[int] = mapped_column(
        ForeignKey("knowledge_base.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属知识库 ID",
    )
    # 记录任务所属文档，整库重建时允许为空。
    document_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("document.id", ondelete="SET NULL"),
        nullable=True,
        comment="所属文档 ID",
    )
    # 记录任务类型，区分重建与增量更新。
    task_type: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default=text("'full'"),
        comment="任务类型",
    )
    # 记录任务状态，用于前端展示和调度控制。
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default=text("'pending'"),
        comment="任务状态",
    )
    # 记录触发来源，便于区分手工与系统触发。
    trigger_source: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default=text("'manual'"),
        comment="触发来源",
    )
    # 记录本次索引使用的 Embedding Provider。
    embedding_provider: Mapped[str] = mapped_column(String(32), nullable=False, comment="向量模型 Provider")
    # 记录本次索引使用的 Embedding 模型名称。
    embedding_model: Mapped[str] = mapped_column(String(128), nullable=False, comment="向量模型名称")
    # 记录向量维度，便于校验索引兼容性。
    embedding_dimension: Mapped[int] = mapped_column(Integer, nullable=False, comment="向量维度")
    # 记录索引版本，用于切换生效版本。
    index_version: Mapped[int] = mapped_column(Integer, nullable=False, comment="索引版本")
    # 记录生成的切片数量，便于观测任务规模。
    chunk_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"), comment="切片数量")
    # 记录任务开始时间，便于统计耗时。
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="开始时间",
    )
    # 记录任务结束时间，便于统计耗时。
    finished_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="结束时间",
    )
    # 记录失败原因，便于排障。
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="错误信息")
    # 记录任务扩展元数据，便于后续扩展。
    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
        comment="扩展元数据",
    )

    # 关联知识库对象。
    knowledge_base = relationship("KnowledgeBase", back_populates="index_tasks")
    # 关联文档对象。
    document = relationship("Document", back_populates="index_tasks")
    # 关联向量记录集合。
    embeddings = relationship("ChunkEmbedding", back_populates="index_task")


class ChunkEmbedding(Base, BigIntPrimaryKeyMixin):
    """定义切片向量表。"""

    __tablename__ = "chunk_embedding"
    __table_args__ = (
        UniqueConstraint("document_chunk_id", "index_task_id", name="uq_chunk_embedding_chunk_task"),
        Index("idx_chunk_embedding_knowledge_base_id", "knowledge_base_id"),
        Index("idx_chunk_embedding_index_task_id", "index_task_id"),
    )

    # 记录向量所属知识库，便于多知识库隔离。
    knowledge_base_id: Mapped[int] = mapped_column(
        ForeignKey("knowledge_base.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属知识库 ID",
    )
    # 记录向量所属切片，便于回溯原文。
    document_chunk_id: Mapped[int] = mapped_column(
        ForeignKey("document_chunk.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属切片 ID",
    )
    # 记录产生该向量的索引任务。
    index_task_id: Mapped[int] = mapped_column(
        ForeignKey("index_task.id", ondelete="CASCADE"),
        nullable=False,
        comment="索引任务 ID",
    )
    # 记录向量 Provider，便于排障与审计。
    embedding_provider: Mapped[str] = mapped_column(String(32), nullable=False, comment="向量模型 Provider")
    # 记录向量模型名称，便于区分不同索引版本。
    embedding_model: Mapped[str] = mapped_column(String(128), nullable=False, comment="向量模型名称")
    # 记录向量维度，便于一致性校验。
    embedding_dimension: Mapped[int] = mapped_column(Integer, nullable=False, comment="向量维度")
    # 记录相似度检索用的向量值。
    embedding: Mapped[list[float]] = mapped_column(Vector(), nullable=False, comment="向量数据")
    # 记录扩展元数据，便于后续附加检索特征。
    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
        comment="扩展元数据",
    )
    # 记录向量创建时间。
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
        comment="创建时间",
    )

    # 关联切片对象。
    document_chunk = relationship("DocumentChunk", back_populates="embeddings")
    # 关联索引任务对象。
    index_task = relationship("IndexTask", back_populates="embeddings")
