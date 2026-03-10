"""健康检查测试。"""

from fastapi.testclient import TestClient

from app.main import app


def test_health_endpoint() -> None:
    """验证健康检查接口返回成功状态。"""
    # 创建测试客户端，用于请求 FastAPI 应用。
    client = TestClient(app)
    # 调用健康检查接口。
    response = client.get("/api/v1/health")
    # 断言接口返回成功状态码。
    assert response.status_code == 200
    # 读取统一响应体。
    response_payload = response.json()
    # 断言接口返回统一成功码。
    assert response_payload["code"] == "success"
    # 断言数据体中包含服务名称。
    assert response_payload["data"]["service"] == "rag-backend"
    # 断言数据库状态已被纳入健康检查数据。
    assert response_payload["data"]["database"]["status"] in {"up", "down"}
