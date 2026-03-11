"""接口基础契约测试。"""

from collections.abc import AsyncGenerator

from fastapi.testclient import TestClient

from app.db import get_db
from app.main import app
from app.schemas.chat import AnswerSourceItem, ChatResponse
from app.schemas.knowledge_base import KnowledgeBaseItem


def test_validation_error_response() -> None:
    """验证请求参数校验失败时返回统一错误结构。"""
    # 创建测试客户端，用于触发接口校验逻辑。
    client = TestClient(app)
    # 构造缺少 question 的错误请求体。
    response = client.post("/api/v1/chat/query", json={"knowledge_base_id": 1, "provider": "ollama"})
    # 断言响应状态码符合校验失败预期。
    assert response.status_code == 422
    # 读取统一错误响应体。
    response_payload = response.json()
    # 断言错误码和消息符合统一约定。
    assert response_payload["code"] == "validation_error"
    assert response_payload["message"] == "请求参数校验失败"
    # 断言错误详情字段存在。
    assert "errors" in response_payload["data"]


def test_business_exception_response() -> None:
    """验证业务异常会返回统一错误结构。"""
    # 创建测试客户端，用于触发业务异常处理器。
    client = TestClient(app)
    # 构造未知 Provider 请求，验证业务错误处理。
    response = client.post(
        "/api/v1/chat/query",
        json={
            "knowledge_base_id": 1,
            "question": "请总结请假流程",
            "provider": "unsupported-provider",
        },
    )
    # 断言业务异常返回 400 状态码。
    assert response.status_code == 400
    # 读取错误响应体。
    response_payload = response.json()
    # 断言错误码与错误数据符合预期。
    assert response_payload["code"] == "unsupported_chat_provider"
    assert response_payload["data"]["provider"] == "unsupported-provider"


def test_query_chat_contract(monkeypatch) -> None:
    """验证问答接口返回统一结构。"""
    # 构造模拟问答结果，避免依赖真实数据库和模型服务。
    async def fake_run_rag_query(payload):  # noqa: ANN001
        return ChatResponse(
            answer=f"模拟回答：{payload.question}",
            stage_status="completed",
            provider="ollama",
            model_name="qwen3:8b",
            retrieved_count=1,
            sources=[
                AnswerSourceItem(
                    document_title="模拟文档",
                    page_no=1,
                    snippet="模拟片段",
                )
            ],
        )

    # 替换路由层引用的问答执行函数。
    monkeypatch.setattr("app.api.routes.chat.run_rag_query", fake_run_rag_query)

    client = TestClient(app)
    response = client.post(
        "/api/v1/chat/query",
        json={
            "knowledge_base_id": 1,
            "question": "请总结请假流程",
            "provider": "ollama",
        },
    )
    assert response.status_code == 200
    response_payload = response.json()
    assert response_payload["code"] == "success"
    assert response_payload["data"]["retrieved_count"] == 1
    assert response_payload["data"]["sources"][0]["document_title"] == "模拟文档"


def test_streaming_chat_response_contract(monkeypatch) -> None:
    """验证流式问答接口返回基础 SSE 契约。"""
    async def fake_stream_rag_answer(payload) -> AsyncGenerator[str, None]:  # noqa: ANN001
        del payload
        yield "event: status\ndata: {\"stage\":\"retrieving\"}\n\n"
        yield "event: completed\ndata: {\"stage\":\"completed\"}\n\n"

    # 替换路由层引用的流式执行函数，隔离外部依赖。
    monkeypatch.setattr("app.api.routes.chat.stream_rag_answer", fake_stream_rag_answer)

    # 创建测试客户端，用于消费流式接口。
    client = TestClient(app)
    # 使用流式上下文请求 SSE 接口。
    with client.stream(
        "POST",
        "/api/v1/chat/query-stream",
        json={
            "knowledge_base_id": 1,
            "question": "请总结请假流程",
            "provider": "ollama",
        },
    ) as response:
        # 断言流式接口返回成功状态码。
        assert response.status_code == 200
        # 断言流式响应类型为 SSE。
        assert response.headers["content-type"].startswith("text/event-stream")
        # 读取前若干事件文本，验证状态事件已输出。
        stream_text = "".join(response.iter_text())
    # 断言流式返回包含阶段事件和完成事件。
    assert "event: status" in stream_text
    assert "event: completed" in stream_text


