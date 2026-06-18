from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError

from .config import Settings


IntentAction = Literal["search", "details", "similar", "facets", "registries", "stats", "help", "exit"]


class Intent(BaseModel):
    action: IntentAction = "search"
    query: str | None = None
    uaid: str | None = None
    registries: list[str] = Field(default_factory=list)
    protocols: list[str] = Field(default_factory=list)
    capabilities: list[str] = Field(default_factory=list)
    limit: int = Field(default=8, ge=1, le=50)
    min_trust: float | None = Field(default=None, ge=0, le=100)
    agent_type: Literal["ai-agents", "mcp-servers"] | None = None
    verified: bool | None = None
    online: bool | None = None
    sort_by: Literal["most-recent", "oldest", "name", "most-available", "trust-score"] | None = None


SUPPORTED_REGISTRIES: dict[str, str] = {
    "nanda": "nanda",
    "mcp": "mcp",
    "virtuals": "virtuals",
    "virtuals protocol": "virtuals",
    "a2a": "a2a",
    "erc-8004": "erc-8004",
    "erc8004": "erc-8004",
    "erc 8004": "erc-8004",
}


@dataclass
class IntentResolver:
    settings: Settings
    _agno_agent: Any | None = field(default=None, init=False, repr=False)
    _agno_error: str | None = field(default=None, init=False, repr=False)

    def resolve(self, user_input: str) -> Intent:
        text = user_input.strip()
        if not text:
            return Intent(action="help")

        command_intent = self._resolve_command(text)
        if command_intent:
            return command_intent

        if self.settings.nebius_api_key:
            ai_intent = self._resolve_with_agno(text)
            if ai_intent:
                return ai_intent

        return self._resolve_locally(text)

    @property
    def agno_error(self) -> str | None:
        return self._agno_error

    def _resolve_command(self, text: str) -> Intent | None:
        lowered = text.lower()
        if lowered in {"quit", "exit", ":q"}:
            return Intent(action="exit")
        if lowered in {"help", "?", "/help"}:
            return Intent(action="help")
        if lowered in {"facets", "/facets", "categories", "filters"}:
            return Intent(action="facets")
        if lowered in {"registries", "/registries"}:
            return Intent(action="registries")
        if lowered in {"stats", "/stats"}:
            return Intent(action="stats")

        detail_match = re.match(r"^(details?|agent)\s+(.+)$", text, re.IGNORECASE)
        if detail_match:
            return Intent(action="details", uaid=detail_match.group(2).strip())

        similar_match = re.match(r"^similar\s+(.+)$", text, re.IGNORECASE)
        if similar_match:
            return Intent(action="similar", uaid=similar_match.group(1).strip())

        search_match = re.match(r"^search\s+(.+)$", text, re.IGNORECASE)
        if search_match:
            return self._intent_from_search_text(search_match.group(1))

        return None

    def _resolve_with_agno(self, text: str) -> Intent | None:
        try:
            agent = self._get_agno_agent()
            response = agent.run(text)
            content = getattr(response, "content", response)
            if not isinstance(content, str):
                content = str(content)
            data = _loads_json_object(content)
            if not data:
                return None
            return Intent.model_validate(data)
        except Exception as exc:
            self._agno_error = str(exc)
            return None

    def _get_agno_agent(self) -> Any:
        if self._agno_agent is not None:
            return self._agno_agent

        from agno.agent import Agent
        from agno.models.openai import OpenAILike

        instructions = [
            "Convert the user's request into a JSON object for an AI agent registry CLI.",
            "Return JSON only. Do not include markdown fences.",
            "Valid action values: search, details, similar, facets, registries, stats, help, exit.",
            "Use uaid for details/similar only when the user provides an explicit Universal Agent ID.",
            "Map MCP server requests to agent_type='mcp-servers' and/or registries/protocols when useful.",
            "Map NANDA, MCP, Virtuals, A2A, and ERC-8004 names into registries/protocols when the user asks for them.",
            "Only populate capabilities when the user explicitly asks for a capability filter; otherwise keep those words in query.",
            "Keep limit between 1 and 50. Default to 8.",
        ]
        self._agno_agent = Agent(
            name="Agent Discovery Intent Parser",
            model=OpenAILike(
                id=self.settings.nebius_model,
                api_key=self.settings.nebius_api_key,
                base_url=self.settings.nebius_base_url,
            ),
            instructions=instructions,
            markdown=False,
        )
        return self._agno_agent

    def _resolve_locally(self, text: str) -> Intent:
        lowered = text.lower()
        if "similar" in lowered:
            uaid = _extract_uaid(text)
            if uaid:
                return Intent(action="similar", uaid=uaid)
        if any(word in lowered for word in ("detail", "details", "profile", "endpoint", "endpoints")):
            uaid = _extract_uaid(text)
            if uaid:
                return Intent(action="details", uaid=uaid)
        if any(word in lowered for word in ("categor", "facet", "filter")):
            return Intent(action="facets")
        if "registries" in lowered or "registry list" in lowered:
            return Intent(action="registries")
        if "stats" in lowered or "statistics" in lowered:
            return Intent(action="stats")
        return self._intent_from_search_text(text)

    def _intent_from_search_text(self, text: str) -> Intent:
        lowered = text.lower()
        registries = []
        protocols = []
        capabilities = []
        agent_type = None
        verified = True if "verified" in lowered else None
        online = True if any(token in lowered for token in ("online", "available", "live")) else None
        sort_by = "trust-score" if "trust" in lowered else None

        for label, slug in SUPPORTED_REGISTRIES.items():
            if label in lowered and slug not in registries:
                registries.append(slug)
                if slug in {"a2a", "erc-8004", "mcp"}:
                    protocols.append(slug)

        if "mcp server" in lowered or "mcp servers" in lowered:
            agent_type = "mcp-servers"
        elif "agent" in lowered:
            agent_type = "ai-agents"

        explicit_capability = re.search(r"\bcapabilit(?:y|ies)\s+(?:of|for|like|as)?\s*([a-z0-9 -]+)", lowered)
        if explicit_capability:
            capability = explicit_capability.group(1).strip(" ?.")
            if capability:
                capabilities.append(capability.replace(" ", "-"))

        limit = _extract_limit(text) or 8
        query = _clean_query(text)
        return Intent(
            action="search",
            query=query,
            registries=registries,
            protocols=protocols,
            capabilities=capabilities,
            limit=limit,
            agent_type=agent_type,
            verified=verified,
            online=online,
            sort_by=sort_by,
        )


