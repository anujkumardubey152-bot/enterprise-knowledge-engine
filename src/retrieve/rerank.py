"""Reranker. Cross-encoder if RERANK_MODEL is set and loadable, else a lexical-coverage fallback."""
from src import config
from src.common import tokenize


class Reranker:
    def __init__(self):
        self.ce = None
        if config.RERANK_MODEL:
            try:
                from sentence_transformers import CrossEncoder
                self.ce = CrossEncoder(config.RERANK_MODEL)
            except Exception as e:
                print(f"[rerank] cross-encoder unavailable ({type(e).__name__}); using lexical fallback", flush=True)
        self.backend = "cross-encoder" if self.ce else "lexical"

    def score(self, query: str, texts: list[str]) -> list[float]:
        if self.ce:
            raw = [float(s) for s in self.ce.predict([(query, t) for t in texts])]
            lo, hi = min(raw), max(raw)
            return [(s - lo) / (hi - lo + 1e-9) for s in raw]
        q = set(tokenize(query))
        if not q:
            return [0.0] * len(texts)
        return [len(q & set(tokenize(t))) / len(q) for t in texts]
