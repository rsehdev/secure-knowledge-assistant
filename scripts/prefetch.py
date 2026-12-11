"""Download the embedding and reranker models and build the embedding cache (run at image build)."""
from app.core import get_index

idx = get_index()
print(f"indexed {len(idx.chunks)} chunks")
