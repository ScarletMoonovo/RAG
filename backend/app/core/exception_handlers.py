"""全局异常处理器定义。"""

import logging
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.core.exceptions import AppException
from app.core.responses import error_response_data

# 定义模块级日志对象，便于记录异常堆栈。
logger = logging.getLogger(__name__)


def register_exception_handlers(application: FastAPI) -> None:
    """为应用注册全局异常处理器。"""

    @application.exception_handler(AppException)
    async def handle_app_exception(_: Request, exc: AppException) -> JSONResponse:
        """处理自定义业务异常。"""
        # 返回统一业务错误结构，便于前端直接消费。
        return JSONResponse(
            status_code=exc.status_code,
            content=error_response_data(code=exc.code, message=exc.message, data=exc.data),
        )

    @application.exception_handler(RequestValidationError)
    async def handle_validation_exception(_: Request, exc: RequestValidationError) -> JSONResponse:
        """处理请求参数校验异常。"""
        # 序列化校验错误详情，便于前端定位入参问题。
        validation_data: dict[str, Any] = {"errors": exc.errors()}
        return JSONResponse(
            status_code=422,
            content=error_response_data(
                code="validation_error",
                message="请求参数校验失败",
                data=validation_data,
            ),
        )

    @application.exception_handler(HTTPException)
    async def handle_http_exception(_: Request, exc: HTTPException) -> JSONResponse:
        """处理框架 HTTP 异常。"""
        # 兼容字符串或对象形式的 detail 字段。
        if isinstance(exc.detail, str):
            error_message = exc.detail
            error_data = None
        else:
            error_message = "请求处理失败"
            error_data = {"detail": exc.detail}
        return JSONResponse(
            status_code=exc.status_code,
            content=error_response_data(
                code="http_error",
                message=error_message,
                data=error_data,
            ),
        )

    @application.exception_handler(SQLAlchemyError)
    async def handle_database_exception(_: Request, exc: SQLAlchemyError) -> JSONResponse:
        """处理数据库相关异常。"""
        # 记录数据库异常，便于后续排查连接或 SQL 问题。
        logger.exception("数据库请求失败", exc_info=exc)
        return JSONResponse(
            status_code=500,
            content=error_response_data(
                code="database_error",
                message="数据库请求失败",
            ),
        )

    @application.exception_handler(Exception)
    async def handle_unexpected_exception(_: Request, exc: Exception) -> JSONResponse:
        """处理未捕获异常。"""
        # 记录未预期异常，便于后续排障。
        logger.exception("服务内部异常", exc_info=exc)
        return JSONResponse(
            status_code=500,
            content=error_response_data(
                code="internal_server_error",
                message="服务内部异常",
            ),
        )
