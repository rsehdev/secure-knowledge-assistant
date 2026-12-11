"""Append-only JSONL audit log. Never records raw keys or document text."""
import json
import threading
from datetime import datetime, timezone

from . import config

_lock = threading.Lock()


def log(*, team: str, key_id: str, tool: str, query: str, outcome: str, results: int = 0) -> None:
    rec = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "team": team,
        "key_id": key_id,
        "tool": tool,
        "query": query[:500],
        "outcome": outcome,
        "results": results,
    }
    with _lock:
        config.AUDIT_LOG.parent.mkdir(parents=True, exist_ok=True)
        with config.AUDIT_LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
