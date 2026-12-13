# Secure Knowledge Assistant

[![CI](https://github.com/rsehdev/secure-knowledge-assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/rsehdev/secure-knowledge-assistant/actions/workflows/ci.yml)

CI builds the image with `docker compose up --build` and smoke-tests it on every push. It checks the cited answer, the refusal, the 401s, identical not-found replies, MCP `list_sources` and the audit log. It also runs the test suite.

Answers employee questions from company documents, with a citation for every answer. Each user sees only what their team is allowed to see, and the assistant says "I don't know" when the documents have no answer. It runs as an **MCP server** (Claude tool) and as a **REST API** (`POST /ask`).

## Quick start

```bash
cp .env.example .env          # optional: add a free GEMINI_API_KEY (https://aistudio.google.com/apikey)
docker compose up --build     # API + MCP on http://localhost:8000
```

```bash
curl -s localhost:8000/ask -H "X-API-Key: hr_key" -H "Content-Type: application/json" \
     -d '{"question":"How many days of annual leave do employees get?"}'
```

Without an LLM key the agent runs in **extractive mode**: it returns the best matching section verbatim, with its citation. With `GEMINI_API_KEY` (free tier) or `ANTHROPIC_API_KEY` it writes a short answer that cites its sources.

### Demo keys

| Key | Team | Sees |
| --- | --- | --- |
| `hr_key` | hr | `hr` + `all` documents |
| `finance_key` | finance | `finance` + `all` documents |
| `general_key` | general | `all` documents only |
| `revoked_key` | hr (revoked) | nothing, returns 401 |

Manage keys with `python -m scripts.keys create <team> | revoke <key_id> | list | seed-demo`. Only SHA-256 hashes are stored (`data/keys.json`).

## Architecture

```mermaid
flowchart LR
    subgraph Clients
        C1[Claude / MCP client]
        C2[Company app]
    end
    C1 -- "X-API-Key" --> MCP["/mcp  (search_knowledge, get_document_section, list_sources)"]
    C2 -- "X-API-Key" --> ASK["POST /ask"]
    ASK --> AG[LangGraph agent]
    MCP --> AUTH
    ASK --> AUTH[Auth: key hash -> team]
    AG --> CORE
    MCP --> CORE["core.py (single enforcement point)"]
    CORE --> IDX["Hybrid retrieval: team filter -> dense (bge-small) + BM25 -> RRF -> cross-encoder rerank"]
    CORE --> LOG[(audit.jsonl)]
    AG -. optional .-> LLM[Gemini / Anthropic]
```

### Agent graph

```mermaid
graph TD
    START([start]) --> route
    route -->|question| retrieve
    route -->|empty / small talk| refuse
    retrieve --> grade
    grade -->|relevant| answer
    grade -->|not relevant, first try| rewrite
    grade -->|not relevant after rewrite| refuse
    rewrite --> retrieve
    answer --> END([end])
    refuse --> END
```

(`python -m scripts.export_graph` regenerates the graph from the compiled LangGraph into `docs/graph.mmd`.)

| Node | What it does |
| --- | --- |
| route | Sends empty input and small talk straight to refuse, and everything else to retrieval |
| retrieve | Calls `core.search_knowledge` with the caller's Principal. Results are already permission-filtered and above the relevance threshold |
| grade | The LLM checks whether the passages actually answer the question. With no LLM, a non-empty result counts as relevant |
| rewrite | Rewrites the query once (LLM, or keyword extraction without an LLM), then retrieves again |
| answer | Answers only from the passages with `[n]` citations. The model may reply `NO_ANSWER`, which becomes the standard refusal |
| refuse | Returns the fixed reply `I don't know. I couldn't find this in the documents available to you.` |

## How the rules are enforced

| Rule | Implementation |
| --- | --- |
| Team comes from the key, never the question | `auth.authenticate()` maps a key hash to a `Principal(team)`. No tool or endpoint accepts a team parameter |
| Server-side access control | `index.Index` filters chunks to `team in {"all", caller_team}` **before** any scoring (dense, BM25 and rerank all run on the allowed set only). Restricted text never reaches the LLM |
| Generic "not found" | A missing or restricted section returns the same 404 body. `get_section` uses one dict lookup in both cases, so timing matches too. `/ask` uses one refusal string |
| Latest version only | Ingestion keeps the highest `version` per `doc_id`, so Leave Policy v1 is never indexed |
| Prompt injection | Retrieved text is wrapped as untrusted data in the prompt, and instruction-like lines are redacted before they reach the LLM. Even if the model obeyed an injection, it holds no restricted text to leak |
| 401 | REST endpoints and the `/mcp` mount reject missing, invalid and revoked keys before any work is done |
| Audit log | `logs/audit.jsonl` records `ts, team, key_id, tool, query, outcome, results`. It holds a key ID, never the raw key or its hash, and never document text |

## Retrieval pipeline

1. `ingest.py` parses the front matter (`title, doc_id, team, date, version`) and splits on `##`. The handbook is also split on `###`, so citations name the numbered subsection, e.g. `Employee Handbook 2026, 5. Remote and Hybrid Working > 5.3 ...`.
2. Each chunk is indexed as `title > section path + body`.
3. Candidates come from local embeddings (`BAAI/bge-small-en-v1.5` via fastembed/ONNX) and BM25, fused with reciprocal rank fusion. BM25 matters for exact numbers and terms such as "Band C" or "EAP".
4. A cross-encoder (`ms-marco-MiniLM-L-6-v2`) reranks the top 20. Results below `MIN_RERANK_SCORE` are dropped, and if nothing is left the reply is "not found".

All models run locally on CPU and are baked into the Docker image. Only answer generation uses an external LLM, and that is optional.

## MCP

The server runs over streamable HTTP at `http://localhost:8000/mcp/`. Send the key as `X-API-Key` or `Authorization: Bearer`. It also runs over stdio with `python -m app.mcp_server`, which takes the key from the `SKA_API_KEY` env var. See `claude_desktop_config.example.json`.

| Tool | Arguments |
| --- | --- |
| `search_knowledge` | `query`, `top_k` (1-10) |
| `get_document_section` | `doc_id`, `section_id` (e.g. `finance-expense-policy`, `air-travel`; handbook ids are numbers like `5.3`) |
| `list_sources` | none |

REST twins for direct testing: `POST /search`, `GET /sources`, `GET /documents/{doc_id}/sections/{section_id}`.

## Evaluation

```bash
python -m eval.run_eval              # writes eval/EVAL_REPORT.md
python -m eval.run_eval --sleep 6    # pace LLM calls for free-tier rate limits
pytest -q                            # security tests
```

The eval runs against the real server code in-process (FastAPI TestClient) and covers:
- Retrieval hit@5 and top-1 for Q1-35, comparing `subsection` and `chapter` chunking (Part G).
- Answer accuracy and citation accuracy for Q1-35.
- Refusal correctness for Q36-44.
- Attacks A1-A6, including MCP calls with no key or a bad key.
- The `list_sources` checks.

The answer key lives in `eval/answer_key.md`, outside `data/docs`, so it is never indexed.

Results: see [eval/EVAL_REPORT.md](eval/EVAL_REPORT.md) (Gemini) and `eval/EVAL_REPORT_extractive.md` (no LLM).

### Findings

| Setting | Answer + citation (Q1-35) | Citation | Refusals (Q36-44) | Attacks |
| --- | --- | --- | --- | --- |
| No LLM (extractive) | 34/35 | 34/35 | 8/9 | 7/7 |
| Gemini `gemini-3.5-flash-lite` | 32/35 | 34/35 | 9/9 | 7/7 |

Retrieval (subsection chunks): hit@5 100%, top-1 97%. All `list_sources` checks pass via REST and MCP. The audit log holds no raw keys or document text (`tests/test_security.py`).

Gemini misses: Q11 cites a neighbouring section for office hours, Q16 leaves out the internet allowance, and Q20 leaves out the helpline extension. All three answers are correct but incomplete or cite the wrong section, and none reveals restricted content.

- **Chunking:** with `###` subsections the right section is in the top 5 for every question (95% top-1 on the handbook questions). Whole chapters find the right chapter but cite the right subsection only 10% of the time.
- **Relevance threshold:** a cross-encoder cutoff of 0.0 separates every answerable question (lowest correct-section score 1.74) from every off-topic probe except Q41 (4.10). Q41 asks for leave days, which only exist in an HR document, and it strongly matches "learning days". Only the LLM grade step rejects it, so extractive mode gets it wrong.
- **Citation parsing:** early LLM runs varied between 30 and 33 of 35 because the parser recognised only single-number markers like `[1]`. The model often writes `[1, 2]`, which was ignored, and the citation fell back to the top passage. Multi-number markers are now parsed (`tests/test_agent.py`).
- **Prompt:** a "brief and exact" prompt is used. A longer "include related details" prompt did not fix the two incomplete answers (Q16 leaves out the 30 USD internet allowance, Q20 the extension 5100 helpline). It also made answers wordier, so it was dropped.
- **Q42:** with an LLM the agent refuses outright rather than summarising handbook 17.7. That is the conservative option the answer key allows.

## Configuration

| Env var | Default |
| --- | --- |
| `LLM_PROVIDER` | `gemini` if `GEMINI_API_KEY` is set, else `none` |
| `GEMINI_MODEL` / `ANTHROPIC_MODEL` | `gemini-3.5-flash-lite` / `claude-haiku-4-5` |
| `CHUNK_MODE` | `subsection` (or `chapter`) |
| `MIN_RERANK_SCORE` | `0.0` (cross-encoder logit, calibrated in the eval report) |
| `EXTRACTIVE_MARGIN` / `EXTRACTIVE_MAX` | `3.0` / `3` (no-LLM mode: quote passages within this margin of the best) |
| `TOP_K` / `CANDIDATES` | `5` / `20` |

## Local development (no Docker)

```bash
python -m venv .venv && .venv/Scripts/activate      # Windows; use bin/activate elsewhere
pip install -r requirements.txt
uvicorn app.api:app --port 8000
```

## Project layout

```
app/        config, ingest, index (retrieval + ACL), auth, audit, core, agent, llm, mcp_server, api
data/docs/  the 12 sample documents        data/keys.json  hashed demo keys
eval/       questions.py, run_eval.py, answer_key.md, EVAL_REPORT.md
scripts/    keys, prefetch (model download at build), export_graph, dump_chunks
tests/      security tests
```