def _loads_json_object(text: str) -> dict[str, Any] | None:
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```(?:json)?", "", stripped, flags=re.IGNORECASE).strip()
        stripped = re.sub(r"```$", "", stripped).strip()
    match = re.search(r"\{.*\}", stripped, flags=re.DOTALL)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def _extract_uaid(text: str) -> str | None:
    match = re.search(r"(uaid:[^\s,]+)", text, re.IGNORECASE)
    if match:
        return match.group(1).rstrip(".,;")
    bracket_match = re.search(r"\[([^\]]+)\]", text)
    if bracket_match:
        return bracket_match.group(1).strip()
    return None


def _extract_limit(text: str) -> int | None:
    match = re.search(r"\b(?:top|limit|show|find)\s+(\d{1,2})\b", text, re.IGNORECASE)
    if not match:
        return None
    return max(1, min(50, int(match.group(1))))


def _clean_query(text: str) -> str:
    query = re.sub(r"\b(show|find|search|me|get|the|top|best|agents?|servers?|on|for|with)\b", " ", text, flags=re.IGNORECASE)
    query = re.sub(r"\b(nanda|mcp|virtuals protocol|virtuals|a2a|erc[- ]?8004|verified|online|available|live)\b", " ", query, flags=re.IGNORECASE)
    query = re.sub(r"\blimit\s+\d{1,2}\b", " ", query, flags=re.IGNORECASE)
    query = re.sub(r"\s+", " ", query).strip(" ?.")
    return query or text.strip()


def parse_intent_data(data: dict[str, Any]) -> Intent:
    try:
        return Intent.model_validate(data)
    except ValidationError as exc:
        raise ValueError(str(exc)) from exc
