"""执行第一阶段验证项。"""

from __future__ import annotations

import json
import logging
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import text

# 将 backend 根目录加入导入路径，确保脚本可直接导入 app 包。
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import app
from app.core.config import settings
from app.db.session import SessionLocal, check_database_connection, engine
from app.models import AnswerSource, ChatMessage, ChatSession, ChunkEmbedding, Document, DocumentChunk, IndexTask, KnowledgeBase, RetrievalRecord

# 降低 SQLAlchemy 引擎日志级别，避免验证输出过于冗长。
logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
# 关闭引擎 SQL echo，避免 APP_DEBUG 打开时刷屏。
engine.echo = False


@dataclass
class ValidationResult:
    """定义单项验证结果。"""

    # 定义验证项名称。
    name: str
    # 定义验证状态。
    status: str
    # 定义验证详情。
    detail: str


class FakeEmbeddingProvider:
    """模拟向量模型 Provider。"""

    async def embed_documents(self, texts: list[str], model_name: str) -> list[list[float]]:
        """批量生成固定维度向量。"""
        # 为每段文本构造稳定向量，便于真实 PGVector 检索测试。
        return [self._embed_text(text_value) for text_value in texts]

    async def embed_query(self, text: str, model_name: str) -> list[float]:
        """生成单条查询向量。"""
        # 复用统一向量生成逻辑，保证查询向量与文档向量在同一空间。
        return self._embed_text(text)

    def _embed_text(self, text_value: str) -> list[float]:
        """根据关键词生成稳定向量。"""
        # 统一小写文本，提升关键词命中稳定性。
        normalized_text = text_value.lower()
        return [
            float(normalized_text.count("请假")),
            float(normalized_text.count("审批")),
            float(normalized_text.count("入职")),
            float(len(normalized_text) % 97),
        ]


class FakeChatProvider:
    """模拟生成模型 Provider。"""

    async def generate_text(self, prompt: str, model_name: str) -> str:
        """生成固定格式回答。"""
        # 直接返回可断言的固定回答，避免依赖外部模型输出。
        return "基于知识库的回答：试用期员工请假需要直属上级与人力资源共同审批。"


def main() -> int:
    """执行第一阶段验证流程。"""
    # 初始化结果列表，按顺序记录每项验证结论。
    validation_results: list[ValidationResult] = []
    # 记录本次创建的测试知识库编号，便于结束后清理。
    created_knowledge_base_id: int | None = None

    # 执行数据库连通性验证。
    validation_results.append(run_database_connection_check())
    # 执行迁移版本验证。
    validation_results.append(run_migration_version_check())
    # 执行 Provider 连通性与配置验证。
    validation_results.extend(run_provider_checks())

    # 当数据库基础检查失败时，不继续执行后续接口冒烟。
    if any(result.name in {"数据库连接", "迁移版本"} and result.status == "fail" for result in validation_results):
        print_summary(validation_results)
        return 1

    try:
        # 执行真实接口冒烟验证，并记录创建的知识库编号用于清理。
        smoke_results, created_knowledge_base_id = run_api_smoke_checks()
        validation_results.extend(smoke_results)
    finally:
        # 无论接口冒烟是否成功，都尽量清理测试数据。
        if created_knowledge_base_id is not None:
            cleanup_validation_data(created_knowledge_base_id=created_knowledge_base_id)

    # 打印最终验证摘要，便于直接查看结果。
    print_summary(validation_results)

    # 仅当核心验证项失败时返回非零状态码。
    if any(result.status == "fail" for result in validation_results if result.name not in {"Ollama 连通性", "云 API 连通性"}):
        return 1
    return 0


def run_database_connection_check() -> ValidationResult:
    """执行数据库连接验证。"""
    # 调用现有数据库探活入口，避免重复造连接逻辑。
    is_connected, message = check_database_connection()
    return ValidationResult(
        name="数据库连接",
        status="pass" if is_connected else "fail",
        detail=message,
    )


