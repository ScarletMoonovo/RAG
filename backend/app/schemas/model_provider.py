"""模型 Provider 数据结构。"""

from pydantic import BaseModel, Field


class ProviderStatusItem(BaseModel):
    """定义 Provider 状态项结构。"""

    # 定义 Provider 名称。
    provider_name: str = Field(description="Provider 名称")
    # 定义能力类型。
    capability: str = Field(description="能力类型")
    # 定义当前 Provider 是否已配置。
    configured: bool = Field(description="是否已配置")
    # 定义默认模型名称。
    default_model_name: str | None = Field(default=None, description="默认模型名称")
    # 定义状态说明。
    message: str = Field(description="状态说明")


class ResolvedModelRuntimeItem(BaseModel):
    """定义解析后的模型运行时结构。"""

    # 定义运行时使用的 Provider。
    provider_name: str = Field(description="Provider 名称")
    # 定义运行时使用的模型名称。
    model_name: str = Field(description="模型名称")
    # 定义该 Provider 的默认模型名称。
    default_model_name: str | None = Field(default=None, description="默认模型名称")
    # 定义是否使用了默认模型。
    using_default_model: bool = Field(description="是否使用默认模型")
    # 定义当前运行时是否已完成配置。
    configured: bool = Field(description="是否已配置")


class ModelRuntimePayload(BaseModel):
    """定义模型运行时响应结构。"""

    # 定义生成模型运行时配置。
    chat_runtime: ResolvedModelRuntimeItem = Field(description="生成模型运行时")
    # 定义向量模型运行时配置。
    embedding_runtime: ResolvedModelRuntimeItem = Field(description="向量模型运行时")
    # 定义当前系统支持的生成 Provider 状态。
    chat_providers: list[ProviderStatusItem] = Field(description="生成 Provider 列表")
    # 定义当前系统支持的向量 Provider 状态。
    embedding_providers: list[ProviderStatusItem] = Field(description="向量 Provider 列表")
    # 定义向量配置变化是否必须重建索引。
    embedding_switch_requires_reindex: bool = Field(description="是否需要重建索引")
