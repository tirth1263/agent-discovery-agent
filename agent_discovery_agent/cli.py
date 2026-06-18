from __future__ import annotations

import argparse
from typing import Callable

from rich.console import Console
from rich.prompt import Prompt

from .config import load_settings
from .formatter import (
    render_agent_detail,
    render_facets,
    render_help,
    render_registries,
    render_search_results,
    render_stats,
)
from .intent import Intent, IntentResolver
from .registry_client import RegistryBrokerClient, RegistryBrokerError


console = Console()


def main() -> None:
    parser = argparse.ArgumentParser(description="Discover AI agents across Registry Broker registries.")
    parser.add_argument("query", nargs="*", help="Optional one-shot natural language query.")
    parser.add_argument("--limit", type=int, default=None, help="Limit search results for one-shot queries.")
    parser.add_argument("--facets", action="store_true", help="Show available search facets.")
    parser.add_argument("--registries", action="store_true", help="Show supported registries.")
    parser.add_argument("--stats", action="store_true", help="Show Registry Broker statistics.")
    args = parser.parse_args()

    settings = load_settings()
    client = RegistryBrokerClient(base_url=settings.registry_base_url)
    resolver = IntentResolver(settings=settings)

    if args.facets:
        _execute(Intent(action="facets"), client)
        return
    if args.registries:
        _execute(Intent(action="registries"), client)
        return
    if args.stats:
        _execute(Intent(action="stats"), client)
        return

    if args.query:
        intent = resolver.resolve(" ".join(args.query))
        if args.limit and intent.action == "search":
            intent.limit = args.limit
        _execute(intent, client)
        return

    _run_interactive(client, resolver)


def _run_interactive(client: RegistryBrokerClient, resolver: IntentResolver) -> None:
    console.print("[bold cyan]AI Agent Discovery Agent[/bold cyan]")
    console.print("Search NANDA, MCP, Virtuals, A2A, and ERC-8004 agents from one terminal.")
    if not resolver.settings.nebius_api_key:
        console.print("[yellow]NEBIUS_API_KEY is not set. Natural language still works through the local parser; set the key for Agno + Nebius intent parsing.[/yellow]")
    render_help(console)

    while True:
        try:
            user_input = Prompt.ask("\n[bold]discovery[/bold]")
        except (EOFError, KeyboardInterrupt):
            console.print("\nGoodbye.")
            break

        intent = resolver.resolve(user_input)
        if intent.action == "exit":
            console.print("Goodbye.")
            break
        _execute(intent, client)


def _execute(intent: Intent, client: RegistryBrokerClient) -> None:
    actions: dict[str, Callable[[], None]] = {
        "search": lambda: render_search_results(
            console,
            client.search(
                intent.query,
                limit=intent.limit,
                registries=intent.registries,
                protocols=intent.protocols,
                capabilities=intent.capabilities,
                min_trust=intent.min_trust,
                agent_type=intent.agent_type,
                verified=intent.verified,
                online=intent.online,
                sort_by=intent.sort_by,
            ),
        ),
        "details": lambda: _require_uaid(intent, lambda uaid: render_agent_detail(console, client.get_agent(uaid))),
        "similar": lambda: _require_uaid(intent, lambda uaid: render_search_results(console, client.get_similar_agents(uaid))),
        "facets": lambda: render_facets(console, client.get_facets()),
        "registries": lambda: render_registries(console, client.get_registries()),
        "stats": lambda: render_stats(console, client.get_stats()),
        "help": lambda: render_help(console),
    }
    try:
        action = actions.get(intent.action, actions["help"])
        action()
    except RegistryBrokerError as exc:
        console.print(f"[red]{exc}[/red]")


def _require_uaid(intent: Intent, callback: Callable[[str], None]) -> None:
    if not intent.uaid:
        console.print("[yellow]Please provide a UAID, for example: details uaid:...[/yellow]")
        return
    callback(intent.uaid)