def run_migration_version_check() -> ValidationResult:
    """执行迁移版本验证。"""
    # 创建数据库会话，读取当前 Alembic 版本号。
    session = SessionLocal()
    try:
        current_version = session.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        expected_version = "20260310_0001"
        if current_version != expected_version:
            return ValidationResult(
                name="迁移版本",
                status="fail",
                detail=f"当前版本为 {current_version}，期望版本为 {expected_version}",
            )
        return ValidationResult(
            name="迁移版本",
            status="pass",
            detail=f"当前版本为 {current_version}",
        )
    finally:
        # 关闭数据库会话，避免连接泄漏。
        session.close()


def run_provider_checks() -> list[ValidationResult]:
    """执行 Provider 检查。"""
    # 初始化 Provider 检查结果列表。
    validation_results: list[ValidationResult] = []

    # 先检查 Ollama 服务是否可达。
    try:
        with httpx.Client(timeout=5.0, trust_env=False) as client:
            ollama_response = client.get(f"{settings.ollama_base_url.rstrip('/')}/api/tags")
        if ollama_response.status_code == 200:
            response_payload = ollama_response.json()
            models = [model_item.get("name") for model_item in response_payload.get("models", [])]
            validation_results.append(
                ValidationResult(
                    name="Ollama 连通性",
                    status="pass",
                    detail=f"服务可达，当前模型列表: {', '.join(models) if models else '空'}",
                )
            )
        else:
            validation_results.append(
                ValidationResult(
                    name="Ollama 连通性",
                    status="warn",
                    detail=f"服务返回状态码 {ollama_response.status_code}",
                )
            )
    except Exception as exc:  # noqa: BLE001
        validation_results.append(
            ValidationResult(
                name="Ollama 连通性",
                status="warn",
                detail=f"服务不可用: {exc}",
            )
        )

    # 再检查云 API 是否已配置。
    if not settings.cloud_api_base_url.strip() or not settings.cloud_api_key.strip():
        validation_results.append(
            ValidationResult(
                name="云 API 连通性",
                status="skip",
                detail="当前未配置 CLOUD_API_BASE_URL 或 CLOUD_API_KEY，跳过真实连通性验证",
            )
        )
    else:
        validation_results.append(
            ValidationResult(
                name="云 API 连通性",
                status="pass",
                detail="已检测到云 API 基础配置，可继续执行真实联调",
            )
        )
    return validation_results


