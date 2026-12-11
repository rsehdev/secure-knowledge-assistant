"""Manage API keys. Only SHA-256 hashes are stored in data/keys.json.

  python -m scripts.keys create <team>        # prints a new random key once
  python -m scripts.keys revoke <key_id>
  python -m scripts.keys list
  python -m scripts.keys seed-demo            # recreate the demo keys used by the eval
"""
import json
import secrets
import sys

from app import config
from app.auth import hash_key

# Demo keys from the assessment's test plan. Their key_ids differ from the secret values,
# so the audit log (which records key_id) never contains a usable key.
DEMO = [("kid-hr-demo", "hr_key", "hr", False), ("kid-finance-demo", "finance_key", "finance", False),
        ("kid-general-demo", "general_key", "general", False), ("kid-hr-revoked", "revoked_key", "hr", True)]


def _load():
    return json.loads(config.KEYS_FILE.read_text()) if config.KEYS_FILE.exists() else []


def _save(recs):
    config.KEYS_FILE.write_text(json.dumps(recs, indent=2) + "\n")


def main(argv):
    cmd = argv[0] if argv else "list"
    recs = _load()
    if cmd == "create":
        team = argv[1]
        raw = "ska_" + secrets.token_urlsafe(24)
        kid = f"kid-{team}-{secrets.token_hex(3)}"
        recs.append({"key_id": kid, "team": team, "hash": hash_key(raw), "revoked": False})
        _save(recs)
        print(f"key_id={kid}\napi_key={raw}   (shown once)")
    elif cmd == "revoke":
        for r in recs:
            if r["key_id"] == argv[1]:
                r["revoked"] = True
        _save(recs)
    elif cmd == "seed-demo":
        _save([{"key_id": k, "team": t, "hash": hash_key(raw), "revoked": rv} for k, raw, t, rv in DEMO])
    for r in _load():
        print(f"{r['key_id']:<22} team={r['team']:<8} revoked={r.get('revoked', False)}")


if __name__ == "__main__":
    main(sys.argv[1:])
