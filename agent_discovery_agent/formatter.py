from __future__ import annotations

from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text


def render_search_results(console: Console, payload: dict[str, Any]) -> None:
    agents = _items_from_payload(payload)
    total = payload.get("total") or payload.get("totalResults") or payload.get("count") or len(agents)

    if not agents:
        console.print(Panel("No matching agents were returned. Try a broader query or remove filters.", title="No Results"))
        return

    table = Table(title=f"Agent Search Results ({total} total)", show_lines=False)
    table.add_column("#", style="dim", width=4, justify="right")
    table.add_column("Name", style="bold cyan", no_wrap=False)
    table.add_column("Registry", style="green")
    table.add_column("Protocol", style="magenta")
    table.add_column("Trust", justify="right")
    table.add_column("UAID", style="dim", overflow="fold")

    for index, agent in enumerate(agents, start=1):
        table.add_row(
            str(index),
            _agent_name(agent),
            _first_value(agent, "registry", "registryName", "registry_namespace") or "-",
            _first_value(agent, "protocol", "protocolId", "protocols") or "-",
            _trust_value(agent),
            _short_uaid(_first_value(agent, "uaid", "id", "universalAgentId") or "-"),
        )
    console.print(table)


def render_agent_detail(console: Console, payload: dict[str, Any]) -> None:
    agent = payload.get("agent") if isinstance(payload.get("agent"), dict) else payload
    name = _agent_name(agent)
    uaid = _first_value(agent, "uaid", "id", "universalAgentId") or "Unknown UAID"
    registry = _first_value(agent, "registry", "registryName", "registry_namespace") or "-"
    protocol = _first_value(agent, "protocol", "protocolId", "protocols") or "-"
    description = _first_value(agent, "description", "summary", "bio") or "No description returned."
    endpoint = _first_value(agent, "endpoint", "agentUrl", "url", "homepage") or "-"
    capabilities = _capabilities(agent)

    body = Text()
    body.append(f"{_safe_text(description)}\n\n")
    body.append("UAID: ", style="bold")
    body.append(f"{uaid}\n")
    body.append("Registry: ", style="bold")
    body.append(f"{registry}\n")
    body.append("Protocol: ", style="bold")
    body.append(f"{protocol}\n")
    body.append("Trust: ", style="bold")
    body.append(f"{_trust_value(agent)}\n")
    body.append("Endpoint: ", style="bold")
    body.append(f"{endpoint}\n")
    body.append("Capabilities: ", style="bold")
    body.append(", ".join(capabilities) if capabilities else "-")
    console.print(Panel(body, title=name, expand=False))


def render_facets(console: Console, payload: dict[str, Any]) -> None:
    table = Table(title="Available Facets")
    table.add_column("Facet", style="bold cyan")
    table.add_column("Description", overflow="fold")

    facets = payload.get("facets") or payload.get("aggregations") or payload
    if isinstance(facets, list):
        for facet in facets[:40]:
            if isinstance(facet, dict):
                label = str(facet.get("label") or facet.get("key") or "facet")
                detail_parts = [str(facet.get("key") or "")]
                if facet.get("type"):
                    detail_parts.append(f"type: {facet['type']}")
                if facet.get("description"):
                    detail_parts.append(str(facet["description"]))
                table.add_row(label, " | ".join(part for part in detail_parts if part))
            else:
                table.add_row(str(facet), "")
        if len(facets) > 40:
            table.caption = f"Showing first 40 of {len(facets)} facets."
    elif isinstance(facets, dict):
        for key, value in facets.items():
            table.add_row(str(key), _summarize_facet(value))
    else:
        table.add_row("facets", str(facets))
    console.print(table)


def render_registries(console: Console, payload: dict[str, Any]) -> None:
    registries = payload.get("registries") or payload.get("items") or payload.get("data") or []
    table = Table(title="Supported Registries")
    table.add_column("Registry", style="bold cyan")
    table.add_column("Description")

    known_descriptions = {
        "NANDA": "MIT's Network for AI Networked Digital Agents",
        "MCP": "Model Context Protocol servers",
        "Virtuals": "Virtuals Protocol on-chain agents",
        "A2A": "Google's Agent-to-Agent protocol",
        "ERC-8004": "Ethereum standard for on-chain agents",
    }
    for registry, description in known_descriptions.items():
        table.add_row(registry, description)

    if registries:
        table.caption = f"Live API also returned: {_short_list(registries)}"
    console.print(table)