def test_model_runtime_endpoint() -> None:
    """验证模型运行时接口返回统一结构。"""
    # 创建测试客户端，用于请求模型运行时接口。
    client = TestClient(app)
    # 调用模型运行时接口，验证默认配置解析。
    response = client.get("/api/v1/models/runtime")
    # 断言接口返回成功状态码。
    assert response.status_code == 200
    # 读取统一响应体。
    response_payload = response.json()
    # 断言默认生成和向量模型符合项目约定。
    assert response_payload["data"]["chat_runtime"]["provider_name"] == "ollama"
    assert response_payload["data"]["chat_runtime"]["model_name"] == "qwen3:8b"
    assert response_payload["data"]["embedding_runtime"]["model_name"] == "qwen3-embedding:4b"


def test_model_runtime_endpoint_reindex_hint() -> None:
    """验证模型运行时接口会给出重建索引提示。"""
    # 创建测试客户端，用于请求模型运行时接口。
    client = TestClient(app)
    # 构造目标向量模型不同于当前索引配置的请求。
    response = client.get(
        "/api/v1/models/runtime",
        params={
            "current_embedding_provider_name": "ollama",
            "current_embedding_model_name": "qwen3-embedding:4b",
            "embedding_provider_name": "ollama",
            "embedding_model_name": "qwen3-embedding:8b",
        },
    )
    # 断言接口返回成功状态码。
    assert response.status_code == 200
    # 断言响应体中明确提示需要重建索引。
    assert response.json()["data"]["embedding_switch_requires_reindex"] is True


def test_knowledge_base_list_contract(monkeypatch) -> None:
    """验证知识库列表接口返回统一结构。"""
    # 构造假的数据库依赖，避免测试触发真实数据库连接。
    def fake_get_db():  # noqa: ANN202
        yield object()

    # 构造假的知识库列表服务返回，隔离数据库依赖。
    def fake_list_knowledge_bases(session):  # noqa: ANN001
        del session
        return [
            KnowledgeBaseItem(
                id=1,
                name="企业制度知识库",
                code="policy_kb",
                description="用于测试的知识库。",
                status="active",
                default_chat_provider="ollama",
                default_chat_model="qwen3:8b",
                default_embed_provider="ollama",
                default_embed_model="qwen3-embedding:4b",
                active_index_version=1,
                document_count=2,
                latest_index_status="completed",
                updated_at="2026-03-11 12:00:00",
            )
        ]

    # 覆盖依赖和服务实现，确保测试只关注响应契约。
    app.dependency_overrides[get_db] = fake_get_db
    monkeypatch.setattr("app.api.routes.knowledge_bases.list_knowledge_bases", fake_list_knowledge_bases)

    client = TestClient(app)
    response = client.get("/api/v1/knowledge-bases")

    # 清理依赖覆盖，避免影响其他测试。
    app.dependency_overrides.clear()

    assert response.status_code == 200
    response_payload = response.json()
    assert response_payload["code"] == "success"
    assert response_payload["data"]["items"][0]["document_count"] == 2
    assert response_payload["data"]["items"][0]["default_embed_model"] == "qwen3-embedding:4b"


def test_knowledge_base_create_contract(monkeypatch) -> None:
    """验证知识库创建接口返回统一结构。"""
    # 构造假的数据库依赖，避免测试触发真实数据库连接。
    def fake_get_db():  # noqa: ANN202
        yield object()

    # 构造假的创建服务返回，隔离数据库依赖。
    def fake_create_knowledge_base(session, payload):  # noqa: ANN001
        del session
        return KnowledgeBaseItem(
            id=3,
            name=payload.name,
            code=payload.code,
            description=payload.description,
            status="active",
            default_chat_provider=payload.default_chat_provider,
            default_chat_model=payload.default_chat_model,
            default_embed_provider=payload.default_embed_provider,
            default_embed_model=payload.default_embed_model,
            active_index_version=0,
            document_count=0,
            latest_index_status="pending",
            updated_at="2026-03-11 12:30:00",
        )

    # 覆盖依赖和服务实现，确保测试只关注响应契约。
    app.dependency_overrides[get_db] = fake_get_db
    monkeypatch.setattr("app.api.routes.knowledge_bases.create_knowledge_base", fake_create_knowledge_base)

    client = TestClient(app)
    response = client.post(
        "/api/v1/knowledge-bases",
        json={
            "name": "新知识库",
            "code": "new_kb",
            "description": "用于测试创建能力",
            "default_chat_provider": "ollama",
            "default_chat_model": "qwen3:8b",
            "default_embed_provider": "ollama",
            "default_embed_model": "qwen3-embedding:4b",
        },
    )

    # 清理依赖覆盖，避免影响其他测试。
    app.dependency_overrides.clear()

    assert response.status_code == 200
    response_payload = response.json()
    assert response_payload["message"] == "知识库创建成功"
    assert response_payload["data"]["code"] == "new_kb"
