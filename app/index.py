"""Hybrid retrieval (dense + BM25) with cross-encoder reranking.

Access control lives here: the permission filter is applied BEFORE any scoring, so a
restricted chunk is never embedded-compared, ranked, or returned for the wrong team.
"""
import hashlib
import re
import threading
from dataclasses import dataclass

import numpy as np
from rank_bm25 import BM25Okapi

from . import config
from .ingest import Chunk, load_chunks

_tok = re.compile(r"[a-z0-9]+")


def tokenize(s: str) -> list[str]:
    return _tok.findall(s.lower())


def allowed_teams(team: str) -> frozenset:
    return frozenset({"all", team})


@dataclass
class Hit:
    chunk: Chunk
    score: float  # cross-encoder logit


class Index:
    def __init__(self, chunks: list[Chunk] | None = None, mode: str | None = None):
        from fastembed import TextEmbedding
        from fastembed.rerank.cross_encoder import TextCrossEncoder

        self.chunks = chunks if chunks is not None else load_chunks(mode=mode)
        self.by_uid = {c.uid: c for c in self.chunks}
        self._embedder = TextEmbedding(config.EMBED_MODEL)
        self._reranker = TextCrossEncoder(config.RERANK_MODEL)
        self._emb = self._load_or_build_embeddings()
        self._bm25_cache: dict[frozenset, tuple[list[int], BM25Okapi]] = {}
        self._lock = threading.Lock()

    # ---- embeddings -------------------------------------------------------------
    def _load_or_build_embeddings(self) -> np.ndarray:
        digest = hashlib.sha256(
            (config.EMBED_MODEL + "".join(c.index_text for c in self.chunks)).encode()
        ).hexdigest()[:16]
        cache = config.INDEX_DIR / f"emb_{digest}.npy"
        if cache.exists():
            return np.load(cache)
        emb = np.array(list(self._embedder.embed([c.index_text for c in self.chunks])), dtype=np.float32)
        emb /= np.linalg.norm(emb, axis=1, keepdims=True)
        try:
            config.INDEX_DIR.mkdir(parents=True, exist_ok=True)
            np.save(cache, emb)
        except OSError:
            pass
        return emb

    # ---- permissions ------------------------------------------------------------
    def visible_indices(self, team: str) -> list[int]:
        ok = allowed_teams(team)
        return [i for i, c in enumerate(self.chunks) if c.team in ok]

    def _bm25_for(self, team: str):
        key = allowed_teams(team)
        with self._lock:
            if key not in self._bm25_cache:
                idx = self.visible_indices(team)
                bm = BM25Okapi([tokenize(self.chunks[i].index_text) for i in idx])
                self._bm25_cache[key] = (idx, bm)
            return self._bm25_cache[key]

    # ---- search -----------------------------------------------------------------
    def search(self, team: str, query: str, k: int | None = None) -> list[Hit]:
        k = k or config.TOP_K
        idx, bm = self._bm25_for(team)
        if not idx:
            return []
        q = np.array(list(self._embedder.query_embed([query]))[0], dtype=np.float32)
        q /= np.linalg.norm(q)
        dense = self._emb[idx] @ q
        sparse = np.array(bm.get_scores(tokenize(query)))

        # Reciprocal-rank fusion of the two rankings.
        fused: dict[int, float] = {}
        for ranking in (np.argsort(-dense), np.argsort(-sparse)):
            for rank, pos in enumerate(ranking[: config.CANDIDATES]):
                fused[pos] = fused.get(pos, 0.0) + 1.0 / (60 + rank)
        cand = sorted(fused, key=fused.get, reverse=True)[: config.CANDIDATES]

        scores = list(self._reranker.rerank(query, [self.chunks[idx[p]].index_text for p in cand]))
        order = sorted(zip(cand, scores), key=lambda t: t[1], reverse=True)[:k]
        return [Hit(self.chunks[idx[p]], float(s)) for p, s in order]

    # ---- direct lookup ----------------------------------------------------------
    def get_section(self, team: str, doc_id: str, section_id: str) -> Chunk | None:
        """Same code path and cost whether the section is restricted or does not exist."""
        c = self.by_uid.get(f"{doc_id}#{section_id}")
        if c is not None and c.team in allowed_teams(team):
            return c
        return None

    def list_sources(self, team: str) -> list[dict]:
        docs: dict[str, dict] = {}
        for i in self.visible_indices(team):
            c = self.chunks[i]
            d = docs.setdefault(c.doc_id, dict(doc_id=c.doc_id, title=c.title, team=c.team,
                                               date=c.date, version=c.version, sections=[]))
            d["sections"].append(c.section_id)
        return sorted(docs.values(), key=lambda d: d["doc_id"])
