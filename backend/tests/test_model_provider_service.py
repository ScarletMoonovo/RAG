"""模型运行时服务测试。"""

from app.core.exceptions import AppException
from app.services.model_provider_service import (
    embedding_switch_requires_reindex,
    resolve_chat_runtime,
    resolve_embedding_runtime,
)


def test_resolve_default_chat_runtime() -> None:
    """验证默认生成模型运行时解析结果。"""
    # 解析默认生成模型运行时。
    runtime = resolve_chat_runtime()
    # 断言默认 Provider 和默认模型符合项目约定。
    assert runtime.provider_name == "ollama"
    assert runtime.model_name == "qwen3:8b"
    assert runtime.using_default_model is True


def test_resolve_default_embedding_runtime() -> None:
    """验证默认向量模型运行时解析结果。"""
    # 解析默认向量模型运行时。
    runtime = resolve_embedding_runtime()
    # 断言默认 Provider 和默认模型符合项目约定。
    assert runtime.provider_name == "ollama"
    assert runtime.model_name == "qwen3-embedding:4b"
    assert runtime.using_default_model is True


def test_embedding_switch_requires_reindex_when_model_changes() -> None:
    """验证向量模型变化时必须重建索引。"""
    # 比较当前和目标向量配置，确认模型变化需要重建。
    requires_reindex = embedding_switch_requires_reindex(
        current_provider_name="ollama",
        current_model_name="qwen3-embedding:4b",
        next_provider_name="ollama",
        next_model_name="qwen3-embedding:8b",
    )
    assert requires_reindex is True


def test_embedding_switch_not_require_reindex_when_same_runtime() -> None:
    """验证向量模型未变化时不需要重建索引。"""
    # 比较当前和目标向量配置，确认完全一致时不需要重建。
    requires_reindex = embedding_switch_requires_reindex(
        current_provider_name="ollama",
        current_model_name="qwen3-embedding:4b",
        next_provider_name="ollama",
        next_model_name="qwen3-embedding:4b",
    )
    assert requires_reindex is False


def test_resolve_cloud_chat_runtime_without_default_model() -> None:
    """验证未配置云端默认模型时会抛出明确异常。"""
    try:
        # 故意解析未提供模型名的云端运行时，验证错误信息。
        resolve_chat_runtime(provider_name="cloud", model_name=None)
    except AppException as exc:
        # 断言错误码符合运行时模型缺失场景。
        assert exc.code == "chat_model_not_configured"
    else:
        raise AssertionError("预期应抛出 AppException")
