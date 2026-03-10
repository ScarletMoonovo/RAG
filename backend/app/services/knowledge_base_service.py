"""知识库服务。"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.models import KnowledgeBase
from app.schemas.knowledge_base import KnowledgeBaseItem


def list_knowledge_bases() -> list[KnowledgeBaseItem]:
    """返回当前阶段的演示知识库列表。"""
    # 定义演示知识库数据，后续前端管理页会替换为真实数据库查询。
    knowledge_base_items = [
        KnowledgeBaseItem(
            id=1,
            name="企业制度知识库",
            description="用于沉淀制度、流程与常见规范文档。",
            default_chat_provider="ollama",
            default_chat_model="qwen3:8b",
            active_index_version=1,
        ),
        KnowledgeBaseItem(
            id=2,
            name="技术文档知识库",
            description="用于沉淀接口文档、架构说明与运维手册。",
            default_chat_provider="cloud",
            default_chat_model="gpt-4.1-mini",
            active_index_version=2,
        ),
    ]
    return knowledge_base_items


def get_or_seed_knowledge_base(session: Session, knowledge_base_id: int) -> KnowledgeBase:
    """获取知识库，不存在时按演示配置补种子数据。"""
    # 优先从数据库中查找知识库，确保后续写入满足外键约束。
    statement = select(KnowledgeBase).where(KnowledgeBase.id == knowledge_base_id, KnowledgeBase.deleted_at.is_(None))
    knowledge_base = session.execute(statement).scalar_one_or_none()
    if knowledge_base is not None:
        return knowledge_base

    # 从演示知识库定义中查找匹配项，不存在则返回空。
    demo_definition = next(
        (item for item in list_knowledge_bases() if item.id == knowledge_base_id),
        None,
    )
    if demo_definition is None:
        raise AppException(
            "知识库不存在",
            code="knowledge_base_not_found",
            status_code=404,
            data={"knowledge_base_id": knowledge_base_id},
        )

    # 基于演示定义补种知识库主数据，保证后续文档导入可运行。
    knowledge_base = KnowledgeBase(
        id=demo_definition.id,
        name=demo_definition.name,
        code=f"demo_kb_{demo_definition.id}",
        description=demo_definition.description,
        status="active",
        visibility="private",
        default_chat_provider=demo_definition.default_chat_provider,
        default_chat_model=demo_definition.default_chat_model,
        default_embed_provider="ollama",
        default_embed_model="qwen3-embedding:4b",
        active_index_version=None,
    )
    session.add(knowledge_base)
    session.flush()
    return knowledge_base
