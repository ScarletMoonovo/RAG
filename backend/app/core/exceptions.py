"""应用级异常定义。"""

from typing import Any


class AppException(Exception):
    """定义统一的应用异常。"""

    def __init__(
        self,
        message: str,
        *,
        code: str = "app_error",
        status_code: int = 400,
        data: dict[str, Any] | None = None,
    ) -> None:
        """初始化应用异常。"""
        # 保存对外暴露的错误消息。
        self.message = message
        # 保存业务错误码，便于前端分类处理。
        self.code = code
        # 保存 HTTP 状态码，便于接口层统一响应。
        self.status_code = status_code
        # 保存附加错误数据，便于排障。
        self.data = data
        super().__init__(message)