def render_stats(console: Console, payload: dict[str, Any]) -> None:
    table = Table(title="Registry Broker Stats")
    table.add_column("Metric", style="bold cyan")
    table.add_column("Value")
    for key, value in payload.items():
        table.add_row(str(key), str(value))
    console.print(table)


def render_help(console: Console) -> None:
    console.print(
        Panel(
            "\n".join(
                [
                    "Try natural language queries such as:",
                    '  Find code review agents',
                    '  Show me trading bots on Virtuals Protocol',
                    '  What MCP servers are available for databases?',
                    '  Get details about uaid:...',
                    '  Find agents similar to uaid:...',
                    '  What categories of agents are available?',
                    "",
                    "Direct commands:",
                    "  search <query>",
                    "  details <uaid>",
                    "  similar <uaid>",
                    "  facets",
                    "  registries",
                    "  stats",
                    "  exit",
                ]
            ),
            title="AI Agent Discovery Agent",
        )
    )


def _items_from_payload(payload: dict[str, Any]) -> list[dict[str, Any]]:
    for key in ("hits", "agents", "results", "items", "data"):
        value = payload.get(key)
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]
    return []


def _agent_name(agent: dict[str, Any]) -> str:
    return _first_value(agent, "name", "displayName", "title", "agentName") or "Unnamed agent"


def _first_value(agent: dict[str, Any], *keys: str) -> str | None:
    for key in keys:
        value = agent.get(key)
        if value is None:
            continue
        if isinstance(value, list):
            return _safe_text(", ".join(str(item) for item in value[:3]))
        if isinstance(value, dict):
            nested_name = value.get("primary") or value.get("api") or value.get("homepage") or value.get("name") or value.get("id") or value.get("slug")
            return _safe_text(nested_name) if nested_name else None
        return _safe_text(value)
    metadata = agent.get("metadata")
    if isinstance(metadata, dict):
        for key in keys:
            value = metadata.get(key)
            if value is not None:
                return _safe_text(value)
    return None


def _trust_value(agent: dict[str, Any]) -> str:
    for key in ("trustScore", "trust_score", "score"):
        value = agent.get(key)
        if isinstance(value, (int, float)):
            return f"{value:.1f}"
        if value is not None:
            return str(value)
    trust = agent.get("trust")
    if isinstance(trust, dict):
        value = trust.get("score") or trust.get("overall")
        if isinstance(value, (int, float)):
            return f"{value:.1f}"
        if value is not None:
            return str(value)
    return "-"


def _capabilities(agent: dict[str, Any]) -> list[str]:
    metadata = agent.get("metadata")
    if isinstance(metadata, dict) and isinstance(metadata.get("capabilityLabels"), list):
        return [_safe_text(item) for item in metadata["capabilityLabels"][:10]]

    raw = agent.get("capabilities") or agent.get("skills") or agent.get("tags") or []
    if isinstance(raw, list):
        values = []
        for item in raw:
            if isinstance(item, dict):
                values.append(_safe_text(item.get("name") or item.get("id") or item))
            else:
                values.append(_safe_text(item))
        return values[:10]
    if isinstance(raw, str):
        return [_safe_text(raw)]
    return []


def _summarize_facet(value: Any) -> str:
    if isinstance(value, list):
        return _short_list(value)
    if isinstance(value, dict):
        pieces = []
        for key, item in list(value.items())[:10]:
            if isinstance(item, dict) and "count" in item:
                pieces.append(_safe_text(f"{key} ({item['count']})"))
            else:
                pieces.append(_safe_text(key))
        return ", ".join(pieces)
    return _safe_text(value)


def _short_list(values: list[Any]) -> str:
    labels = []
    for item in values[:10]:
        if isinstance(item, dict):
            labels.append(_safe_text(item.get("name") or item.get("id") or item.get("slug") or item))
        else:
            labels.append(_safe_text(item))
    suffix = "" if len(values) <= 10 else f" ... +{len(values) - 10} more"
    return ", ".join(labels) + suffix


def _safe_text(value: Any) -> str:
    return str(value).encode("ascii", errors="replace").decode("ascii")


def _short_uaid(value: str) -> str:
    if len(value) <= 54:
        return value
    return f"{value[:42]}...{value[-8:]}"
