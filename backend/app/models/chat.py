"""问答会话相关模型定义。"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, BigIntPrimaryKeyMixin, SoftDeleteMixin, TimestampMixin


class ChatSession(Base, BigIntPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
    """定义问答会话表。"""

    __tablename__ = "chat_session"
    __table_args__ = (
        Index("idx_chat_session_knowledge_base_id", "knowledge_base_id"),
        Index("idx_chat_session_status", "status"),
    )

    # 记录会话所属知识库，便于按知识库过滤会话。
    knowledge_base_id: Mapped[int] = mapped_column(
        ForeignKey("knowledge_base.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属知识库 ID",
    )
    # 记录会话标题，便于前端会话列表展示。
    title: Mapped[str] = mapped_column(String(255), nullable=False, comment="会话标题")
    # 记录会话状态，便于后续归档或关闭。
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default=text("'active'"),
        comment="会话状态",
    )
    # 记录会话扩展元数据，便于保存上下文补充信息。
    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
        comment="扩展元数据",
    )

    # 关联所属知识库对象。
    knowledge_base = relationship("KnowledgeBase", back_populates="chat_sessions")
    # 关联消息集合。
    messages = relationship("ChatMessage", back_populates="chat_session")


class ChatMessage(Base, BigIntPrimaryKeyMixin):
    """定义会话消息表。"""

    __tablename__ = "chat_message"
    __table_args__ = (
        Index("idx_chat_message_chat_session_id", "chat_session_id"),
        Index("idx_chat_message_knowledge_base_id", "knowledge_base_id"),
        Index("idx_chat_message_role", "role"),
    )

    # 记录消息所属会话。
    chat_session_id: Mapped[int] = mapped_column(
        ForeignKey("chat_session.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属会话 ID",
    )
    # 记录消息所属知识库，便于直接按知识库追踪。
    knowledge_base_id: Mapped[int] = mapped_column(
        ForeignKey("knowledge_base.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属知识库 ID",
    )
    # 记录消息角色，区分用户与助手。
    role: Mapped[str] = mapped_column(String(32), nullable=False, comment="消息角色")
    # 记录消息正文，存储提问或回答内容。
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="消息正文")
    # 记录生成 Provider，便于结果审计。
    provider: Mapped[Optional[str]] = mapped_column(String(32), nullable=True, comment="模型 Provider")
    # 记录生成模型名称，便于回放。
    model_name: Mapped[Optional[str]] = mapped_column(String(128), nullable=True, comment="模型名称")
    # 记录 Prompt 版本，便于实验对比。
    prompt_version: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, comment="Prompt 版本")
    # 记录回答状态，便于前端状态展示。
    answer_status: Mapped[Optional[str]] = mapped_column(String(32), nullable=True, comment="回答状态")
    # 记录消息耗时，便于观测。
    latency_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, comment="耗时毫秒数")
    # 记录失败原因，便于定位问题。
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="错误信息")
    # 记录消息扩展元数据，便于保存流式状态等附加数据。
    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
        comment="扩展元数据",
    )
    # 记录消息创建时间，便于排序和回放。
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
        comment="创建时间",
    )

    # 关联所属会话对象。
    chat_session = relationship("ChatSession", back_populates="messages")
    # 关联检索记录集合。
    retrieval_records = relationship("RetrievalRecord", back_populates="chat_message")
    # 关联引用来源集合。
    answer_sources = relationship("AnswerSource", back_populates="chat_message")


class RetrievalRecord(Base, BigIntPrimaryKeyMixin):
    """定义检索记录表。"""

    __tablename__ = "retrieval_record"
    __table_args__ = (
        Index("idx_retrieval_record_chat_message_id", "chat_message_id"),
        Index("idx_retrieval_record_knowledge_base_id", "knowledge_base_id"),
    )

    # 记录检索对应的用户消息。
    chat_message_id: Mapped[int] = mapped_column(
        ForeignKey("chat_message.id", ondelete="CASCADE"),
        nullable=False,
        comment="用户消息 ID",
    )
    # 记录检索所属知识库，便于按知识库统计。
    knowledge_base_id: Mapped[int] = mapped_column(
        ForeignKey("knowledge_base.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属知识库 ID",
    )
    # 记录检索改写后的查询语句，便于排障。
    retrieval_query: Mapped[str] = mapped_column(Text, nullable=False, comment="检索查询")
    # 记录检索模式，便于后续实验对比。
    retrieval_mode: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default=text("'similarity'"),
        comment="检索模式",
    )
    # 记录检索 TopK 配置。
    top_k: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("4"), comment="TopK 数量")
    # 记录查询向量使用的 Provider。
    provider: Mapped[Optional[str]] = mapped_column(String(32), nullable=True, comment="检索 Provider")
    # 记录查询向量使用的模型名称。
    model_name: Mapped[Optional[str]] = mapped_column(String(128), nullable=True, comment="检索模型名称")
    # 记录命中切片数量。
    retrieved_chunk_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default=text("0"),
        comment="命中切片数量",
    )
    # 记录检索耗时。
    latency_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, comment="耗时毫秒数")
    # 记录检索错误。
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="错误信息")
    # 记录检索扩展元数据，如命中切片快照。
    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
        comment="扩展元数据",
    )
    # 记录检索创建时间。
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
        comment="创建时间",
    )

    # 关联所属用户消息。
    chat_message = relationship("ChatMessage", back_populates="retrieval_records")
    # 关联引用来源集合。
    answer_sources = relationship("AnswerSource", back_populates="retrieval_record")


class AnswerSource(Base, BigIntPrimaryKeyMixin):
    """定义回答引用来源表。"""

    __tablename__ = "answer_source"
    __table_args__ = (
        UniqueConstraint("chat_message_id", "source_order", name="uq_answer_source_message_order"),
        Index("idx_answer_source_document_id", "document_id"),
        Index("idx_answer_source_document_chunk_id", "document_chunk_id"),
    )

    # 记录引用所属回答消息。
    chat_message_id: Mapped[int] = mapped_column(
        ForeignKey("chat_message.id", ondelete="CASCADE"),
        nullable=False,
        comment="回答消息 ID",
    )
    # 记录关联的检索记录，便于回放命中来源。
    retrieval_record_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("retrieval_record.id", ondelete="SET NULL"),
        nullable=True,
        comment="检索记录 ID",
    )
    # 记录来源文档，便于引用跳转。
    document_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("document.id", ondelete="SET NULL"),
        nullable=True,
        comment="来源文档 ID",
    )
    # 记录来源切片，便于展示命中片段。
    document_chunk_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("document_chunk.id", ondelete="SET NULL"),
        nullable=True,
        comment="来源切片 ID",
    )
    # 记录来源排序，保证前端展示顺序稳定。
    source_order: Mapped[int] = mapped_column(Integer, nullable=False, comment="来源排序")
    # 记录来源标签，便于前端卡片展示。
    source_label: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, comment="来源标签")
    # 记录引用片段摘要。
    snippet: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="引用片段")
    # 记录检索分数，便于分析命中质量。
    score: Mapped[Optional[float]] = mapped_column(Float, nullable=True, comment="检索分数")
    # 记录来源扩展元数据。
    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
        comment="扩展元数据",
    )
    # 记录来源创建时间。
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
        comment="创建时间",
    )

    # 关联回答消息对象。
    chat_message = relationship("ChatMessage", back_populates="answer_sources")
    # 关联检索记录对象。
    retrieval_record = relationship("RetrievalRecord", back_populates="answer_sources")