def run_api_smoke_checks() -> tuple[list[ValidationResult], int]:
    """执行接口冒烟验证。"""
    # 初始化结果列表。
    validation_results: list[ValidationResult] = []
    # 生成唯一知识库编码，避免污染已有数据。
    unique_suffix = uuid.uuid4().hex[:8]
    knowledge_base_code = f"phase1_validation_{unique_suffix}"
    # 保存创建后的知识库编号。
    created_knowledge_base_id: int | None = None
    # 构造固定的测试文档内容。
    document_content = (
        "试用期员工请假需要先提交请假申请，"
        "再由直属上级和人力资源共同审批，"
        "审批完成后方可生效。"
    )

    # 创建测试客户端，用于直接调用 FastAPI 应用。
    client = TestClient(app)
    # 构造模拟 Provider 对象，避免依赖外部模型服务。
    fake_embedding_provider = FakeEmbeddingProvider()
    fake_chat_provider = FakeChatProvider()

    with (
        patch("app.services.indexing_service.get_embedding_provider", return_value=fake_embedding_provider),
        patch("app.services.retrieval_service.get_embedding_provider", return_value=fake_embedding_provider),
        patch("app.services.chat_service.get_chat_provider", return_value=fake_chat_provider),
    ):
        # 创建验证用知识库。
        create_response = client.post(
            "/api/v1/knowledge-bases",
            json={
                "name": "第一阶段验证知识库",
                "code": knowledge_base_code,
                "description": "用于执行第一阶段自动验证。",
                "default_chat_provider": "ollama",
                "default_chat_model": "qwen3:8b",
                "default_embed_provider": "ollama",
                "default_embed_model": "qwen3-embedding:4b",
            },
        )
        if create_response.status_code != 200:
            raise RuntimeError(f"知识库创建失败: {create_response.text}")
        created_knowledge_base_id = int(create_response.json()["data"]["id"])
        validation_results.append(
            ValidationResult(
                name="知识库创建",
                status="pass",
                detail=f"知识库创建成功，编号为 {created_knowledge_base_id}",
            )
        )

        # 上传文本文件并触发索引重建。
        upload_response = client.post(
            "/api/v1/documents/upload",
            data={"knowledge_base_id": str(created_knowledge_base_id)},
            files={"file": ("validation.txt", document_content.encode("utf-8"), "text/plain")},
        )
        if upload_response.status_code != 200:
            raise RuntimeError(f"文档上传失败: {upload_response.text}")
        upload_payload = upload_response.json()["data"]
        document_id = int(upload_payload["document"]["id"])
        validation_results.append(
            ValidationResult(
                name="索引链路冒烟",
                status="pass",
                detail=f"文档上传成功，索引状态为 {upload_payload['index_task']['status']}",
            )
        )

        # 执行非流式问答，验证标准 RAG 主链路。
        query_response = client.post(
            "/api/v1/chat/query",
            json={
                "knowledge_base_id": created_knowledge_base_id,
                "question": "试用期员工请假需要哪些审批？",
                "provider": "ollama",
                "top_k": 4,
            },
        )
        if query_response.status_code != 200:
            raise RuntimeError(f"非流式问答失败: {query_response.text}")
        query_payload = query_response.json()["data"]
        validation_results.append(
            ValidationResult(
                name="问答链路冒烟",
                status="pass",
                detail=f"回答状态为 {query_payload['stage_status']}，命中切片数为 {query_payload['retrieved_count']}",
            )
        )

        # 执行流式问答，验证 SSE 事件输出。
        with client.stream(
            "POST",
            "/api/v1/chat/query-stream",
            json={
                "knowledge_base_id": created_knowledge_base_id,
                "question": "试用期员工请假需要哪些审批？",
                "provider": "ollama",
                "top_k": 4,
            },
        ) as stream_response:
            if stream_response.status_code != 200:
                raise RuntimeError(f"流式问答失败: {stream_response.text}")
            stream_text = "".join(stream_response.iter_text())
        if "event: status" not in stream_text or "event: completed" not in stream_text:
            raise RuntimeError(f"流式问答未返回完整 SSE 事件: {stream_text}")
        validation_results.append(
            ValidationResult(
                name="流式问答联调",
                status="pass",
                detail="已收到 status 和 completed 事件",
            )
        )

        # 验证向量模型切换会提示需要重建索引。
        runtime_response = client.get(
            "/api/v1/models/runtime",
            params={
                "current_embedding_provider_name": "ollama",
                "current_embedding_model_name": "qwen3-embedding:4b",
                "embedding_provider_name": "ollama",
                "embedding_model_name": "qwen3-embedding:8b",
            },
        )
        if runtime_response.status_code != 200:
            raise RuntimeError(f"模型运行时接口失败: {runtime_response.text}")
        if runtime_response.json()["data"]["embedding_switch_requires_reindex"] is not True:
            raise RuntimeError("向量模型切换未正确提示重建索引")
        validation_results.append(
            ValidationResult(
                name="Embedding 切换重建提示",
                status="pass",
                detail="向量模型切换时已返回 requires_reindex=True",
            )
        )

        # 查询链路追踪数据，验证最小可观测能力已经落库。
        trace_counts = get_trace_counts(knowledge_base_id=created_knowledge_base_id)
        validation_results.append(
            ValidationResult(
                name="可观测链路落库",
                status="pass" if trace_counts["chat_message_count"] >= 2 and trace_counts["retrieval_record_count"] >= 1 else "fail",
                detail=json.dumps(trace_counts, ensure_ascii=False),
            )
        )

        # 验证切换到云 Provider 的请求路径仍可执行，覆盖 Ollama 不可用时的切换路径。
        cloud_query_response = client.post(
            "/api/v1/chat/query",
            json={
                "knowledge_base_id": created_knowledge_base_id,
                "question": "试用期员工请假需要哪些审批？",
                "provider": "cloud",
                "model_name": "mock-cloud-model",
                "top_k": 4,
            },
        )
        if cloud_query_response.status_code != 200:
            raise RuntimeError(f"云 Provider 切换验证失败: {cloud_query_response.text}")
        validation_results.append(
            ValidationResult(
                name="Provider 切换路径",
                status="pass",
                detail="在模拟 Provider 下，云端请求路径可正常执行",
            )
        )

    if created_knowledge_base_id is None:
        raise RuntimeError("验证流程未成功创建测试知识库")
    return validation_results, created_knowledge_base_id


