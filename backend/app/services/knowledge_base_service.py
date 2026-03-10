"""知识库服务。"""

from app.schemas.knowledge_base import KnowledgeBaseItem


def list_knowledge_bases() -> list[KnowledgeBaseItem]:
    """返回当前阶段的演示知识库列表。"""
    # 定义演示知识库数据，后续会替换为数据库查询结果。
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
