"""知识库路由。"""

from fastapi import APIRouter

from app.core.responses import ApiResponse, success_response
from app.schemas.knowledge_base import KnowledgeBaseListResponse
from app.services.knowledge_base_service import list_knowledge_bases

# 定义知识库路由对象。
router = APIRouter()


@router.get("", response_model=ApiResponse[KnowledgeBaseListResponse])
def get_knowledge_bases() -> ApiResponse[KnowledgeBaseListResponse]:
    """获取知识库列表。"""
    # 读取当前阶段的演示知识库数据。
    knowledge_base_items = list_knowledge_bases()
    response_payload = KnowledgeBaseListResponse(items=knowledge_base_items)
    return success_response(data=response_payload)
