"""知识库服务。"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.models import Document, IndexTask, KnowledgeBase
from app.schemas.knowledge_base import KnowledgeBaseItem, KnowledgeBaseUpsertRequest

# 定义第一阶段演示知识库，用于空库自动补种。
DEMO_KNOWLEDGE_BASE_DEFINITIONS = [
    {
        "id": 1,
        "name": "企业制度知识库",
        "code": "demo_kb_1",
        "description": "用于沉淀制度、流程与常见规范文档。",
        "default_chat_provider": "ollama",
        "default_chat_model": "qwen3:8b",
        "default_embed_provider": "ollama",
        "default_embed_model": "qwen3-embedding:4b",
    },
    {
        "id": 2,
        "name": "技术文档知识库",
        "code": "demo_kb_2",
        "description": "用于沉淀接口文档、架构说明与运维手册。",
        "default_chat_provider": "cloud",
        "default_chat_model": "gpt-4.1-mini",
        "default_embed_provider": "ollama",
        "default_embed_model": "qwen3-embedding:4b",
    },
]


def list_knowledge_bases(session: Session) -> list[KnowledgeBaseItem]:
    """返回知识库列表。"""
    # 在空库场景下补充演示知识库，避免前端页面首次加载为空。
    _ensure_demo_knowledge_bases(session)

    # 构造每个知识库最近一次索引状态子查询，供列表直接展示。
    latest_index_status_subquery = (
        select(IndexTask.status)
        .where(IndexTask.knowledge_base_id == KnowledgeBase.id)
        .order_by(IndexTask.created_at.desc())
        .limit(1)
        .correlate(KnowledgeBase)
        .scalar_subquery()
    )

    # 聚合文档数量与索引状态，避免前端逐个补请求。
    statement = (
        select(
            KnowledgeBase,
            func.count(Document.id).label("document_count"),
            latest_index_status_subquery.label("latest_index_status"),
        )
        .outerjoin(
            Document,
            and_(Document.knowledge_base_id == KnowledgeBase.id, Document.deleted_at.is_(None)),
        )
        .where(KnowledgeBase.deleted_at.is_(None))
        .group_by(KnowledgeBase.id)
        .order_by(KnowledgeBase.updated_at.desc())
    )
    rows = session.execute(statement).all()
    return [
        _build_knowledge_base_item(
            knowledge_base=row[0],
            document_count=int(row[1] or 0),
            latest_index_status=str(row[2] or "pending"),
        )
        for row in rows
    ]


def create_knowledge_base(session: Session, payload: KnowledgeBaseUpsertRequest) -> KnowledgeBaseItem:
    """创建知识库。"""
    # 校验知识库编码是否已被使用，避免违反唯一约束。
    _ensure_code_unique(session, code=payload.code)

    # 创建知识库主记录，默认以激活状态写入。
    knowledge_base = KnowledgeBase(
        name=payload.name.strip(),
        code=payload.code.strip(),
        description=payload.description.strip() or None,
        status="active",
        visibility="private",
        default_chat_provider=payload.default_chat_provider.strip(),
        default_chat_model=payload.default_chat_model.strip(),
        default_embed_provider=payload.default_embed_provider.strip(),
        default_embed_model=payload.default_embed_model.strip(),
        active_index_version=0,
    )
    session.add(knowledge_base)
    session.commit()
    session.refresh(knowledge_base)
    return _build_knowledge_base_item(
        knowledge_base=knowledge_base,
        document_count=0,
        latest_index_status="pending",
    )


def update_knowledge_base(
    session: Session,
    knowledge_base_id: int,
    payload: KnowledgeBaseUpsertRequest,
) -> KnowledgeBaseItem:
    """更新知识库。"""
    # 获取目标知识库，不存在时直接返回业务错误。
    knowledge_base = _get_knowledge_base_or_raise(session, knowledge_base_id=knowledge_base_id)

    # 当编码变更时校验唯一性，避免覆盖其他知识库。
    _ensure_code_unique(session, code=payload.code, exclude_id=knowledge_base.id)

    # 覆盖当前知识库的基础配置，便于前端直接保存表单。
    knowledge_base.name = payload.name.strip()
    knowledge_base.code = payload.code.strip()
    knowledge_base.description = payload.description.strip() or None
    knowledge_base.default_chat_provider = payload.default_chat_provider.strip()
    knowledge_base.default_chat_model = payload.default_chat_model.strip()
    knowledge_base.default_embed_provider = payload.default_embed_provider.strip()
    knowledge_base.default_embed_model = payload.default_embed_model.strip()

    # 提交变更并刷新实体，确保返回值包含最新更新时间。
    session.commit()
    session.refresh(knowledge_base)

    # 统计当前知识库文档数量，供前端列表即时刷新。
    document_count_statement = (
        select(func.count(Document.id))
        .where(Document.knowledge_base_id == knowledge_base.id, Document.deleted_at.is_(None))
    )
    document_count = int(session.execute(document_count_statement).scalar_one() or 0)

    # 查询最近索引状态，避免更新后丢失页面展示信息。
    latest_index_status_statement = (
        select(IndexTask.status)
        .where(IndexTask.knowledge_base_id == knowledge_base.id)
        .order_by(IndexTask.created_at.desc())
        .limit(1)
    )
    latest_index_status = str(session.execute(latest_index_status_statement).scalar_one_or_none() or "pending")

    return _build_knowledge_base_item(
        knowledge_base=knowledge_base,
        document_count=document_count,
        latest_index_status=latest_index_status,
    )


def get_or_seed_knowledge_base(session: Session, knowledge_base_id: int) -> KnowledgeBase:
    """获取知识库，不存在时按演示配置补种子数据。"""
    # 在空库场景下先补充演示知识库，保证第一阶段文档导入可运行。
    _ensure_demo_knowledge_bases(session)
    return _get_knowledge_base_or_raise(session, knowledge_base_id=knowledge_base_id)


def _get_knowledge_base_or_raise(session: Session, knowledge_base_id: int) -> KnowledgeBase:
    """获取知识库实体，不存在时抛出业务异常。"""
    # 按主键读取知识库，过滤软删除记录。
    statement = select(KnowledgeBase).where(KnowledgeBase.id == knowledge_base_id, KnowledgeBase.deleted_at.is_(None))
    knowledge_base = session.execute(statement).scalar_one_or_none()
    if knowledge_base is None:
        raise AppException(
            "知识库不存在",
            code="knowledge_base_not_found",
            status_code=404,
            data={"knowledge_base_id": knowledge_base_id},
        )
    return knowledge_base


def _ensure_demo_knowledge_bases(session: Session) -> None:
    """在空库时补充演示知识库。"""
    # 统计当前未删除知识库数量，仅在空库时写入演示数据。
    count_statement = select(func.count(KnowledgeBase.id)).where(KnowledgeBase.deleted_at.is_(None))
    knowledge_base_count = int(session.execute(count_statement).scalar_one() or 0)
    if knowledge_base_count > 0:
        return

    # 按固定定义写入第一阶段演示知识库，便于前端直接联调。
    for knowledge_base_definition in DEMO_KNOWLEDGE_BASE_DEFINITIONS:
        session.add(
            KnowledgeBase(
                id=knowledge_base_definition["id"],
                name=knowledge_base_definition["name"],
                code=knowledge_base_definition["code"],
                description=knowledge_base_definition["description"],
                status="active",
                visibility="private",
                default_chat_provider=knowledge_base_definition["default_chat_provider"],
                default_chat_model=knowledge_base_definition["default_chat_model"],
                default_embed_provider=knowledge_base_definition["default_embed_provider"],
                default_embed_model=knowledge_base_definition["default_embed_model"],
                active_index_version=0,
            )
        )
    session.commit()


def _ensure_code_unique(session: Session, code: str, exclude_id: int | None = None) -> None:
    """校验知识库编码唯一性。"""
    # 构造编码查询语句，必要时排除当前编辑记录自身。
    statement = select(KnowledgeBase.id).where(KnowledgeBase.code == code.strip(), KnowledgeBase.deleted_at.is_(None))
    if exclude_id is not None:
        statement = statement.where(KnowledgeBase.id != exclude_id)

    # 当存在冲突记录时，返回明确业务错误，便于前端提示。
    duplicated_id = session.execute(statement).scalar_one_or_none()
    if duplicated_id is not None:
        raise AppException(
            "知识库编码已存在",
            code="knowledge_base_code_duplicated",
            status_code=400,
            data={"code": code.strip()},
        )


def _build_knowledge_base_item(
    knowledge_base: KnowledgeBase,
    document_count: int,
    latest_index_status: str,
) -> KnowledgeBaseItem:
    """将知识库实体转换为响应结构。"""
    # 格式化更新时间，便于前端直接展示。
    updated_at_text = _format_datetime(knowledge_base.updated_at)
    return KnowledgeBaseItem(
        id=knowledge_base.id,
        name=knowledge_base.name,
        code=knowledge_base.code,
        description=knowledge_base.description or "",
        status=knowledge_base.status,
        default_chat_provider=knowledge_base.default_chat_provider,
        default_chat_model=knowledge_base.default_chat_model,
        default_embed_provider=knowledge_base.default_embed_provider,
        default_embed_model=knowledge_base.default_embed_model,
        active_index_version=int(knowledge_base.active_index_version or 0),
        document_count=document_count,
        latest_index_status=latest_index_status,
        updated_at=updated_at_text,
    )


def _format_datetime(value: datetime | None) -> str:
    """格式化时间字段。"""
    # 当时间不存在时返回空字符串，避免前端处理空值失败。
    if value is None:
        return ""
    return value.strftime("%Y-%m-%d %H:%M:%S")
