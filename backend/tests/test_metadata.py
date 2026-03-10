"""数据库元数据测试。"""

from app.models import Base


def test_core_tables_registered() -> None:
    """验证第一阶段核心表都已注册到 SQLAlchemy 元数据。"""
    # 定义第一阶段必须具备的核心表集合。
    expected_table_names = {
        "answer_source",
        "chat_message",
        "chat_session",
        "chunk_embedding",
        "document",
        "document_chunk",
        "index_task",
        "knowledge_base",
        "retrieval_record",
    }

    # 读取当前元数据中的表名集合。
    metadata_table_names = set(Base.metadata.tables.keys())

    # 断言元数据中已经包含全部核心表。
    assert expected_table_names.issubset(metadata_table_names)
