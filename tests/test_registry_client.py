import httpx
import pytest

from agent_discovery_agent.registry_client import RegistryBrokerClient, RegistryBrokerError


def test_search_builds_expected_query(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    def fake_get(url: str, params: dict, timeout: float) -> httpx.Response:
        captured["url"] = url
        captured["params"] = params
        request = httpx.Request("GET", url)
        return httpx.Response(200, request=request, json={"agents": []})

    monkeypatch.setattr(httpx, "get", fake_get)

    client = RegistryBrokerClient(base_url="https://hol.org/registry/")
    client.search("code review", registries=["mcp"], protocols=["mcp"], capabilities=["search"], verified=True)

    assert captured["url"] == "https://hol.org/registry/api/v1/search"
    assert captured["params"]["q"] == "code review"
    assert captured["params"]["registries"] == "mcp"
    assert captured["params"]["protocols"] == "mcp"
    assert captured["params"]["capabilities"] == "search"
    assert captured["params"]["verified"] == "true"


def test_http_error_is_wrapped(monkeypatch: pytest.MonkeyPatch) -> None:
    request = httpx.Request("GET", "https://hol.org/registry/api/v1/search")
    response = httpx.Response(500, request=request, json={"message": "backend unavailable"})

    def fake_get(url: str, params: dict | None = None, timeout: float = 25.0) -> httpx.Response:
        return response

    monkeypatch.setattr(httpx, "get", fake_get)

    client = RegistryBrokerClient()
    with pytest.raises(RegistryBrokerError, match="backend unavailable"):
        client.search("assistant")
