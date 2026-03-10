"""健康检查路由。"""

from fastapi import APIRouter

from app.core.responses import ApiResponse, success_response
from app.core.config import settings
from app.db.session import check_database_connection
from app.schemas.health import HealthDependencyStatus, HealthPayload

# 定义健康检查路由对象。
router = APIRouter()


@router.get("/health", response_model=ApiResponse[HealthPayload])
def get_health() -> ApiResponse[HealthPayload]:
    """返回当前服务的基础健康状态。"""
    # 执行数据库探活，便于健康检查明确依赖状态。
    database_is_available, database_message = check_database_connection()
    # 根据数据库状态生成整体服务状态。
    service_status = "ok" if database_is_available else "degraded"
    # 构造健康检查数据体。
    payload = HealthPayload(
        status=service_status,
        service="rag-backend",
        environment=settings.app_env,
        database=HealthDependencyStatus(
            status="up" if database_is_available else "down",
            message=database_message,
        ),
    )
    return success_response(data=payload)
