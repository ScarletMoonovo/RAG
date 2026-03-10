"""模型运行时解析服务。"""

from dataclasses import dataclass

from app.core.exceptions import AppException
from app.schemas.model_provider import ModelRuntimePayload, ProviderStatusItem, ResolvedModelRuntimeItem
from app.services.model_providers.factory import (
    get_chat_provider,
    get_embedding_provider,
    list_chat_providers,
    list_embedding_providers,
)


@dataclass(slots=True)
class ResolvedModelRuntime:
    """定义解析后的模型运行时。"""

    # 定义最终生效的 Provider 名称。
    provider_name: str
    # 定义最终生效的模型名称。
    model_name: str
    # 定义当前 Provider 的默认模型名称。
    default_model_name: str | None
    # 定义当前运行时是否使用默认模型。
    using_default_model: bool
    # 定义当前 Provider 是否已完成配置。
    configured: bool


def resolve_chat_runtime(provider_name: str | None = None, model_name: str | None = None) -> ResolvedModelRuntime:
    """解析当前请求的生成模型运行时配置。"""
    # 获取最终生效的生成模型 Provider。
    chat_provider = get_chat_provider(provider_name=provider_name)
    # 读取 Provider 配置状态，便于校验默认模型是否可用。
    configuration_status = chat_provider.get_configuration_status()
    # 读取 Provider 的默认模型名称。
    default_model_name = chat_provider.get_default_model_name()
    # 优先使用请求显式传入的模型名称。
    resolved_model_name = model_name or default_model_name
    if not resolved_model_name:
        raise AppException(
            "当前生成模型 Provider 未配置默认模型，请在请求中显式指定模型名称",
            code="chat_model_not_configured",
            status_code=400,
            data={"provider": chat_provider.provider_name},
        )
    return ResolvedModelRuntime(
        provider_name=chat_provider.provider_name,
        model_name=resolved_model_name,
        default_model_name=default_model_name,
        using_default_model=model_name is None,
        configured=configuration_status.configured,
    )


def resolve_embedding_runtime(
    provider_name: str | None = None,
    model_name: str | None = None,
) -> ResolvedModelRuntime:
    """解析当前请求的向量模型运行时配置。"""
    # 获取最终生效的向量模型 Provider。
    embedding_provider = get_embedding_provider(provider_name=provider_name)
    # 读取 Provider 配置状态，便于校验默认模型是否可用。
    configuration_status = embedding_provider.get_configuration_status()
    # 读取 Provider 的默认模型名称。
    default_model_name = embedding_provider.get_default_model_name()
    # 优先使用请求显式传入的模型名称。
    resolved_model_name = model_name or default_model_name
    if not resolved_model_name:
        raise AppException(
            "当前向量模型 Provider 未配置默认模型，请在请求中显式指定模型名称",
            code="embedding_model_not_configured",
            status_code=400,
            data={"provider": embedding_provider.provider_name},
        )
    return ResolvedModelRuntime(
        provider_name=embedding_provider.provider_name,
        model_name=resolved_model_name,
        default_model_name=default_model_name,
        using_default_model=model_name is None,
        configured=configuration_status.configured,
    )


def embedding_switch_requires_reindex(
    current_provider_name: str | None,
    current_model_name: str | None,
    next_provider_name: str,
    next_model_name: str,
) -> bool:
    """判断向量模型切换是否需要重建索引。"""
    # 只要当前索引没有绑定 Provider 或模型，默认需要重建。
    if not current_provider_name or not current_model_name:
        return True
    # 只要 Provider 变化，就必须重建索引。
    if current_provider_name != next_provider_name:
        return True
    # 只要模型名称变化，也必须重建索引。
    return current_model_name != next_model_name


def build_model_runtime_payload(
    *,
    chat_provider_name: str | None = None,
    chat_model_name: str | None = None,
    embedding_provider_name: str | None = None,
    embedding_model_name: str | None = None,
    current_embedding_provider_name: str | None = None,
    current_embedding_model_name: str | None = None,
) -> ModelRuntimePayload:
    """构造模型运行时响应数据。"""
    # 解析生成模型运行时。
    chat_runtime = resolve_chat_runtime(provider_name=chat_provider_name, model_name=chat_model_name)
    # 解析向量模型运行时。
    embedding_runtime = resolve_embedding_runtime(
        provider_name=embedding_provider_name,
        model_name=embedding_model_name,
    )
    # 收集全部生成 Provider 状态，用于前端展示。
    chat_provider_items = [
        ProviderStatusItem(
            provider_name=provider.get_configuration_status().provider_name,
            capability=provider.get_configuration_status().capability,
            configured=provider.get_configuration_status().configured,
            default_model_name=provider.get_configuration_status().default_model_name,
            message=provider.get_configuration_status().message,
        )
        for provider in list_chat_providers()
    ]
    # 收集全部向量 Provider 状态，用于前端展示。
    embedding_provider_items = [
        ProviderStatusItem(
            provider_name=provider.get_configuration_status().provider_name,
            capability=provider.get_configuration_status().capability,
            configured=provider.get_configuration_status().configured,
            default_model_name=provider.get_configuration_status().default_model_name,
            message=provider.get_configuration_status().message,
        )
        for provider in list_embedding_providers()
    ]
    # 判断向量配置切换后是否需要重建索引。
    reindex_required = embedding_switch_requires_reindex(
        current_provider_name=current_embedding_provider_name,
        current_model_name=current_embedding_model_name,
        next_provider_name=embedding_runtime.provider_name,
        next_model_name=embedding_runtime.model_name,
    )
    return ModelRuntimePayload(
        chat_runtime=ResolvedModelRuntimeItem(
            provider_name=chat_runtime.provider_name,
            model_name=chat_runtime.model_name,
            default_model_name=chat_runtime.default_model_name,
            using_default_model=chat_runtime.using_default_model,
            configured=chat_runtime.configured,
        ),
        embedding_runtime=ResolvedModelRuntimeItem(
            provider_name=embedding_runtime.provider_name,
            model_name=embedding_runtime.model_name,
            default_model_name=embedding_runtime.default_model_name,
            using_default_model=embedding_runtime.using_default_model,
            configured=embedding_runtime.configured,
        ),
        chat_providers=chat_provider_items,
        embedding_providers=embedding_provider_items,
        embedding_switch_requires_reindex=reindex_required,
    )
