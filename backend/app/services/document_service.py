"""文档查询服务。"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Document, DocumentChunk, IndexTask, KnowledgeBase
from app.schemas.document import DocumentItem


def list_documents(session: Session, knowledge_base_id: int) -> list[DocumentItem]:
    """按知识库返回文档列表。"""
    # 读取知识库当前生效索引版本，便于统计切片数量。
    knowledge_base = session.get(KnowledgeBase, knowledge_base_id)
    active_index_version = knowledge_base.active_index_version if knowledge_base is not None else None

    # 构造聚合子查询，按当前生效索引版本统计每篇文档的切片数量。
    chunk_count_subquery = (
        select(
            DocumentChunk.document_id.label("document_id"),
            func.count(DocumentChunk.id).label("chunk_count"),
        )
        .where(
            DocumentChunk.knowledge_base_id == knowledge_base_id,
            DocumentChunk.index_version == active_index_version,
        )
        .group_by(DocumentChunk.document_id)
        .subquery()
    )

    # 构造当前知识库最新索引任务状态子查询，用于展示整体索引状态。
    latest_index_status_subquery = (
        select(IndexTask.status)
        .where(IndexTask.knowledge_base_id == knowledge_base_id)
        .order_by(IndexTask.created_at.desc())
        .limit(1)
        .scalar_subquery()
    )

    # 查询文档及其聚合字段。
    statement = (
        select(
            Document,
            func.coalesce(chunk_count_subquery.c.chunk_count, 0).label("chunk_count"),
            latest_index_status_subquery.label("index_status"),
        )
        .outerjoin(chunk_count_subquery, chunk_count_subquery.c.document_id == Document.id)
        .where(Document.knowledge_base_id == knowledge_base_id, Document.deleted_at.is_(None))
        .order_by(Document.updated_at.desc())
    )
    rows = session.execute(statement).all()
    return [
        _build_document_item(
            document=row[0],
            chunk_count=int(row[1] or 0),
            index_status=str(row[2] or "pending"),
            active_index_version=active_index_version,
        )
        for row in rows
    ]


def _build_document_item(
    document: Document,
    chunk_count: int,
    index_status: str,
    active_index_version: int | None,
) -> DocumentItem:
    """将文档模型转换为响应结构。"""
    # 将更新时间统一格式化为字符串，便于前端直接展示。
    updated_at_text = _format_datetime(document.updated_at)
    return DocumentItem(
        id=document.id,
        knowledge_base_id=document.knowledge_base_id,
        title=document.title,
        parse_status=document.parse_status,
        index_status=index_status,
        chunk_count=chunk_count,
        updated_at=updated_at_text,
        source_type=document.source_type,
        source_uri=document.source_uri,
        active_index_version=active_index_version,
    )


def _format_datetime(value: datetime | None) -> str:
    """格式化时间字段。"""
    # 当时间不存在时，返回空字符串避免前端报错。
    if value is None:
        return ""
    return value.strftime("%Y-%m-%d %H:%M:%S")
