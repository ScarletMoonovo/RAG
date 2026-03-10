"""索引构建服务。"""

from __future__ import annotations

from datetime import datetime, timezone

from langchain_text_splitters import RecursiveCharacterTextSplitter
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AppException
from app.models import ChunkEmbedding, Document, DocumentChunk, IndexTask, KnowledgeBase
from app.schemas.document import DocumentUploadResponse, IndexTaskItem
from app.services.document_service import _build_document_item
from app.services.ingestion_service import read_document_text
from app.services.model_provider_service import resolve_embedding_runtime
from app.services.model_providers.factory import get_embedding_provider


def ingest_and_index_document(
    session: Session,
    *,
    knowledge_base: KnowledgeBase,
    document: Document,
) -> DocumentUploadResponse:
    """导入文档后执行整库索引构建。"""
    # 先持久化文档主记录，确保索引任务失败时文档仍可追踪。
    session.commit()
    session.refresh(document)
    session.refresh(knowledge_base)

    # 触发整库重建索引，保证知识库索引版本的一致性。
    index_task = rebuild_knowledge_base_index(
        session,
        knowledge_base=knowledge_base,
        trigger_source="document_upload",
        triggered_document_id=document.id,
    )

    # 查询当前生效索引版本下该文档的切片数量。
    chunk_count_statement = (
        select(func.count(DocumentChunk.id))
        .where(
            DocumentChunk.document_id == document.id,
            DocumentChunk.index_version == knowledge_base.active_index_version,
        )
    )
    chunk_count = int(session.execute(chunk_count_statement).scalar_one() or 0)

    # 组装上传响应结构，便于接口直接返回。
    document_item = _build_document_item(
        document=document,
        chunk_count=chunk_count,
        index_status=index_task.status,
        active_index_version=knowledge_base.active_index_version,
    )
    index_task_item = IndexTaskItem(
        id=index_task.id,
        status=index_task.status,
        index_version=index_task.index_version,
        embedding_provider=index_task.embedding_provider,
        embedding_model=index_task.embedding_model,
        chunk_count=index_task.chunk_count,
        error_message=index_task.error_message,
    )
    return DocumentUploadResponse(document=document_item, index_task=index_task_item)


def rebuild_knowledge_base_index(
    session: Session,
    *,
    knowledge_base: KnowledgeBase,
    trigger_source: str,
    triggered_document_id: int | None = None,
) -> IndexTask:
    """对知识库执行整库重建索引。"""
    # 查询知识库下当前有效文档，后续执行整库重建。
    documents = _list_active_documents(session, knowledge_base_id=knowledge_base.id)
    if not documents:
        raise AppException(
            "当前知识库没有可用于索引的文档",
            code="knowledge_base_has_no_documents",
            status_code=400,
            data={"knowledge_base_id": knowledge_base.id},
        )

    # 解析当前知识库的向量运行时配置。
    embedding_runtime = resolve_embedding_runtime(
        provider_name=knowledge_base.default_embed_provider,
        model_name=knowledge_base.default_embed_model,
    )
    embedding_provider = get_embedding_provider(provider_name=embedding_runtime.provider_name)
    next_index_version = _get_next_index_version(session, knowledge_base_id=knowledge_base.id)

    # 先创建任务记录并提交，确保后续失败时仍可更新状态。
    index_task = IndexTask(
        knowledge_base_id=knowledge_base.id,
        document_id=triggered_document_id,
        task_type="full",
        status="processing",
        trigger_source=trigger_source,
        embedding_provider=embedding_runtime.provider_name,
        embedding_model=embedding_runtime.model_name,
        embedding_dimension=0,
        index_version=next_index_version,
        started_at=datetime.now(timezone.utc),
    )
    session.add(index_task)
    session.commit()

    try:
        # 重新读取任务和知识库对象，进入索引事务。
        index_task = session.get(IndexTask, index_task.id)
        knowledge_base = session.get(KnowledgeBase, knowledge_base.id)
        if index_task is None or knowledge_base is None:
            raise AppException(
                "索引任务初始化失败",
                code="index_task_not_found",
                status_code=500,
            )

        # 清理目标版本的旧切片和向量，避免重复构建时残留脏数据。
        _delete_index_version_data(
            session,
            knowledge_base_id=knowledge_base.id,
            index_version=next_index_version,
        )

        # 切分知识库下所有文档，生成新的整库切片。
        chunk_records = _split_documents_into_chunks(
            documents=documents,
            knowledge_base_id=knowledge_base.id,
            index_version=next_index_version,
        )
        if not chunk_records:
            raise AppException(
                "文档切分结果为空，无法建立索引",
                code="empty_chunk_result",
                status_code=400,
                data={"knowledge_base_id": knowledge_base.id},
            )

        # 批量生成向量并校验向量维度。
        chunk_texts = [chunk_record.content for chunk_record in chunk_records]
        embeddings = _run_async(
            embedding_provider.embed_documents(
                texts=chunk_texts,
                model_name=embedding_runtime.model_name,
            )
        )
        embedding_dimension = _resolve_embedding_dimension(embeddings)

        # 持久化切片记录。
        session.add_all(chunk_records)
        session.flush()

        # 将向量写入数据库，确保与索引版本强绑定。
        embedding_records = []
        for chunk_record, embedding in zip(chunk_records, embeddings, strict=True):
            embedding_records.append(
                ChunkEmbedding(
                    knowledge_base_id=knowledge_base.id,
                    document_chunk_id=chunk_record.id,
                    index_task_id=index_task.id,
                    embedding_provider=embedding_runtime.provider_name,
                    embedding_model=embedding_runtime.model_name,
                    embedding_dimension=embedding_dimension,
                    embedding=embedding,
                    metadata_json={},
                )
            )
        session.add_all(embedding_records)

        # 更新知识库和任务状态，标记当前版本已生效。
        knowledge_base.active_index_version = next_index_version
        index_task.status = "completed"
        index_task.chunk_count = len(chunk_records)
        index_task.embedding_dimension = embedding_dimension
        index_task.finished_at = datetime.now(timezone.utc)
        session.commit()
        session.refresh(index_task)
        session.refresh(knowledge_base)
        return index_task
    except Exception as exc:  # noqa: BLE001
        # 回滚当前事务后，将任务状态更新为失败并保留错误信息。
        session.rollback()
        failed_task = session.get(IndexTask, index_task.id)
        if failed_task is not None:
            failed_task.status = "failed"
            failed_task.error_message = str(exc)
            failed_task.finished_at = datetime.now(timezone.utc)
            session.commit()
            session.refresh(failed_task)
            return failed_task
        raise


