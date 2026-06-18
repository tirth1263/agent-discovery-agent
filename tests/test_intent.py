from agent_discovery_agent.config import Settings
from agent_discovery_agent.intent import IntentResolver


def test_local_parser_extracts_mcp_database_search() -> None:
    resolver = IntentResolver(Settings(nebius_api_key=None))

    intent = resolver.resolve("What MCP servers are available for databases?")

    assert intent.action == "search"
    assert intent.agent_type == "mcp-servers"
    assert "mcp" in intent.registries
    assert "database" in intent.query


def test_local_parser_extracts_virtuals_trading_search() -> None:
    resolver = IntentResolver(Settings(nebius_api_key=None))

    intent = resolver.resolve("Show me trading bots on Virtuals Protocol")

    assert intent.action == "search"
    assert "virtuals" in intent.registries
    assert "trading" in intent.query


def test_direct_details_command_uses_uaid() -> None:
    resolver = IntentResolver(Settings(nebius_api_key=None))

    intent = resolver.resolve("details uaid:test-agent-123")

    assert intent.action == "details"
    assert intent.uaid == "uaid:test-agent-123"


def test_facets_question_maps_to_facets() -> None:
    resolver = IntentResolver(Settings(nebius_api_key=None))

    intent = resolver.resolve("What categories of agents are available?")

    assert intent.action == "facets"


def test_explicit_capability_filter_is_preserved() -> None:
    resolver = IntentResolver(Settings(nebius_api_key=None))

    intent = resolver.resolve("Find agents with capability messaging")

    assert intent.action == "search"
    assert intent.capabilities == ["messaging"]
