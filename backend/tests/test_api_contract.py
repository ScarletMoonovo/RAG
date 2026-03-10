"""接口基础契约测试。"""

from fastapi.testclient import TestClient

from app.main import app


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


def test_streaming_chat_response_contract() -> None:
    """验证流式问答接口返回基础 SSE 契约。"""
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
