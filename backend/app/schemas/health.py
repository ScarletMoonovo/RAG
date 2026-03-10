"""健康检查数据结构。"""

from pydantic import BaseModel, Field


class HealthDependencyStatus(BaseModel):
    """定义单个依赖健康状态。"""

    # 定义依赖状态字段。
    status: str = Field(description="依赖状态")
    # 定义依赖说明字段。
    message: str = Field(description="依赖说明")


class HealthPayload(BaseModel):
    """定义健康检查数据结构。"""

    # 定义服务状态字段。
    status: str = Field(description="服务状态")
    # 定义服务名称字段。
    service: str = Field(description="服务名称")
    # 定义当前运行环境。
    environment: str = Field(description="运行环境")
    # 定义数据库依赖状态。
    database: HealthDependencyStatus = Field(description="数据库状态")