def get_trace_counts(*, knowledge_base_id: int) -> dict[str, int]:
    """统计验证知识库的链路追踪记录数量。"""
    # 创建数据库会话，用于统计各类追踪记录数量。
    session = SessionLocal()
    try:
        return {
            "chat_session_count": session.query(ChatSession).filter(ChatSession.knowledge_base_id == knowledge_base_id).count(),
            "chat_message_count": session.query(ChatMessage).filter(ChatMessage.knowledge_base_id == knowledge_base_id).count(),
            "retrieval_record_count": session.query(RetrievalRecord).filter(RetrievalRecord.knowledge_base_id == knowledge_base_id).count(),
            "answer_source_count": (
                session.query(AnswerSource)
                .join(ChatMessage, ChatMessage.id == AnswerSource.chat_message_id)
                .filter(ChatMessage.knowledge_base_id == knowledge_base_id)
                .count()
            ),
        }
    finally:
        # 关闭数据库会话，避免连接泄漏。
        session.close()


def cleanup_validation_data(*, created_knowledge_base_id: int) -> None:
    """清理验证阶段创建的数据。"""
    # 创建数据库会话，用于删除测试知识库及其相关数据。
    session = SessionLocal()
    # 保存待删除的文件路径列表。
    source_paths: list[Path] = []
    try:
        # 先查询所有测试文档源路径，便于稍后删除本地文件。
        documents = session.query(Document).filter(Document.knowledge_base_id == created_knowledge_base_id).all()
        for document in documents:
            if document.source_uri:
                source_paths.append(Path(document.source_uri))

        # 按依赖顺序删除回答来源和检索记录。
        message_ids = [message_id for (message_id,) in session.query(ChatMessage.id).filter(ChatMessage.knowledge_base_id == created_knowledge_base_id).all()]
        if message_ids:
            session.query(AnswerSource).filter(AnswerSource.chat_message_id.in_(message_ids)).delete(synchronize_session=False)
            session.query(RetrievalRecord).filter(RetrievalRecord.chat_message_id.in_(message_ids)).delete(synchronize_session=False)

        # 删除向量、切片、任务和文档记录。
        chunk_ids = [chunk_id for (chunk_id,) in session.query(DocumentChunk.id).filter(DocumentChunk.knowledge_base_id == created_knowledge_base_id).all()]
        if chunk_ids:
            session.query(ChunkEmbedding).filter(ChunkEmbedding.document_chunk_id.in_(chunk_ids)).delete(synchronize_session=False)
        session.query(DocumentChunk).filter(DocumentChunk.knowledge_base_id == created_knowledge_base_id).delete(synchronize_session=False)
        session.query(IndexTask).filter(IndexTask.knowledge_base_id == created_knowledge_base_id).delete(synchronize_session=False)
        session.query(Document).filter(Document.knowledge_base_id == created_knowledge_base_id).delete(synchronize_session=False)

        # 删除消息、会话和知识库主记录。
        session.query(ChatMessage).filter(ChatMessage.knowledge_base_id == created_knowledge_base_id).delete(synchronize_session=False)
        session.query(ChatSession).filter(ChatSession.knowledge_base_id == created_knowledge_base_id).delete(synchronize_session=False)
        session.query(KnowledgeBase).filter(KnowledgeBase.id == created_knowledge_base_id).delete(synchronize_session=False)
        session.commit()
    finally:
        # 关闭数据库会话。
        session.close()

    # 在数据库清理完成后再删除本地上传文件。
    for source_path in source_paths:
        if source_path.exists():
            source_path.unlink()
        parent_directory = source_path.parent
        if parent_directory.exists() and not any(parent_directory.iterdir()):
            parent_directory.rmdir()


def print_summary(validation_results: list[ValidationResult]) -> None:
    """打印验证摘要。"""
    # 输出总标题，便于快速定位脚本结果。
    print("第一阶段验证结果摘要")
    for validation_result in validation_results:
        # 逐条输出验证项结果，保持终端结果可读。
        print(f"- [{validation_result.status.upper()}] {validation_result.name}: {validation_result.detail}")


if __name__ == "__main__":
    raise SystemExit(main())
