"""Query engine with three retrieval variants (the ablation axis):
   dense  |  hybrid (BM25 + dense, RRF, rerank)  |  hybrid_graph (hybrid + router + bounded graph traversal)."""
import json, time
from dataclasses import dataclass, field

import numpy as np
from rank_bm25 import BM25Okapi

from src import config
from src.answer.context import assemble
from src.answer.reader import Answer, abstain, read, validate_citations
from src.common import approx_tokens, tokenize
from src.index.dense import DenseIndex
from src.index.graph import load_graph
from src.retrieve.entities import EntityLinker
from src.retrieve.fusion import rrf
from src.retrieve.graph_traversal import render_path, traverse
from src.retrieve.rerank import Reranker
from src.retrieve.router import route

VARIANTS = ("dense", "hybrid", "hybrid_graph")
PLAN_SUBQUERY = {"approval_path": "release approval policy owner team of direct dependency open incident"}


@dataclass
class QueryResult:
    question: str
    role: str
    variant: str
    answer: Answer
    route: str
    ranked_docs: list
    context_docs: list
    graph_paths: list = field(default_factory=list)
    latency_ms: float = 0.0
    tokens: int = 0
    unauthorized_exposure: bool = False
    trace: dict = field(default_factory=dict)


class _View:
    """Per-role index built ONLY from chunks the role may read (access filtering before retrieval)."""
    def __init__(self, chunks, dense_matrix, levels):
        self.idx = [i for i, c in enumerate(chunks) if c["access"] in levels]
        self.matrix = dense_matrix[self.idx]
        self.bm25 = BM25Okapi([tokenize(chunks[i]["text"]) for i in self.idx])
        self.docs = {chunks[i]["doc_id"] for i in self.idx}


class Engine:
    def __init__(self, art_dir=config.ART):
        self.chunks = [json.loads(l) for l in open(art_dir / "chunks.jsonl")]
        self.by_doc = {}
        for i, c in enumerate(self.chunks):
            self.by_doc.setdefault(c["doc_id"], []).append(i)
        self.dense = DenseIndex.load(art_dir)
        self.graph = load_graph(art_dir / "graph.json")
        self.linker = EntityLinker(self.graph)
        self.reranker = Reranker()
        self.views = {r: _View(self.chunks, self.dense.matrix, lv) for r, lv in config.ROLES.items()}

    # ---- primitives ----------------------------------------------------------------
    def _dense(self, view, q, n):
        s = view.matrix @ self.dense.encode_query(q)
        return [view.idx[j] for j in np.argsort(-s)[:n]]

    def _bm25(self, view, q, n):
        s = view.bm25.get_scores(tokenize(q))
        return [view.idx[j] for j in np.argsort(-s)[:n] if s[j] > 0]

    def _hybrid(self, view, q):
        fused = rrf([self._dense(view, q, config.CANDIDATES), self._bm25(view, q, config.CANDIDATES)])
        top = sorted(fused.items(), key=lambda kv: -kv[1])[:config.RERANK_POOL]
        mx = top[0][1]
        rr = self.reranker.score(q, [self.chunks[i]["text"] for i, _ in top])
        return {i: 0.5 * (s / mx) + 0.5 * r for (i, s), r in zip(top, rr)}

    # ---- main entry ------------------------------------------------------------------
    def query(self, question: str, role: str = "engineer", variant: str = "hybrid_graph") -> QueryResult:
        if role not in self.views:
            raise ValueError(f"unknown role {role!r}")
        if variant not in VARIANTS:
            raise ValueError(f"unknown variant {variant!r}")
        t0 = time.perf_counter()
        view, plan, gres, scores = self.views[role], "dense", None, {}
        if variant == "dense":
            order = self._dense(view, question, config.CONTEXT_MAX_CHUNKS)
        else:
            scores = {i: 0.1 * s for i, s in self._hybrid(view, question).items()}
            plan = "hybrid"
            if variant == "hybrid_graph":
                ents = self.linker.link(question)
                plan = route(question, ents)
                if plan != "hybrid":
                    gres = traverse(self.graph, plan, ents, view.docs)
                    sub = PLAN_SUBQUERY.get(plan)          # query decomposition: fetch the governing policy
                    if sub:
                        pol = self._hybrid(view, sub)
                        best = max(pol, key=pol.get)
                        scores[best] = scores.get(best, 0.0) + 0.8
                    for doc, hop in gres.docs.items():
                        bonus = 1.0 - 0.1 * (hop - 1)
                        for i in self.by_doc.get(doc, []):
                            scores[i] = scores.get(i, 0.0) + bonus
            order = [i for i, _ in sorted(scores.items(), key=lambda kv: -kv[1])]
        ranked = [self.chunks[i] for i in order]
        context = assemble(ranked)
        gpaths = gres.paths if gres else []
        ans = read(question, context, gpaths, self.graph)
        if not validate_citations(ans.citations, {c["doc_id"] for c in context}):
            ans = abstain("invalid_citation")
        ranked_docs = list(dict.fromkeys(c["doc_id"] for c in ranked))
        allowed = config.ROLES[role]
        exposed = any(c["access"] not in allowed for c in ranked + context)   # independent audit
        ms = (time.perf_counter() - t0) * 1000
        return QueryResult(
            question, role, variant, ans, plan, ranked_docs, [c["doc_id"] for c in context],
            [[dict(e) for e in p] for p in gpaths], ms,
            approx_tokens(question) + sum(approx_tokens(c["text"]) for c in context), exposed,
            {"graph": [render_path(self.graph, p) for p in gpaths], "reranker": self.reranker.backend,
             "embedder": self.dense.backend, "abstain_reason": ans.reason})
