"""Ollama Provider 测试。"""

from __future__ import annotations

import httpx

from app.services.model_providers.ollama_provider import OllamaChatProvider, _post_ollama_json


class _FakeResponse:
    """模拟 HTTP 响应对象。"""

    def raise_for_status(self) -> None:
        """模拟成功响应。"""

    def json(self) -> dict[str, object]:
        """返回固定 JSON 数据。"""
        return {"ok": True}


class _FakeAsyncClient:
    """模拟 AsyncClient，记录初始化参数。"""

    def __init__(self, *args, **kwargs) -> None:  # noqa: ANN002, ANN003
        """保存初始化参数，便于断言代理配置。"""
        self.kwargs = kwargs

    async def __aenter__(self) -> "_FakeAsyncClient":
        """进入异步上下文。"""
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:  # noqa: ANN001
        """退出异步上下文。"""

    async def post(self, url: str, json: dict[str, object]) -> _FakeResponse:
        """模拟发送 POST 请求。"""
        # 断言调用方已关闭环境代理继承。
        assert self.kwargs["trust_env"] is False
        assert isinstance(self.kwargs["timeout"], (int, float))
        assert url.endswith("/api/embed")
        assert json["model"] == "qwen3-embedding:4b"
        return _FakeResponse()


def test_post_ollama_json_disable_env_proxy(monkeypatch) -> None:
    """验证本地 Ollama 请求会关闭环境变量代理。"""
    # 用测试桩替换 httpx 异步客户端，避免真实网络请求。
    monkeypatch.setattr(httpx, "AsyncClient", _FakeAsyncClient)

    # 调用底层请求函数，验证已禁用系统代理继承。
    response_payload = _run_async(
        _post_ollama_json(
            path="/api/embed",
            payload={"model": "qwen3-embedding:4b", "input": ["测试文本"]},
        )
    )

    assert response_payload == {"ok": True}


def test_ollama_chat_provider_disable_thinking(monkeypatch) -> None:
    """验证生成请求会显式关闭 thinking 模式。"""
    recorded_request = {}

    async def _fake_post_ollama_json(path: str, payload: dict[str, object]) -> dict[str, object]:
        """记录请求体并返回固定回答。"""
        recorded_request["path"] = path
        recorded_request["payload"] = payload
        return {"response": "测试成功"}

    # 替换底层请求函数，避免真实调用 Ollama。
    monkeypatch.setattr(
        "app.services.model_providers.ollama_provider._post_ollama_json",
        _fake_post_ollama_json,
    )

    provider = OllamaChatProvider()
    response_text = _run_async(provider.generate_text(prompt="你好", model_name="qwen3:8b"))

    assert response_text == "测试成功"
    assert recorded_request["path"] == "/api/generate"
    assert recorded_request["payload"]["think"] is False


def _run_async(awaitable):
    """在同步测试中执行异步任务。"""
    import asyncio

    return asyncio.run(awaitable)