def _list_active_documents(session: Session, *, knowledge_base_id: int) -> list[Document]:
    """查询知识库下的有效文档。"""
    # 仅查询未删除文档，避免将废弃文档纳入新索引。
    statement: Select[tuple[Document]] = (
        select(Document)
        .where(Document.knowledge_base_id == knowledge_base_id, Document.deleted_at.is_(None))
        .order_by(Document.created_at.asc())
    )
    return list(session.execute(statement).scalars().all())


def _get_next_index_version(session: Session, *, knowledge_base_id: int) -> int:
    """计算知识库下一次索引版本号。"""
    # 读取当前最大的索引版本号，为新版本顺延加一。
    statement = select(func.max(IndexTask.index_version)).where(IndexTask.knowledge_base_id == knowledge_base_id)
    current_max_version = session.execute(statement).scalar_one()
    return int(current_max_version or 0) + 1


def _delete_index_version_data(session: Session, *, knowledge_base_id: int, index_version: int) -> None:
    """清理目标索引版本的旧数据。"""
    # 先删除向量记录，再删除切片记录，保证外键顺序正确。
    chunk_ids_statement = select(DocumentChunk.id).where(
        DocumentChunk.knowledge_base_id == knowledge_base_id,
        DocumentChunk.index_version == index_version,
    )
    chunk_ids = list(session.execute(chunk_ids_statement).scalars().all())
    if chunk_ids:
        session.query(ChunkEmbedding).filter(ChunkEmbedding.document_chunk_id.in_(chunk_ids)).delete(
            synchronize_session=False
        )
    session.query(DocumentChunk).filter(
        DocumentChunk.knowledge_base_id == knowledge_base_id,
        DocumentChunk.index_version == index_version,
    ).delete(synchronize_session=False)


def _split_documents_into_chunks(
    *,
    documents: list[Document],
    knowledge_base_id: int,
    index_version: int,
) -> list[DocumentChunk]:
    """将文档切分为切片记录。"""
    # 创建 LangChain 递归切分器，遵循标准文本切分流程。
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.text_chunk_size,
        chunk_overlap=settings.text_chunk_overlap,
        separators=["\n\n", "\n", "。", "，", " ", ""],
    )
    chunk_records: list[DocumentChunk] = []
    for document in documents:
        # 读取文档文本并执行清洗。
        document_text = read_document_text(document)
        # 将文档切分为多个文本块。
        split_texts = text_splitter.split_text(document_text)
        if not split_texts:
            raise AppException(
                "文档切分结果为空",
                code="document_chunk_empty",
                status_code=400,
                data={"document_id": document.id},
            )
        for chunk_no, chunk_text in enumerate(split_texts, start=1):
            # 构造切片 ORM 记录，后续统一持久化。
            chunk_records.append(
                DocumentChunk(
                    knowledge_base_id=knowledge_base_id,
                    document_id=document.id,
                    index_version=index_version,
                    chunk_no=chunk_no,
                    chunk_type="text",
                    title=document.title,
                    token_count=None,
                    char_count=len(chunk_text),
                    content=chunk_text,
                    content_preview=chunk_text[:120],
                    metadata_json={},
                )
            )
    return chunk_records


def _resolve_embedding_dimension(embeddings: list[list[float]]) -> int:
    """解析并校验向量维度。"""
    # 校验向量列表非空，避免后续写入异常。
    if not embeddings:
        raise AppException(
            "向量生成结果为空",
            code="empty_embedding_result",
            status_code=502,
        )
    first_dimension = len(embeddings[0])
    if first_dimension == 0:
        raise AppException(
            "向量维度不能为空",
            code="invalid_embedding_dimension",
            status_code=502,
        )
    for embedding in embeddings:
        if len(embedding) != first_dimension:
            raise AppException(
                "向量维度不一致，无法写入索引",
                code="inconsistent_embedding_dimension",
                status_code=502,
            )
    return first_dimension


def _run_async(awaitable):
    """在同步服务中执行异步 Provider 调用。"""
    import asyncio

    # 为同步接口创建新的事件循环运行异步任务。
    return asyncio.run(awaitable)
