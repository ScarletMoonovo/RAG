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
    # 断言接口返回状态为正常。
    assert response.json()["status"] == "ok"
