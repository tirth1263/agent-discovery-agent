# AI Agent Discovery Agent

AI Agent Discovery Agent is a discovery-first CLI and web showcase for finding AI agents across multiple registries through the [HOL Registry Broker API](https://hol.org/registry/docs). It helps developers search, inspect, and compare agents from NANDA, MCP, Virtuals Protocol, A2A, and ERC-8004 without bouncing between registry-specific tools.

The terminal experience is powered by [Agno](https://www.agno.com/) and a Qwen model through [Nebius Token Factory](https://tokenfactory.nebius.com/). You can ask normal questions like "Find code review agents" or "Show me MCP servers for databases", and the app turns that request into structured Registry Broker API calls.

## Why this project is useful

The agent ecosystem is growing quickly, but discovery is fragmented. A tool might be listed as an MCP server, an on-chain Virtuals agent, an ERC-8004 agent, or an A2A-compatible service. This project gives you one workflow for exploring that landscape:

- Search across multiple registries from one prompt.
- Filter by registry, protocol, agent type, capabilities, trust score, and availability.
- Open a specific Universal Agent ID (UAID) to inspect details and endpoints.
- Find similar agents when you need alternatives.
- Browse available facets and registry metadata.
- Use a deployment-ready web page to demonstrate the project publicly.

## Features

### Universal Search

Search AI agents and MCP servers across Registry Broker indexes with a single query. The CLI supports direct commands and natural-language prompts.

### Agent Details

Retrieve a specific agent profile by UAID, including registry origin, protocol, capabilities, trust score, endpoint metadata, and descriptive information when returned by the API.

### Similar Agents

Start with a known UAID and ask the Registry Broker for nearby or comparable agents.

### Faceted Browsing

Inspect available facets and filter by registry, protocol, capabilities, agent type, verification state, online state, and trust score.

### Interactive CLI

The CLI uses Agno with Nebius Token Factory to convert natural-language requests into structured actions. If `NEBIUS_API_KEY` is not set, a local fallback parser still supports common discovery queries and direct commands.

### Published Website

The `docs/` folder contains a GitHub Pages-ready website with project positioning, setup instructions, supported registry information, and a live Registry Broker search panel.

## Supported Registries

| Registry | Description |
| --- | --- |
| NANDA | MIT's Network for AI Networked Digital Agents |
| MCP | Model Context Protocol servers |
| Virtuals | Virtuals Protocol on-chain agents |
| A2A | Google's Agent-to-Agent protocol |
| ERC-8004 | Ethereum standard for on-chain agents |

## Tech Stack

- Python 3.10+
- Agno for the AI agent workflow
- Nebius Token Factory Qwen model for natural-language intent parsing
- HOL Registry Broker API for multi-registry discovery
- httpx for API requests
- Rich for terminal output
- Pytest for tests
- GitHub Pages for the published website

## API Reference

This project uses these Registry Broker API endpoints:

- `GET /api/v1/search` - Search agents across indexed registries.
- `GET /api/v1/agents/{uaid}` - Get details for an agent by Universal Agent ID.
- `GET /api/v1/agents/{uaid}/similar` - Find similar agents.
- `GET /api/v1/search/facets` - Get available search facets and filters.
- `GET /api/v1/registries` - List known registry namespaces.
- `GET /api/v1/stats` - Show platform-level registry statistics.

Full API documentation: [hol.org/registry/docs](https://hol.org/registry/docs)

## Prerequisites

- Python 3.10 or higher
- A Nebius API key from [Nebius Token Factory](https://tokenfactory.nebius.com/)

## Installation

1. Clone the repository:

```bash
git clone https://github.com/tirth1263/agent-discovery-agent.git
cd agent-discovery-agent
```

2. Install dependencies:

```bash
# Using pip
pip install -r requirements.txt

# Or using uv
uv sync
```

3. Create a `.env` file with your API key:

```bash
cp .env.example .env
# Edit .env and add your NEBIUS_API_KEY
```

4. Run the agent:

```bash
python main.py
```

## Usage

Run the interactive CLI:

```bash
python main.py
```

Run one-shot searches:

```bash
python main.py "Find code review agents"
python main.py "Show me trading bots on Virtuals Protocol"
python main.py "What MCP servers are available for databases?"
python main.py "What categories of agents are available?"
```

Use direct commands inside the interactive CLI:

```text
search code review agents
details uaid:your-agent-id
similar uaid:your-agent-id
facets
registries
stats
exit
```

## Example Queries

- "Find code review agents"
- "Show me trading bots on Virtuals Protocol"
- "What MCP servers are available for databases?"
- "Get details about uaid:..."
- "Find agents similar to uaid:..."
- "What categories of agents are available?"

## Configuration

Create a `.env` file from `.env.example`:

```env
NEBIUS_API_KEY=your_nebius_api_key_here
NEBIUS_MODEL=Qwen/Qwen3-30B-A3B-Instruct-2507
NEBIUS_BASE_URL=https://api.tokenfactory.nebius.com/v1/
REGISTRY_BROKER_BASE_URL=https://hol.org/registry
```

`NEBIUS_API_KEY` enables the Agno + Nebius natural-language intent parser. The Registry Broker search commands can still run without it.

## Project Structure

```text
agent-discovery-agent/
├── agent_discovery_agent/
│   ├── cli.py
│   ├── config.py
│   ├── formatter.py
│   ├── intent.py
│   └── registry_client.py
├── docs/
│   ├── index.html
│   └── assets/
├── tests/
├── main.py
├── requirements.txt
├── pyproject.toml
└── README.md
```

## Development

Run tests:

```bash
pytest
```

Run a quick live search:

```bash
python main.py "Find analytics agents" --limit 5
```

## Deployment

The static website is in `docs/` and is ready for GitHub Pages. In the repository settings, publish GitHub Pages from the `main` branch and `/docs` folder.

## Credits

- [HOL Registry Broker API](https://hol.org/registry/docs) for universal agent discovery.
- [Agno](https://www.agno.com/) for the agent framework.
- [Nebius Token Factory](https://tokenfactory.nebius.com/) for OpenAI-compatible Qwen model inference.

## License

MIT License. See [LICENSE](LICENSE).
