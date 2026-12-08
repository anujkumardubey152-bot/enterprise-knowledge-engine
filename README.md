# Enterprise Knowledge Intelligence Engine (Project 1)

A hybrid **GraphRAG** engine over a fictional company's runbooks, service catalogue, ownership records and incident notes.
It answers questions that need *several* pieces of evidence (e.g. *"Who must approve a release of Inventory-Service?"*), returns
**cited answers** plus the **relationship path** behind them, enforces **role-based access before retrieval**, and **proves with
ablations** when the graph helps and when it does not.

## Problem
Release policy says: *a release needs approval from the owner team of every direct dependency that has an open incident.*
The evidence is spread over four documents that share no keywords with the question: the policy runbook, the service description
(lists dependencies), an incident note (names the affected service), and an ownership record. Plain vector/hybrid search cannot join them.

## Architecture
```
Docs + service catalogue ──> ingestion / chunking (stable IDs, versions, sha) ──┬─> BM25 index   (one per role)
                                                                               ├─> dense index  (one per role)
                                                                               └─> knowledge graph (+ provenance)
question ─> entity linking ─> router ─┬─ hybrid:  dense + BM25 ─> RRF ─> rerank ─┐
                                      └─ graph:   bounded traversal ─> hydrate ───┴─> token-budgeted context
                                                                                      ─> reader ─> citation validation ─> API + traces
```
* **Entities (3):** Service, Team, Incident. **Relations (3):** `DEPENDS_ON`, `OWNED_BY` (from the catalogue CSVs), `AFFECTED` (extracted from incident notes). Every edge stores the supporting `doc` and `source`.
* **Roles (2):** `engineer` (public docs) and `sre_lead` (public + restricted postmortems / failover runbooks). Each role has its **own index built only from documents it may read**, so restricted text can never be retrieved, ranked or cited for the wrong role.
* **Router:** rule-based -> `approval_path`, `incident_owner`, `neighborhood` or plain `hybrid`. Traversal is bounded (≤3 hops) and drops any path whose supporting document the role cannot read.
* **Citation validation:** any answer citing a doc that was not in the retrieved context is rejected and replaced by an abstention.

## Quick start
```bash
pip install -r requirements.txt
python -m scripts.generate_data        # regenerate corpus + 60 labelled questions (deterministic, already committed)
python -m src.ingest.build             # ONE reproducible ingestion command -> artifacts/
python -m eval.run_eval --split dev    # reproducible eval command (dev split)
python -m eval.run_eval --split test --final   # held-out split, run once after tuning
python -m pytest -q                    # tests incl. regression floor + zero-exposure checks
uvicorn src.api.app:app --port 8000    # API + UI at http://localhost:8000
```
Docker: `docker build -t knowledge-engine . && docker run -p 8000:8000 knowledge-engine`
API: `POST /query {"question": "...", "role": "engineer|sre_lead", "variant": "dense|hybrid|hybrid_graph"}`, `GET /health`, `GET /trace/{id}`.

## Data and test set
24 services, 6 teams, 36 incidents, **135 documents** (12 postmortems and 6 failover runbooks are `restricted`). **60 questions**:
18 single-hop, 24 multi-hop, 9 unanswerable, 9 permission-restricted -> **30 dev / 30 held-out test**, stratified per question group.
Includes planted cases for the two required honesty checks: `graph_unnecessary` (the incident note already states the owner) and
`graph_failure` (an outdated catalogue edge makes the graph add a wrong approver).

## Results (30 held-out test questions, ran once, after tuning on dev)
| Metric | dense | hybrid | hybrid + graph |
|---|---|---|---|
| Recall@5 | 63% | 75% | **98%** |
| MRR | 0.71 | 0.92 | **1.00** |
| Multi-hop answer correctness | 17% | 17% | **92%** |
| Single-hop correctness | 100% | 100% | 100% |
| Citation precision | 100% | 100% | 93% |
| Unanswerable / restricted abstention | 100% | 100% | 100% |
| Unauthorized passage exposures | 0 | 0 | 0 |
| p95 latency | 1.2 ms | 2.2 ms | 3.9 ms |
| Mean context tokens | 339 | 347 | 341 |

Full tables, per-question rows and every failure: `eval/results/`.

### Documented case where the graph fails
Two questions (`graph_failure`): `dependencies.csv` still lists a dependency the service dropped in release v3.2 (the service description says so).
Graph traversal follows the stale edge and also demands approval from that dependency's owner -> **wrong answer (0% on this slice for every variant)**.
Fix would be reconciling catalogue edges against document evidence / edge freshness timestamps.

### Where the graph is unnecessary
When the incident note itself names the owning team, all variants answer correctly. The graph variant only adds cost: it cites an extra document
(**citation precision 50% vs 100%**) and a bit more latency.

## Honest limitations (read before putting numbers on a resume)
* **Embeddings:** the numbers above were produced with the built-in **LSA fallback** (TF-IDF + SVD) because the build sandbox had no network for `sentence-transformers`. With `pip install sentence-transformers` the same ingestion command uses MiniLM automatically; re-run the eval and **report your own numbers**.
* **Reader:** answers come from a deterministic *extractive* reader (regex over the synthetic, templated docs) so the eval needs no API key. That makes answer-correctness a measure of **retrieval + evidence assembly**, not of LLM quality. `src/answer/llm.py` is an optional hosted-LLM reader (untested here); swap it in and re-evaluate.
* **Synthetic and templated:** results will look cleaner than on real documents. Latency is milliseconds because the corpus is tiny and in-memory.
* **Reranker** is a lexical-coverage fallback unless `RERANK_MODEL` is set to a cross-encoder.
* The `approval_path` plan also issues a policy sub-query (query decomposition) – I added it after the first dev run showed the policy runbook was missed for some phrasings.
* API roles are self-declared (demo). Production should derive the role from an authenticated token.
* Vector store is an in-memory matrix (NumPy); Qdrant/pgvector and Neo4j are intentionally replaced by NumPy and NetworkX (the guide allows a local graph).

## Definition-of-done checklist
- [x] Query endpoint (`/query`), UI (`/`), health check (`/health`), trace IDs + latency logs (`logs/queries.jsonl`, no raw questions logged)
- [x] One reproducible ingestion command, one reproducible eval command
- [x] 30 held-out results, graph-path explanation, documented graph failure + unnecessary case
- [x] Regression tests (`tests/`), Dockerfile with healthcheck, no credentials in repo (`.env.example` only)

## Resume line (fill from `eval/results/`, after re-running with real embeddings)
> Built a hybrid GraphRAG knowledge engine over 135 documents and 63 entities; compared dense, hybrid and hybrid+graph retrieval on 30 held-out queries, raising multi-hop answer accuracy from 17% to 92% at 3.9 ms p95 latency.

## Interview prep
Be ready to defend: why role filtering happens before retrieval, why RRF over score blending, why bounded traversal, why the stale-edge failure happens,
and why a deterministic reader makes the eval reproducible but limits what it proves.
