"""文档管理路由。"""

from fastapi import APIRouter, Query

from app.core.responses import ApiResponse, success_response
from app.schemas.document import DocumentListResponse
from app.services.document_service import list_documents

# 定义文档路由对象。
router = APIRouter()


@router.get("", response_model=ApiResponse[DocumentListResponse])
def get_documents(knowledge_base_id: int = Query(default=1)) -> ApiResponse[DocumentListResponse]:
    """按知识库获取文档列表。"""
    # 使用知识库编号过滤当前演示文档数据。
    document_items = list_documents(knowledge_base_id=knowledge_base_id)
    response_payload = DocumentListResponse(items=document_items)
    return success_response(data=response_payload)
