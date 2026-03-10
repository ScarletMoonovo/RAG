"""文档服务。"""

from app.schemas.document import DocumentItem


def list_documents(knowledge_base_id: int) -> list[DocumentItem]:
    """按知识库返回演示文档列表。"""
    # 定义完整文档演示数据。
    document_items = [
        DocumentItem(
            id=1,
            knowledge_base_id=1,
            title="员工手册（2026 版）",
            parse_status="completed",
            index_status="completed",
            chunk_count=42,
            updated_at="2026-03-10 15:00",
        ),
        DocumentItem(
            id=2,
            knowledge_base_id=1,
            title="采购审批流程说明",
            parse_status="completed",
            index_status="processing",
            chunk_count=18,
            updated_at="2026-03-10 14:30",
        ),
        DocumentItem(
            id=3,
            knowledge_base_id=2,
            title="RAG 系统部署手册",
            parse_status="completed",
            index_status="completed",
            chunk_count=27,
            updated_at="2026-03-10 13:40",
        ),
    ]
    # 按知识库编号过滤演示文档。
    filtered_document_items = [
        document_item for document_item in document_items if document_item.knowledge_base_id == knowledge_base_id
    ]
    return filtered_document_items
