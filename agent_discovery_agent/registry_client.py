from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

import httpx


class RegistryBrokerError(RuntimeError):
    """Raised when the Registry Broker API returns an unusable response."""


@dataclass
class RegistryBrokerClient:
    base_url: str = "https://hol.org/registry"
    timeout: float = 25.0

    def __post_init__(self) -> None:
        self.base_url = self.base_url.rstrip("/")

    def search(
        self,
        query: str | None = None,
        *,
        page: int = 1,
        limit: int = 10,
        registries: list[str] | None = None,
        protocols: list[str] | None = None,
        capabilities: list[str] | None = None,
        min_trust: float | None = None,
        agent_type: str | None = None,
        verified: bool | None = None,
        online: bool | None = None,
        sort_by: str | None = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"page": page, "limit": limit, "includeAggregations": "false"}
        if query:
            params["q"] = query
        if registries:
            params["registries"] = ",".join(registries)
        if protocols:
            params["protocols"] = ",".join(protocols)
        if capabilities:
            params["capabilities"] = ",".join(capabilities)
        if min_trust is not None:
            params["minTrust"] = min_trust
        if agent_type:
            params["type"] = agent_type
        if verified is not None:
            params["verified"] = str(verified).lower()
        if online is not None:
            params["online"] = str(online).lower()
        if sort_by:
            params["sortBy"] = sort_by
        return self._get("/api/v1/search", params=params)

    def get_agent(self, uaid: str) -> dict[str, Any]:
        return self._get(f"/api/v1/agents/{quote(uaid, safe='')}")

    def get_similar_agents(self, uaid: str) -> dict[str, Any]:
        return self._get(f"/api/v1/agents/{quote(uaid, safe='')}/similar")

    def get_facets(self, adapter: str | None = None) -> dict[str, Any]:
        params = {"adapter": adapter} if adapter else None
        return self._get("/api/v1/search/facets", params=params)

    def get_registries(self) -> dict[str, Any]:
        return self._get("/api/v1/registries")

    def get_stats(self) -> dict[str, Any]:
        return self._get("/api/v1/stats")

    def _get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        try:
            response = httpx.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            payload = response.json()
        except httpx.HTTPStatusError as exc:
            message = _extract_error_message(exc.response)
            raise RegistryBrokerError(f"Registry Broker returned {exc.response.status_code}: {message}") from exc
        except httpx.HTTPError as exc:
            raise RegistryBrokerError(f"Could not reach Registry Broker: {exc}") from exc
        except ValueError as exc:
            raise RegistryBrokerError("Registry Broker returned invalid JSON.") from exc

        if not isinstance(payload, dict):
            raise RegistryBrokerError("Registry Broker returned an unexpected payload.")
        return payload


def _extract_error_message(response: httpx.Response) -> str:
    try:
        payload = response.json()
    except ValueError:
        return response.text[:300] or "No error details returned."
    if isinstance(payload, dict):
        for key in ("message", "error", "detail"):
            value = payload.get(key)
            if value:
                return str(value)
    return str(payload)[:300]
