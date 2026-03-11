"""知识库路由。"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.responses import ApiResponse, success_response
from app.db import get_db
from app.schemas.knowledge_base import KnowledgeBaseItem, KnowledgeBaseListResponse, KnowledgeBaseUpsertRequest
from app.services.knowledge_base_service import create_knowledge_base, list_knowledge_bases, update_knowledge_base

# 定义知识库路由对象。
router = APIRouter()


@router.get("", response_model=ApiResponse[KnowledgeBaseListResponse])
def get_knowledge_bases(db: Session = Depends(get_db)) -> ApiResponse[KnowledgeBaseListResponse]:
    """获取知识库列表。"""
    # 读取数据库中的知识库列表，供前端管理页展示。
    knowledge_base_items = list_knowledge_bases(session=db)
    response_payload = KnowledgeBaseListResponse(items=knowledge_base_items)
    return success_response(data=response_payload)


@router.post("", response_model=ApiResponse[KnowledgeBaseItem])
def create_knowledge_base_endpoint(
    payload: KnowledgeBaseUpsertRequest,
    db: Session = Depends(get_db),
) -> ApiResponse[KnowledgeBaseItem]:
    """创建知识库。"""
    # 调用知识库服务创建主记录，并返回统一响应结构。
    knowledge_base_item = create_knowledge_base(session=db, payload=payload)
    return success_response(data=knowledge_base_item, message="知识库创建成功")


@router.put("/{knowledge_base_id}", response_model=ApiResponse[KnowledgeBaseItem])
def update_knowledge_base_endpoint(
    knowledge_base_id: int,
    payload: KnowledgeBaseUpsertRequest,
    db: Session = Depends(get_db),
) -> ApiResponse[KnowledgeBaseItem]:
    """更新知识库。"""
    # 调用知识库服务更新主记录，并返回最新列表项数据。
    knowledge_base_item = update_knowledge_base(
        session=db,
        knowledge_base_id=knowledge_base_id,
        payload=payload,
    )
    return success_response(data=knowledge_base_item, message="知识库更新成功")
