import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
ART = ROOT / "artifacts"
LOGS = ROOT / "logs"

# role -> access levels the role may read. Filtering happens BEFORE retrieval (per-role indexes).
ROLES = {"engineer": {"public"}, "sre_lead": {"public", "restricted"}}

RRF_K = 60
CANDIDATES = 30            # per retriever, before fusion
RERANK_POOL = 15           # fused candidates sent to the reranker
CONTEXT_TOKEN_BUDGET = 900
CONTEXT_MAX_CHUNKS = 8
TOP_K = 5                  # Recall@5
MAX_HOPS = 3               # bound on graph traversal depth

EMBEDDER = os.getenv("EMBEDDER", "auto")   # auto | sbert | lsa
EMBED_MODEL = os.getenv("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
RERANK_MODEL = os.getenv("RERANK_MODEL", "")   # e.g. cross-encoder/ms-marco-MiniLM-L-6-v2
LLM_MODEL = os.getenv("LLM_MODEL", "claude-sonnet-5-5")
