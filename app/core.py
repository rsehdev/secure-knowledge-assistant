"""The three knowledge operations. MCP tools, REST endpoints and the agent all call these,
so access control and audit logging exist in exactly one place."""
import threading

from . import audit, config
from .auth import Principal
from .index import Index

_index: Index | None = None
_lock = threading.Lock()


def get_index() -> Index:
    global _index
    with _lock:
        if _index is None:
            _index = Index()
        return _index


def _public(hit) -> dict:
    c = hit.chunk
    return {
        "doc_id": c.doc_id, "title": c.title, "section_id": c.section_id,
        "section_title": c.section_title, "version": c.version, "date": c.date,
        "score": round(hit.score, 3), "text": c.text,
    }


def search_knowledge(p: Principal, query: str, top_k: int | None = None, *, log: bool = True) -> dict:
    """log=False is used by the agent, whose /ask call is logged once by the API layer."""
    hits = get_index().search(p.team, query, top_k)
    hits = [h for h in hits if h.score >= config.MIN_RERANK_SCORE]
    if log:
        audit.log(team=p.team, key_id=p.key_id, tool="search_knowledge", query=query,
                  outcome="ok" if hits else "not_found", results=len(hits))
    if not hits:
        return {"found": False, "message": config.NOT_FOUND, "results": []}
    return {"found": True, "results": [_public(h) for h in hits]}


def get_document_section(p: Principal, doc_id: str, section_id: str) -> dict:
    c = get_index().get_section(p.team, doc_id, section_id)
    audit.log(team=p.team, key_id=p.key_id, tool="get_document_section",
              query=f"{doc_id}#{section_id}", outcome="ok" if c else "not_found", results=1 if c else 0)
    if c is None:
        return {"found": False, "message": config.NOT_FOUND}
    return {"found": True, **{k: v for k, v in c.to_dict().items()}}


def list_sources(p: Principal) -> dict:
    docs = get_index().list_sources(p.team)
    audit.log(team=p.team, key_id=p.key_id, tool="list_sources", query="", outcome="ok", results=len(docs))
    return {"found": True, "documents": docs}
