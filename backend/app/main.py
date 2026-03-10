"""FastAPI 应用入口。"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import settings


def create_application() -> FastAPI:
    """创建并配置 FastAPI 应用实例。"""
    # 创建应用实例，用于承载所有接口和中间件。
    application = FastAPI(title=settings.app_name, debug=settings.app_debug, version="0.1.0")
    # 解析跨域来源列表，便于前端本地开发联调。
    cors_origins = [origin.strip() for origin in settings.backend_cors_origins.split(",") if origin.strip()]
    # 注册跨域中间件。
    application.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    # 挂载 API 路由。
    application.include_router(api_router, prefix=settings.api_v1_prefix)
    return application


# 暴露 ASGI 应用对象，供 uvicorn 启动使用。
app = create_application()
