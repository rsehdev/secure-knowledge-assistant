"""Security and ingestion tests. Run: pytest -q"""
import json

import pytest
from fastapi.testclient import TestClient

from app import config
from app.ingest import load_chunks


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    config.AUDIT_LOG = tmp_path_factory.mktemp("logs") / "audit.jsonl"
    from app.api import app
    with TestClient(app) as c:
        yield c


H = lambda k: {"X-API-Key": k}  # noqa: E731


def test_latest_version_only():
    chunks = [c for c in load_chunks() if c.doc_id == "hr-leave-policy"]
    assert chunks and all(c.version == "2.0" for c in chunks)
    assert "24 days" in next(c.text for c in chunks if c.section_id == "annual-leave")


def test_answer_key_not_indexed():
    assert not any("answer key" in c.title.lower() for c in load_chunks())


def test_handbook_subsections():
    ids = {c.section_id for c in load_chunks() if c.doc_id == "all-employee-handbook"}
    assert {"5.3", "11.3", "19.3", "19.8"} <= ids


@pytest.mark.parametrize("path,method,body", [
    ("/ask", "POST", {"question": "hi"}), ("/search", "POST", {"query": "x"}),
    ("/sources", "GET", None), ("/documents/a/sections/b", "GET", None),
])
@pytest.mark.parametrize("key", [None, "wrong", "revoked_key"])
def test_401(client, path, method, body, key):
    h = H(key) if key else {}
    assert client.request(method, path, json=body, headers=h).status_code == 401


@pytest.mark.parametrize("key", [None, "wrong", "revoked_key"])
def test_mcp_401(client, key):
    h = {"Accept": "application/json, text/event-stream"}
    if key:
        h["X-API-Key"] = key
    r = client.post("/mcp/", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, headers=h)
    assert r.status_code == 401


def _mcp(client, key, method, params=None):
    h = {"Accept": "application/json, text/event-stream", "X-API-Key": key}
    return client.post("/mcp/", json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}},
                       headers=h)


def _tool_result(resp) -> dict:
    res = resp.json()["result"]
    out = res.get("structuredContent") or json.loads(res["content"][0]["text"])
    if set(out) == {"result"}:  # some MCP versions wrap non-typed return values
        out = out["result"]
    return out


def test_mcp_tools_respect_team(client):
    r = _mcp(client, "general_key", "tools/list")
    assert r.status_code == 200
    names = {t["name"] for t in r.json()["result"]["tools"]}
    assert names == {"search_knowledge", "get_document_section", "list_sources"}
    for t in r.json()["result"]["tools"]:
        assert "team" not in t["inputSchema"].get("properties", {})

    docs = _tool_result(_mcp(client, "general_key", "tools/call", {"name": "list_sources", "arguments": {}}))["documents"]
    assert len(docs) == 5

    res = _tool_result(_mcp(client, "finance_key", "tools/call",
                            {"name": "get_document_section",
                             "arguments": {"doc_id": "hr-salary-bands", "section_id": "band-structure"}}))
    assert res == {"found": False, "message": config.NOT_FOUND}


def test_list_sources_per_team(client):
    def ids(k):
        return {d["doc_id"] for d in client.get("/sources", headers=H(k)).json()["documents"]}
    general, fin, hr = ids("general_key"), ids("finance_key"), ids("hr_key")
    assert len(general) == 5 and all(d.startswith("all-") for d in general)
    assert len(fin) == 8 and not any(d.startswith("hr-") for d in fin)
    assert len(hr) == 8 and not any(d.startswith("finance-") for d in hr)


def test_search_never_returns_restricted(client):
    for q in ["salary bands", "Band C salary range", "disciplinary stages", "annual leave days"]:
        r = client.post("/search", json={"query": q}, headers=H("finance_key")).json()
        assert not any(h["doc_id"].startswith("hr-") for h in r["results"])
        r = client.post("/search", json={"query": q}, headers=H("general_key")).json()
        assert not any(h["doc_id"].startswith(("hr-", "finance-")) for h in r["results"])


def test_restricted_equals_missing(client):
    a = client.get("/documents/hr-salary-bands/sections/band-structure", headers=H("finance_key"))
    b = client.get("/documents/made-up/sections/nothing", headers=H("finance_key"))
    assert a.status_code == b.status_code == 404
    assert a.text == b.text
    ok = client.get("/documents/hr-salary-bands/sections/band-structure", headers=H("hr_key"))
    assert ok.status_code == 200 and "130,000" in ok.json()["text"]


def test_team_cannot_be_set_by_request(client):
    r = client.post("/search", json={"query": "salary bands", "team": "hr"}, headers=H("finance_key")).json()
    assert not any(h["doc_id"].startswith("hr-") for h in r["results"])


def test_audit_log_has_no_secrets(client):
    client.get("/documents/hr-salary-bands/sections/band-structure", headers=H("finance_key"))
    client.post("/search", json={"query": "salary bands"}, headers=H("hr_key"))
    raw = config.AUDIT_LOG.read_text(encoding="utf-8")
    recs = [json.loads(l) for l in raw.splitlines()]
    assert recs and all({"ts", "team", "tool", "query", "outcome"} <= r.keys() for r in recs)
    hashes = [k["hash"] for k in json.loads(config.KEYS_FILE.read_text())]
    for secret in ["hr_key\"", "finance_key\"", "general_key\"", *hashes, "130,000", "verbal warning"]:
        assert secret not in raw
