"""Parse Markdown documents and split them into section chunks with metadata."""
import re
from dataclasses import dataclass, asdict
from pathlib import Path

import yaml

from . import config

FRONT = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.S)
H2 = re.compile(r"^## +(.+?)\s*$")
H3 = re.compile(r"^### +(.+?)\s*$")
NUM = re.compile(r"^(\d+(?:\.\d+)*)\.?\s+(.*)$")


@dataclass
class Chunk:
    doc_id: str
    title: str
    team: str
    date: str
    version: str
    section_id: str      # "band-structure" or "5.3"
    section_title: str   # heading text
    text: str            # section body (what gets shown/cited)

    @property
    def uid(self) -> str:
        return f"{self.doc_id}#{self.section_id}"

    @property
    def index_text(self) -> str:
        """Text that is embedded and BM25-indexed: breadcrumb plus body."""
        return f"{self.title} > {self.section_title}\n{self.text}"

    def to_dict(self) -> dict:
        return asdict(self)


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def _ver(v: str) -> tuple:
    return tuple(int(p) if p.isdigit() else 0 for p in re.split(r"[.\-]", str(v)))


def parse_doc(path: Path) -> tuple[dict, str]:
    raw = path.read_text(encoding="utf-8")
    m = FRONT.match(raw)
    meta = yaml.safe_load(m.group(1)) if m else {}
    body = raw[m.end():] if m else raw
    return {k: str(v) for k, v in meta.items()}, body


def _section_id(heading: str) -> str:
    n = NUM.match(heading)
    return n.group(1) if n else slug(heading)


def chunk_doc(meta: dict, body: str, mode: str) -> list[Chunk]:
    """Split on ## sections. With mode == 'subsection', ### blocks become their own chunks."""
    base = dict(doc_id=meta["doc_id"], title=meta["title"], team=meta["team"],
                date=meta.get("date", ""), version=meta.get("version", ""))
    chunks: list[Chunk] = []
    h2 = None          # (heading, [lines])
    blocks: list[tuple[str, list[str]]] = []  # (h2 heading, lines)
    for line in body.splitlines():
        m = H2.match(line)
        if m:
            h2 = (m.group(1), [])
            blocks.append(h2)
        elif h2 is not None:
            h2[1].append(line)

    for heading, lines in blocks:
        has_h3 = any(H3.match(l) for l in lines)
        if mode == "subsection" and has_h3:
            cur_head, cur = None, []
            intro: list[str] = []
            parts: list[tuple[str, list[str]]] = []
            for l in lines:
                m3 = H3.match(l)
                if m3:
                    cur_head, cur = m3.group(1), []
                    parts.append((cur_head, cur))
                elif cur_head is None:
                    intro.append(l)
                else:
                    cur.append(l)
            intro_text = "\n".join(intro).strip()
            if intro_text:
                chunks.append(Chunk(section_id=_section_id(heading), section_title=heading,
                                    text=intro_text, **base))
            for h, ls in parts:
                text = "\n".join(ls).strip()
                if text:
                    chunks.append(Chunk(section_id=_section_id(h), section_title=f"{heading} > {h}",
                                        text=text, **base))
        else:
            text = "\n".join(lines).strip()
            if text:
                chunks.append(Chunk(section_id=_section_id(heading), section_title=heading,
                                    text=text, **base))
    return chunks


def load_chunks(docs_dir: Path | None = None, mode: str | None = None) -> list[Chunk]:
    """Load every document, keep only the latest version per doc_id, and chunk it."""
    docs_dir = docs_dir or config.DOCS_DIR
    mode = mode or config.CHUNK_MODE
    latest: dict[str, tuple[dict, str]] = {}
    for p in sorted(docs_dir.glob("*.md")):
        meta, body = parse_doc(p)
        if not meta.get("doc_id") or not meta.get("team"):
            continue  # not a knowledge document (e.g. an answer key)
        cur = latest.get(meta["doc_id"])
        if cur is None or _ver(meta.get("version", "0")) > _ver(cur[0].get("version", "0")):
            latest[meta["doc_id"]] = (meta, body)
    out: list[Chunk] = []
    for meta, body in latest.values():
        out.extend(chunk_doc(meta, body, mode))
    return out
