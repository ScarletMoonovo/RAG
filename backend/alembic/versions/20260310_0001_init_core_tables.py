"""初始化第一阶段核心表结构。"""

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

# 定义当前迁移版本号。
revision = "20260310_0001"
# 定义上一个迁移版本号。
down_revision = None
# 定义分支标签。
branch_labels = None
# 定义依赖迁移。
depends_on = None


def upgrade() -> None:
    """执行向上迁移。"""
    # 启用 PGVector 扩展，确保向量类型可用。
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    # 创建知识库主表，承载模型配置和当前索引版本。
    op.create_table(
        "knowledge_base",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False, comment="主键"),
        sa.Column("name", sa.String(length=128), nullable=False, comment="知识库名称"),
        sa.Column("code", sa.String(length=64), nullable=False, comment="知识库编码"),
        sa.Column("description", sa.Text(), nullable=True, comment="知识库描述"),
        sa.Column("owner_id", sa.BigInteger(), nullable=True, comment="所有者 ID"),
        sa.Column("status", sa.String(length=32), server_default=sa.text("'active'"), nullable=False, comment="知识库状态"),
        sa.Column("visibility", sa.String(length=32), server_default=sa.text("'private'"), nullable=False, comment="知识库可见性"),
        sa.Column("default_chat_provider", sa.String(length=32), server_default=sa.text("'ollama'"), nullable=False, comment="默认生成模型 Provider"),
        sa.Column("default_chat_model", sa.String(length=128), server_default=sa.text("'qwen3:8b'"), nullable=False, comment="默认生成模型名称"),
        sa.Column("default_embed_provider", sa.String(length=32), server_default=sa.text("'ollama'"), nullable=False, comment="默认向量模型 Provider"),
        sa.Column("default_embed_model", sa.String(length=128), server_default=sa.text("'qwen3-embedding:4b'"), nullable=False, comment="默认向量模型名称"),
        sa.Column("active_index_version", sa.Integer(), nullable=True, comment="生效索引版本"),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False, comment="扩展元数据"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, comment="创建时间"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, comment="更新时间"),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True, comment="逻辑删除时间"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_knowledge_base")),
        sa.UniqueConstraint("code", name=op.f("uq_knowledge_base_code")),
    )
    op.create_index("idx_knowledge_base_owner_id", "knowledge_base", ["owner_id"], unique=False)
    op.create_index("idx_knowledge_base_status", "knowledge_base", ["status"], unique=False)

    # 创建文档主表，承载原始文档与解析状态。
    op.create_table(
        "document",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False, comment="主键"),
        sa.Column("knowledge_base_id", sa.BigInteger(), nullable=False, comment="所属知识库 ID"),
        sa.Column("title", sa.String(length=255), nullable=False, comment="文档标题"),
        sa.Column("source_type", sa.String(length=32), nullable=False, comment="来源类型"),
        sa.Column("source_uri", sa.Text(), nullable=True, comment="来源地址"),
        sa.Column("mime_type", sa.String(length=128), nullable=True, comment="MIME 类型"),
        sa.Column("file_hash", sa.String(length=128), nullable=True, comment="文件哈希"),
        sa.Column("file_size", sa.BigInteger(), nullable=True, comment="文件大小"),
        sa.Column("language", sa.String(length=32), nullable=True, comment="文档语言"),
        sa.Column("parse_status", sa.String(length=32), server_default=sa.text("'pending'"), nullable=False, comment="解析状态"),
        sa.Column("latest_version_no", sa.Integer(), server_default=sa.text("1"), nullable=False, comment="最新版本号"),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False, comment="扩展元数据"),
        sa.Column("created_by", sa.BigInteger(), nullable=True, comment="创建人 ID"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, comment="创建时间"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, comment="更新时间"),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True, comment="逻辑删除时间"),
        sa.ForeignKeyConstraint(["knowledge_base_id"], ["knowledge_base.id"], name=op.f("fk_document_knowledge_base_id_knowledge_base"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_document")),
    )
    op.create_index("idx_document_file_hash", "document", ["file_hash"], unique=False)
    op.create_index("idx_document_knowledge_base_id", "document", ["knowledge_base_id"], unique=False)
    op.create_index("idx_document_parse_status", "document", ["parse_status"], unique=False)

    # 创建索引任务表，记录索引版本与向量模型配置。
    op.create_table(
        "index_task",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False, comment="主键"),
        sa.Column("knowledge_base_id", sa.BigInteger(), nullable=False, comment="所属知识库 ID"),
        sa.Column("document_id", sa.BigInteger(), nullable=True, comment="所属文档 ID"),
        sa.Column("task_type", sa.String(length=32), server_default=sa.text("'full'"), nullable=False, comment="任务类型"),
        sa.Column("status", sa.String(length=32), server_default=sa.text("'pending'"), nullable=False, comment="任务状态"),
        sa.Column("trigger_source", sa.String(length=32), server_default=sa.text("'manual'"), nullable=False, comment="触发来源"),
        sa.Column("embedding_provider", sa.String(length=32), nullable=False, comment="向量模型 Provider"),
        sa.Column("embedding_model", sa.String(length=128), nullable=False, comment="向量模型名称"),
        sa.Column("embedding_dimension", sa.Integer(), nullable=False, comment="向量维度"),
        sa.Column("index_version", sa.Integer(), nullable=False, comment="索引版本"),
        sa.Column("chunk_count", sa.Integer(), server_default=sa.text("0"), nullable=False, comment="切片数量"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True, comment="开始时间"),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True, comment="结束时间"),
        sa.Column("error_message", sa.Text(), nullable=True, comment="错误信息"),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False, comment="扩展元数据"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, comment="创建时间"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, comment="更新时间"),
        sa.ForeignKeyConstraint(["document_id"], ["document.id"], name=op.f("fk_index_task_document_id_document"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["knowledge_base_id"], ["knowledge_base.id"], name=op.f("fk_index_task_knowledge_base_id_knowledge_base"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_index_task")),
        sa.UniqueConstraint("knowledge_base_id", "index_version", name="uq_index_task_kb_version"),
    )
    op.create_index("idx_index_task_document_id", "index_task", ["document_id"], unique=False)
    op.create_index("idx_index_task_status", "index_task", ["status"], unique=False)

    # 创建文档切片表，记录切片内容与索引版本。
    op.create_table(
        "document_chunk",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False, comment="主键"),
        sa.Column("knowledge_base_id", sa.BigInteger(), nullable=False, comment="所属知识库 ID"),
        sa.Column("document_id", sa.BigInteger(), nullable=False, comment="所属文档 ID"),
        sa.Column("index_version", sa.Integer(), nullable=False, comment="索引版本"),
        sa.Column("chunk_no", sa.Integer(), nullable=False, comment="切片序号"),
        sa.Column("chunk_type", sa.String(length=32), server_default=sa.text("'text'"), nullable=False, comment="切片类型"),
        sa.Column("title", sa.String(length=255), nullable=True, comment="小节标题"),
        sa.Column("page_no", sa.Integer(), nullable=True, comment="页码"),
        sa.Column("token_count", sa.Integer(), nullable=True, comment="Token 数量"),
        sa.Column("char_count", sa.Integer(), nullable=True, comment="字符数量"),
        sa.Column("content", sa.Text(), nullable=False, comment="切片正文"),
        sa.Column("content_preview", sa.String(length=500), nullable=True, comment="切片预览"),
        sa.Column("start_offset", sa.Integer(), nullable=True, comment="起始偏移"),
        sa.Column("end_offset", sa.Integer(), nullable=True, comment="结束偏移"),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False, comment="扩展元数据"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, comment="创建时间"),
        sa.ForeignKeyConstraint(["document_id"], ["document.id"], name=op.f("fk_document_chunk_document_id_document"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["knowledge_base_id"], ["knowledge_base.id"], name=op.f("fk_document_chunk_knowledge_base_id_knowledge_base"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_document_chunk")),
        sa.UniqueConstraint("document_id", "index_version", "chunk_no", name="uq_document_chunk_version_no"),
    )
    op.create_index("idx_document_chunk_document_id", "document_chunk", ["document_id"], unique=False)
    op.create_index("idx_document_chunk_index_version", "document_chunk", ["index_version"], unique=False)
    op.create_index("idx_document_chunk_knowledge_base_id", "document_chunk", ["knowledge_base_id"], unique=False)

    # 创建向量表，保存切片向量与模型信息。
    op.create_table(
        "chunk_embedding",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False, comment="主键"),
        sa.Column("knowledge_base_id", sa.BigInteger(), nullable=False, comment="所属知识库 ID"),
        sa.Column("document_chunk_id", sa.BigInteger(), nullable=False, comment="所属切片 ID"),
        sa.Column("index_task_id", sa.BigInteger(), nullable=False, comment="索引任务 ID"),
        sa.Column("embedding_provider", sa.String(length=32), nullable=False, comment="向量模型 Provider"),
        sa.Column("embedding_model", sa.String(length=128), nullable=False, comment="向量模型名称"),
        sa.Column("embedding_dimension", sa.Integer(), nullable=False, comment="向量维度"),
        sa.Column("embedding", Vector(), nullable=False, comment="向量数据"),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False, comment="扩展元数据"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, comment="创建时间"),
        sa.ForeignKeyConstraint(["document_chunk_id"], ["document_chunk.id"], name=op.f("fk_chunk_embedding_document_chunk_id_document_chunk"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["index_task_id"], ["index_task.id"], name=op.f("fk_chunk_embedding_index_task_id_index_task"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["knowledge_base_id"], ["knowledge_base.id"], name=op.f("fk_chunk_embedding_knowledge_base_id_knowledge_base"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_chunk_embedding")),
        sa.UniqueConstraint("document_chunk_id", "index_task_id", name="uq_chunk_embedding_chunk_task"),
    )
    op.create_index("idx_chunk_embedding_index_task_id", "chunk_embedding", ["index_task_id"], unique=False)
    op.create_index("idx_chunk_embedding_knowledge_base_id", "chunk_embedding", ["knowledge_base_id"], unique=False)

    # 创建会话表，支撑知识库问答记录。
    op.create_table(
        "chat_session",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False, comment="主键"),
        sa.Column("knowledge_base_id", sa.BigInteger(), nullable=False, comment="所属知识库 ID"),
        sa.Column("title", sa.String(length=255), nullable=False, comment="会话标题"),
        sa.Column("status", sa.String(length=32), server_default=sa.text("'active'"), nullable=False, comment="会话状态"),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False, comment="扩展元数据"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, comment="创建时间"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, comment="更新时间"),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True, comment="逻辑删除时间"),
        sa.ForeignKeyConstraint(["knowledge_base_id"], ["knowledge_base.id"], name=op.f("fk_chat_session_knowledge_base_id_knowledge_base"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_chat_session")),
    )
    op.create_index("idx_chat_session_knowledge_base_id", "chat_session", ["knowledge_base_id"], unique=False)
    op.create_index("idx_chat_session_status", "chat_session", ["status"], unique=False)

    # 创建消息表，记录提问、回答与模型信息。
    op.create_table(
        "chat_message",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False, comment="主键"),
        sa.Column("chat_session_id", sa.BigInteger(), nullable=False, comment="所属会话 ID"),
        sa.Column("knowledge_base_id", sa.BigInteger(), nullable=False, comment="所属知识库 ID"),
        sa.Column("role", sa.String(length=32), nullable=False, comment="消息角色"),
        sa.Column("content", sa.Text(), nullable=False, comment="消息正文"),
        sa.Column("provider", sa.String(length=32), nullable=True, comment="模型 Provider"),
        sa.Column("model_name", sa.String(length=128), nullable=True, comment="模型名称"),
        sa.Column("prompt_version", sa.String(length=64), nullable=True, comment="Prompt 版本"),
        sa.Column("answer_status", sa.String(length=32), nullable=True, comment="回答状态"),
        sa.Column("latency_ms", sa.Integer(), nullable=True, comment="耗时毫秒数"),
        sa.Column("error_message", sa.Text(), nullable=True, comment="错误信息"),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False, comment="扩展元数据"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, comment="创建时间"),
        sa.ForeignKeyConstraint(["chat_session_id"], ["chat_session.id"], name=op.f("fk_chat_message_chat_session_id_chat_session"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["knowledge_base_id"], ["knowledge_base.id"], name=op.f("fk_chat_message_knowledge_base_id_knowledge_base"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_chat_message")),
    )
    op.create_index("idx_chat_message_chat_session_id", "chat_message", ["chat_session_id"], unique=False)
    op.create_index("idx_chat_message_knowledge_base_id", "chat_message", ["knowledge_base_id"], unique=False)
    op.create_index("idx_chat_message_role", "chat_message", ["role"], unique=False)

    # 创建检索记录表，保存一次检索的输入和结果摘要。
    op.create_table(
        "retrieval_record",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False, comment="主键"),
        sa.Column("chat_message_id", sa.BigInteger(), nullable=False, comment="用户消息 ID"),
        sa.Column("knowledge_base_id", sa.BigInteger(), nullable=False, comment="所属知识库 ID"),
        sa.Column("retrieval_query", sa.Text(), nullable=False, comment="检索查询"),
        sa.Column("retrieval_mode", sa.String(length=32), server_default=sa.text("'similarity'"), nullable=False, comment="检索模式"),
        sa.Column("top_k", sa.Integer(), server_default=sa.text("4"), nullable=False, comment="TopK 数量"),
        sa.Column("provider", sa.String(length=32), nullable=True, comment="检索 Provider"),
        sa.Column("model_name", sa.String(length=128), nullable=True, comment="检索模型名称"),
        sa.Column("retrieved_chunk_count", sa.Integer(), server_default=sa.text("0"), nullable=False, comment="命中切片数量"),
        sa.Column("latency_ms", sa.Integer(), nullable=True, comment="耗时毫秒数"),
        sa.Column("error_message", sa.Text(), nullable=True, comment="错误信息"),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False, comment="扩展元数据"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, comment="创建时间"),
        sa.ForeignKeyConstraint(["chat_message_id"], ["chat_message.id"], name=op.f("fk_retrieval_record_chat_message_id_chat_message"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["knowledge_base_id"], ["knowledge_base.id"], name=op.f("fk_retrieval_record_knowledge_base_id_knowledge_base"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_retrieval_record")),
    )
    op.create_index("idx_retrieval_record_chat_message_id", "retrieval_record", ["chat_message_id"], unique=False)
    op.create_index("idx_retrieval_record_knowledge_base_id", "retrieval_record", ["knowledge_base_id"], unique=False)

    # 创建引用来源表，保存回答引用的文档与切片。
    op.create_table(
        "answer_source",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False, comment="主键"),
        sa.Column("chat_message_id", sa.BigInteger(), nullable=False, comment="回答消息 ID"),
        sa.Column("retrieval_record_id", sa.BigInteger(), nullable=True, comment="检索记录 ID"),
        sa.Column("document_id", sa.BigInteger(), nullable=True, comment="来源文档 ID"),
        sa.Column("document_chunk_id", sa.BigInteger(), nullable=True, comment="来源切片 ID"),
        sa.Column("source_order", sa.Integer(), nullable=False, comment="来源排序"),
        sa.Column("source_label", sa.String(length=255), nullable=True, comment="来源标签"),
        sa.Column("snippet", sa.Text(), nullable=True, comment="引用片段"),
        sa.Column("score", sa.Float(), nullable=True, comment="检索分数"),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False, comment="扩展元数据"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, comment="创建时间"),
        sa.ForeignKeyConstraint(["chat_message_id"], ["chat_message.id"], name=op.f("fk_answer_source_chat_message_id_chat_message"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["document_chunk_id"], ["document_chunk.id"], name=op.f("fk_answer_source_document_chunk_id_document_chunk"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["document_id"], ["document.id"], name=op.f("fk_answer_source_document_id_document"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["retrieval_record_id"], ["retrieval_record.id"], name=op.f("fk_answer_source_retrieval_record_id_retrieval_record"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_answer_source")),
        sa.UniqueConstraint("chat_message_id", "source_order", name="uq_answer_source_message_order"),
    )
    op.create_index("idx_answer_source_document_chunk_id", "answer_source", ["document_chunk_id"], unique=False)
    op.create_index("idx_answer_source_document_id", "answer_source", ["document_id"], unique=False)


def downgrade() -> None:
    """执行向下迁移。"""
    # 按依赖逆序删除索引和表，确保回滚安全。
    op.drop_index("idx_answer_source_document_id", table_name="answer_source")
    op.drop_index("idx_answer_source_document_chunk_id", table_name="answer_source")
    op.drop_table("answer_source")

    op.drop_index("idx_retrieval_record_knowledge_base_id", table_name="retrieval_record")
    op.drop_index("idx_retrieval_record_chat_message_id", table_name="retrieval_record")
    op.drop_table("retrieval_record")

    op.drop_index("idx_chat_message_role", table_name="chat_message")
    op.drop_index("idx_chat_message_knowledge_base_id", table_name="chat_message")
    op.drop_index("idx_chat_message_chat_session_id", table_name="chat_message")
    op.drop_table("chat_message")

    op.drop_index("idx_chat_session_status", table_name="chat_session")
    op.drop_index("idx_chat_session_knowledge_base_id", table_name="chat_session")
    op.drop_table("chat_session")

    op.drop_index("idx_chunk_embedding_knowledge_base_id", table_name="chunk_embedding")
    op.drop_index("idx_chunk_embedding_index_task_id", table_name="chunk_embedding")
    op.drop_table("chunk_embedding")

    op.drop_index("idx_document_chunk_knowledge_base_id", table_name="document_chunk")
    op.drop_index("idx_document_chunk_index_version", table_name="document_chunk")
    op.drop_index("idx_document_chunk_document_id", table_name="document_chunk")
    op.drop_table("document_chunk")

    op.drop_index("idx_index_task_status", table_name="index_task")
    op.drop_index("idx_index_task_document_id", table_name="index_task")
    op.drop_table("index_task")

    op.drop_index("idx_document_parse_status", table_name="document")
    op.drop_index("idx_document_knowledge_base_id", table_name="document")
    op.drop_index("idx_document_file_hash", table_name="document")
    op.drop_table("document")

    op.drop_index("idx_knowledge_base_status", table_name="knowledge_base")
    op.drop_index("idx_knowledge_base_owner_id", table_name="knowledge_base")
    op.drop_table("knowledge_base")
