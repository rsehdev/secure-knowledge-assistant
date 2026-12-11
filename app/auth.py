"""API-key authentication. Keys are stored only as SHA-256 hashes; the team comes from the key."""
import hashlib
import hmac
import json
from dataclasses import dataclass

from . import config


@dataclass(frozen=True)
class Principal:
    key_id: str
    team: str


def hash_key(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def _load() -> list[dict]:
    return json.loads(config.KEYS_FILE.read_text(encoding="utf-8"))


def authenticate(raw_key: str | None) -> Principal | None:
    """Return the Principal for a valid, non-revoked key, else None. Reloads the file so
    revocation takes effect immediately."""
    if not raw_key:
        return None
    digest = hash_key(raw_key.strip())
    found = None
    for rec in _load():  # compare against every record to keep timing uniform
        if hmac.compare_digest(rec["hash"], digest) and not rec.get("revoked", False):
            found = Principal(key_id=rec["key_id"], team=rec["team"])
    return found
