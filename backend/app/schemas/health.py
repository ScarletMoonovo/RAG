"""健康检查数据结构。"""

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """定义健康检查响应结构。"""

    # 定义服务状态字段。
    status: str = Field(description="服务状态")
    # 定义服务名称字段。
    service: str = Field(description="服务名称")
