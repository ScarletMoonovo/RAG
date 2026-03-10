"""文档管理路由。"""

from sqlalchemy.orm import Session

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile

from app.core.responses import ApiResponse, success_response
from app.db import get_db
from app.schemas.document import DocumentListResponse, DocumentUploadResponse, IndexTaskItem
from app.services.document_service import list_documents
from app.services.indexing_service import ingest_and_index_document, rebuild_knowledge_base_index
from app.services.ingestion_service import ingest_uploaded_document
from app.services.knowledge_base_service import get_or_seed_knowledge_base

# 定义文档路由对象。
router = APIRouter()


@router.get("", response_model=ApiResponse[DocumentListResponse])
def get_documents(
    knowledge_base_id: int = Query(default=1),
    db: Session = Depends(get_db),
) -> ApiResponse[DocumentListResponse]:
    """按知识库获取文档列表。"""
    # 使用知识库编号查询真实文档数据。
    document_items = list_documents(session=db, knowledge_base_id=knowledge_base_id)
    response_payload = DocumentListResponse(items=document_items)
    return success_response(data=response_payload)


@router.post("/upload", response_model=ApiResponse[DocumentUploadResponse])
def upload_document(
    knowledge_base_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> ApiResponse[DocumentUploadResponse]:
    """上传文档并触发整库重建索引。"""
    # 获取或补种知识库主记录，确保后续写入满足外键约束。
    knowledge_base = get_or_seed_knowledge_base(db, knowledge_base_id=knowledge_base_id)
    # 导入上传文件并创建文档主记录。
    document = _run_async(
        ingest_uploaded_document(
            db,
            knowledge_base_id=knowledge_base.id,
            upload_file=file,
        )
    )
    # 执行整库重建索引，返回文档与任务结果。
    response_payload = ingest_and_index_document(
        db,
        knowledge_base=knowledge_base,
        document=document,
    )
    response_message = "文档上传并完成索引"
    if response_payload.index_task.status != "completed":
        response_message = "文档上传成功，但索引任务失败"
    return success_response(data=response_payload, message=response_message)


@router.post("/{document_id}/reindex", response_model=ApiResponse[IndexTaskItem])
def reindex_document(
    document_id: int,
    db: Session = Depends(get_db),
) -> ApiResponse[IndexTaskItem]:
    """按文档归属知识库触发整库重建索引。"""
    # 查询目标文档，定位其所属知识库。
    from app.models import Document

    document = db.get(Document, document_id)
    if document is None or document.deleted_at is not None:
        from app.core.exceptions import AppException

        raise AppException(
            "文档不存在",
            code="document_not_found",
            status_code=404,
            data={"document_id": document_id},
        )

    # 获取知识库对象并执行整库重建索引。
    knowledge_base = get_or_seed_knowledge_base(db, knowledge_base_id=document.knowledge_base_id)
    index_task = rebuild_knowledge_base_index(
        db,
        knowledge_base=knowledge_base,
        trigger_source="manual_reindex",
        triggered_document_id=document.id,
    )
    response_payload = IndexTaskItem(
        id=index_task.id,
        status=index_task.status,
        index_version=index_task.index_version,
        embedding_provider=index_task.embedding_provider,
        embedding_model=index_task.embedding_model,
        chunk_count=index_task.chunk_count,
        error_message=index_task.error_message,
    )
    response_message = "知识库索引重建完成"
    if index_task.status != "completed":
        response_message = "知识库索引重建失败"
    return success_response(data=response_payload, message=response_message)


def _run_async(awaitable):
    """在同步路由中执行异步任务。"""
    import asyncio

    # 为同步路由创建新的事件循环执行异步导入逻辑。
    return asyncio.run(awaitable)
