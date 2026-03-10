"""统一响应结构定义。"""

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

ResponseDataT = TypeVar("ResponseDataT")


class ApiResponse(BaseModel, Generic[ResponseDataT]):
    """定义通用接口响应结构。"""

    # 定义业务响应码，便于前端按码处理。
    code: str = Field(description="业务响应码")
    # 定义响应消息，便于界面统一提示。
    message: str = Field(description="响应消息")
    # 定义实际返回数据。
    data: ResponseDataT | None = Field(default=None, description="响应数据")


def success_response(
    data: ResponseDataT,
    *,
    message: str = "请求成功",
    code: str = "success",
) -> ApiResponse[ResponseDataT]:
    """构造统一的成功响应对象。"""
    # 返回统一格式的成功响应，减少路由层重复代码。
    return ApiResponse[ResponseDataT](code=code, message=message, data=data)


def error_response_data(
    *,
    code: str,
    message: str,
    data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """构造统一的错误响应字典。"""
    # 统一输出错误结构，确保异常处理器和业务逻辑格式一致。
    response_payload = ApiResponse[dict[str, Any] | None](code=code, message=message, data=data)
    return response_payload.model_dump(mode="json")
