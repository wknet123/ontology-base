"""Ontology Base MCP server: read-only retrieval tools over core-api public API."""
import os
import httpx
from mcp.server.fastmcp import FastMCP

CORE_API_URL = os.environ.get('CORE_API_URL', 'http://localhost:3101').rstrip('/')
API_TOKEN = os.environ.get('API_TOKEN', 'ontology-dev-token')
HOST = os.environ.get('MCP_HOST', '0.0.0.0')
PORT = int(os.environ.get('MCP_PORT', '3003'))

mcp = FastMCP('ontology-base', host=HOST, port=PORT)


def _client() -> httpx.Client:
    return httpx.Client(base_url=CORE_API_URL, headers={'Authorization': f'Bearer {API_TOKEN}'}, timeout=30)


@mcp.tool()
def check_readiness() -> dict:
    """Check whether this deployment can answer (core-api health + domain count)."""
    with _client() as c:
        health = c.get('/health').json()
        domains = c.get('/api/v1/domains').json()
    return {'core_api': health, 'domains': len(domains), 'ready': health.get('status') == 'ok' and len(domains) > 0}


@mcp.tool()
def list_domains() -> list:
    """List ontology domains with display names."""
    with _client() as c:
        return c.get('/api/v1/domains').json()


@mcp.tool()
def search_ontology(query: str, mode: str = 'cross_domain', domains: list[str] | None = None,
                    sources: list[str] | None = None, top_k: int = 10) -> dict:
    """Search concepts/attributes/relations/metrics. mode: domain | source | cross_domain."""
    payload = {'query': query, 'mode': mode, 'domains': domains or [], 'sources': sources or [], 'top_k': top_k}
    with _client() as c:
        return c.post('/api/v1/search', json=payload).json()


@mcp.tool()
def get_concept(concept_id: str) -> dict:
    """Get concept detail: attributes, relationships, metrics, domain."""
    with _client() as c:
        r = c.get(f'/api/v1/concepts/{concept_id}')
        r.raise_for_status()
        return r.json()


@mcp.tool()
def list_sources() -> list:
    """List data sources (connectors instances)."""
    with _client() as c:
        return c.get('/api/v1/sources').json()


if __name__ == '__main__':
    mcp.run(transport='streamable-http')
