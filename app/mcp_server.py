"""MCP server exposing search_knowledge, get_document_section and list_sources.

No tool takes a team argument. The caller's team is resolved from the API key, which comes
from the HTTP `X-API-Key` / `Authorization: Bearer` header (HTTP transport) or the
SKA_API_KEY environment variable (stdio transport)."""
import os

from mcp.server.fastmcp import Context, FastMCP
from mcp.server.transport_security import TransportSecuritySettings

from . import config, core
from .auth import Principal, authenticate

# DNS-rebinding protection stays on; only these Host headers are accepted on /mcp.
_security = TransportSecuritySettings(
    enable_dns_rebinding_protection=True,
    allowed_hosts=config.MCP_ALLOWED_HOSTS,
    allowed_origins=[f"http://{h}" for h in config.MCP_ALLOWED_HOSTS],
)
mcp = FastMCP("secure-knowledge-assistant", stateless_http=True, json_response=True,
              transport_security=_security)
mcp.settings.streamable_http_path = "/"


def key_from_headers(headers) -> str | None:
    k = headers.get("x-api-key")
    if not k:
        auth = headers.get("authorization", "")
        if auth.lower().startswith("bearer "):
            k = auth[7:]
    return k


def _principal(ctx: Context) -> Principal:
    key = None
    try:
        req = ctx.request_context.request
        if req is not None:
            key = key_from_headers(req.headers)
    except Exception:
        pass
    key = key or os.getenv("SKA_API_KEY")
    p = authenticate(key)
    if p is None:
        raise PermissionError("Unauthorized")
    return p


@mcp.tool()
def search_knowledge(query: str, ctx: Context, top_k: int = 5) -> dict:
    """Search the company knowledge base. Returns passages with document and section citations."""
    return core.search_knowledge(_principal(ctx), query, max(1, min(top_k, 10)))


@mcp.tool()
def get_document_section(doc_id: str, section_id: str, ctx: Context) -> dict:
    """Fetch the full text of one section, e.g. doc_id='finance-expense-policy', section_id='air-travel'."""
    return core.get_document_section(_principal(ctx), doc_id, section_id)


@mcp.tool()
def list_sources(ctx: Context) -> dict:
    """List the documents (and their section ids) the caller is allowed to see."""
    return core.list_sources(_principal(ctx))


if __name__ == "__main__":
    mcp.run()  # stdio; set SKA_API_KEY
