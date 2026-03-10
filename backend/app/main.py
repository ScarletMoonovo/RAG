"""FastAPI 应用入口。"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import settings
from app.core.exception_handlers import register_exception_handlers
from app.db.session import engine


@asynccontextmanager
async def application_lifespan(application: FastAPI):
    """管理应用启动与关闭生命周期。"""
    # 记录服务名称，便于后续中间件或日志读取。
    application.state.service_name = "rag-backend"
    yield
    # 在应用关闭时释放数据库连接池资源。
    engine.dispose()


def create_application() -> FastAPI:
    """创建并配置 FastAPI 应用实例。"""
    # 创建应用实例，用于承载所有接口和中间件。
    application = FastAPI(
        title=settings.app_name,
        debug=settings.app_debug,
        version="0.1.0",
        lifespan=application_lifespan,
    )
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
    # 注册全局异常处理器，统一输出错误结构。
    register_exception_handlers(application)
    return application


# 暴露 ASGI 应用对象，供 uvicorn 启动使用。
app = create_application()
