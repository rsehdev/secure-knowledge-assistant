"""Print every chunk id (doc_id#section_id) so eval expectations can be checked."""
import sys
from collections import Counter

from app.ingest import load_chunks

mode = sys.argv[1] if len(sys.argv) > 1 else "subsection"
chunks = load_chunks(mode=mode)
for c in chunks:
    if c.doc_id != "all-employee-handbook":
        print(c.team, c.uid, "|", c.section_title, "|", len(c.text.split()), "words")
hb = [c for c in chunks if c.doc_id == "all-employee-handbook"]
words = [len(c.text.split()) for c in hb]
print("handbook chunks:", len(hb), "avg words:", sum(words) // max(1, len(words)))
print("total chunks:", len(chunks), Counter(c.team for c in chunks))
