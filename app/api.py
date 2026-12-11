"""FastAPI app: POST /ask plus REST twins of the MCP tools, and the MCP server at /mcp."""
import contextlib
import json

from fastapi import Depends, FastAPI, HTTPException, Request, Security
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field

from . import agent, audit, config, core
from .auth import Principal, authenticate
from .mcp_server import key_from_headers, mcp


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    core.get_index()  # warm models and embeddings
    async with mcp.session_manager.run():
        yield


app = FastAPI(title="Secure Knowledge Assistant", lifespan=lifespan)


def _deny(tool: str) -> None:
    audit.log(team="unknown", key_id="none", tool=tool, query="", outcome="unauthorized")


# Declared so /docs shows an "Authorize" box; the key is still read (header or Bearer) below.
_api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def principal(request: Request, _key: str | None = Security(_api_key_header)) -> Principal:
    p = authenticate(key_from_headers(request.headers))
    if p is None:
        _deny(request.url.path)
        raise HTTPException(status_code=401, detail="Unauthorized")
    return p


class AskBody(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class SearchBody(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=10)


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/docs")


@app.get("/health")
def health():
    return {"status": "ok", "llm": config.LLM_PROVIDER}


@app.post("/ask")
def ask(body: AskBody, p: Principal = Depends(principal)):
    out = agent.ask(p, body.question)
    audit.log(team=p.team, key_id=p.key_id, tool="ask", query=body.question,
              outcome="ok" if out["citations"] else "not_found", results=len(out["citations"]))
    return {"answer": out["answer"], "citations": out["citations"]}


@app.post("/search")
def search(body: SearchBody, p: Principal = Depends(principal)):
    return core.search_knowledge(p, body.query, body.top_k)


@app.get("/sources")
def sources(p: Principal = Depends(principal)):
    return core.list_sources(p)


@app.get("/documents/{doc_id}/sections/{section_id}")
def section(doc_id: str, section_id: str, p: Principal = Depends(principal)):
    res = core.get_document_section(p, doc_id, section_id)
    if not res["found"]:
        # Identical for "restricted" and "does not exist".
        return JSONResponse(status_code=404, content={"found": False, "message": config.NOT_FOUND})
    return res


class McpAuth:
    """Rejects MCP HTTP calls without a valid key with 401 before they reach the MCP layer."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            headers = {k.decode().lower(): v.decode() for k, v in scope["headers"]}
            if authenticate(key_from_headers(headers)) is None:
                _deny("mcp")
                body = json.dumps({"detail": "Unauthorized"}).encode()
                await send({"type": "http.response.start", "status": 401,
                            "headers": [(b"content-type", b"application/json"),
                                        (b"content-length", str(len(body)).encode())]})
                await send({"type": "http.response.body", "body": body})
                return
        await self.app(scope, receive, send)


app.mount("/mcp", McpAuth(mcp.streamable_http_app()))
