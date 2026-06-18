const API_BASE = "https://hol.org/registry";

const form = document.querySelector("#searchForm");
const statusEl = document.querySelector("#status");
const resultsEl = document.querySelector("#results");

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  await runSearch();
});

runSearch();

async function runSearch() {
  const formData = new FormData(form);
  const params = new URLSearchParams({
    q: formData.get("query") || "",
    limit: formData.get("limit") || "9",
    includeAggregations: "false",
  });

  const registry = formData.get("registry");
  const type = formData.get("type");
  if (registry) params.set("registries", registry);
  if (type) params.set("type", type);

  statusEl.textContent = "Searching live registry data...";
  resultsEl.innerHTML = "";

  try {
    const response = await fetch(`${API_BASE}/api/v1/search?${params.toString()}`);
    if (!response.ok) {
      throw new Error(`Registry Broker returned ${response.status}`);
    }
    const payload = await response.json();
    const agents = Array.isArray(payload.hits)
      ? payload.hits
      : Array.isArray(payload.agents)
        ? payload.agents
        : Array.isArray(payload.results)
          ? payload.results
          : Array.isArray(payload.items)
            ? payload.items
            : [];

    statusEl.textContent = agents.length
      ? `Showing ${agents.length} result${agents.length === 1 ? "" : "s"}.`
      : "No agents returned. Try a broader search.";
    resultsEl.innerHTML = agents.map(renderAgent).join("");
  } catch (error) {
    statusEl.textContent = "Live search is unavailable from this browser right now. The CLI uses the same API directly.";
    resultsEl.innerHTML = fallbackCards();
    console.error(error);
  }
}

function renderAgent(agent) {
  const name = value(agent, ["name", "displayName", "title", "agentName"]) || "Unnamed agent";
  const description = value(agent, ["description", "summary", "bio"]) || "No description was returned for this agent.";
  const registry = value(agent, ["registry", "registryName", "registry_namespace"]) || "registry";
  const protocol = value(agent, ["protocol", "protocolId", "protocols"]) || "protocol";
  const uaid = value(agent, ["uaid", "id", "universalAgentId"]) || "";

  return `
    <article class="result-card">
      <h3>${escapeHtml(name)}</h3>
      <p>${escapeHtml(truncate(description, 180))}</p>
      <div class="meta">
        <span class="pill">${escapeHtml(registry)}</span>
        <span class="pill">${escapeHtml(protocol)}</span>
      </div>
      <div class="uaid">${escapeHtml(uaid)}</div>
    </article>
  `;
}

function value(source, keys) {
  for (const key of keys) {
    const item = source?.[key] ?? source?.metadata?.[key];
    if (Array.isArray(item)) return item.slice(0, 3).join(", ");
    if (item && typeof item === "object") return item.name || item.id || item.slug || "";
    if (item !== undefined && item !== null && item !== "") return String(item);
  }
  return "";
}

function truncate(text, limit) {
  return text.length > limit ? `${text.slice(0, limit - 1)}...` : text;
}

function escapeHtml(text) {
  return String(text)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function fallbackCards() {
  const examples = [
    ["Universal Search", "Find agents and MCP servers with one query across supported registry namespaces."],
    ["Agent Details", "Fetch UAID profiles with endpoint, capability, protocol, and trust metadata."],
    ["Similar Agents", "Start from one UAID and discover alternatives with overlapping capabilities."],
  ];
  return examples.map(([title, body]) => `
    <article class="result-card">
      <h3>${title}</h3>
      <p>${body}</p>
      <div class="meta"><span class="pill">CLI ready</span><span class="pill">API backed</span></div>
    </article>
  `).join("");
}
