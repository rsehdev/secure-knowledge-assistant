"""Write the compiled LangGraph as Mermaid to docs/graph.mmd."""
from pathlib import Path

from app.agent import build

out = Path(__file__).resolve().parent.parent / "docs" / "graph.mmd"
out.parent.mkdir(exist_ok=True)
out.write_text(build().get_graph().draw_mermaid(), encoding="utf-8")
print(out.read_text())
