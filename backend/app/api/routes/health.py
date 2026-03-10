"""健康检查路由。"""

from fastapi import APIRouter

from app.schemas.health import HealthResponse

# 定义健康检查路由对象。
router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def get_health() -> HealthResponse:
    """返回当前服务的基础健康状态。"""
    # 定义服务状态值，便于后续接入数据库与外部依赖检查。
    service_status = "ok"
    # 定义服务名称，保持与配置文案一致。
    service_name = "rag-backend"
    return HealthResponse(status=service_status, service=service_name)
