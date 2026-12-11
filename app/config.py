"""Central configuration. Everything is overridable through environment variables."""
import logging
import os
from pathlib import Path

logging.getLogger("httpx").setLevel(logging.WARNING)

ROOT = Path(__file__).resolve().parent.parent

DOCS_DIR = Path(os.getenv("DOCS_DIR", ROOT / "data" / "docs"))
INDEX_DIR = Path(os.getenv("INDEX_DIR", ROOT / "data" / "index"))
KEYS_FILE = Path(os.getenv("KEYS_FILE", ROOT / "data" / "keys.json"))
AUDIT_LOG = Path(os.getenv("AUDIT_LOG", ROOT / "logs" / "audit.jsonl"))

# "subsection" splits the handbook on ### headings, "chapter" keeps whole ## chapters.
CHUNK_MODE = os.getenv("CHUNK_MODE", "subsection")

EMBED_MODEL = os.getenv("EMBED_MODEL", "BAAI/bge-small-en-v1.5")
RERANK_MODEL = os.getenv("RERANK_MODEL", "Xenova/ms-marco-MiniLM-L-6-v2")

TOP_K = int(os.getenv("TOP_K", "5"))
CANDIDATES = int(os.getenv("CANDIDATES", "20"))
# Cross-encoder logit below which the best chunk is treated as irrelevant.
# Calibrated in eval/EVAL_REPORT.md: correct sections score >= 1.74, off-topic probes <= -1.56.
MIN_RERANK_SCORE = float(os.getenv("MIN_RERANK_SCORE", "0.0"))
# Extractive mode: also quote passages scoring within this margin of the best one (max 3).
EXTRACTIVE_MARGIN = float(os.getenv("EXTRACTIVE_MARGIN", "3.0"))
EXTRACTIVE_MAX = int(os.getenv("EXTRACTIVE_MAX", "3"))

# LLM: gemini | anthropic | none (extractive fallback)
LLM_PROVIDER = (os.getenv("LLM_PROVIDER") or ("gemini" if os.getenv("GEMINI_API_KEY") else "none")).lower()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite"
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-haiku-4-5")

# Host headers accepted by the MCP endpoint (DNS-rebinding protection). "testserver" is the
# in-process test client. Add your public hostname here when deploying behind a domain.
MCP_ALLOWED_HOSTS = [h.strip() for h in os.getenv(
    "MCP_ALLOWED_HOSTS", "localhost,localhost:*,127.0.0.1,127.0.0.1:*,testserver").split(",") if h.strip()]

# One fixed reply for "missing" and "restricted" so the two cannot be told apart.
NOT_FOUND = "I don't know. I couldn't find this in the documents available to you."
