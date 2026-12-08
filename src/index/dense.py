"""Dense index. Uses sentence-transformers when available; otherwise an LSA
(TF-IDF + truncated SVD) fallback so the project runs offline and is reproducible."""
import json
from pathlib import Path

import numpy as np

from src import config
from src.common import tokenize


class DenseIndex:
    def __init__(self, backend, matrix, model_name=None, lsa=None):
        self.backend, self.matrix, self.model_name, self._lsa, self._st = backend, matrix, model_name, lsa, None

    # ---- build / persist -------------------------------------------------------
    @classmethod
    def build(cls, texts):
        if config.EMBEDDER in ("auto", "sbert"):
            try:
                from sentence_transformers import SentenceTransformer
                model = SentenceTransformer(config.EMBED_MODEL)
                mat = np.asarray(model.encode(texts, normalize_embeddings=True), dtype="float32")
                idx = cls("sbert", mat, config.EMBED_MODEL)
                idx._st = model
                return idx
            except Exception as e:  # not installed / no network
                if config.EMBEDDER == "sbert":
                    raise
                print(f"[dense] sentence-transformers unavailable ({type(e).__name__}); using LSA fallback", flush=True)
        from sklearn.decomposition import TruncatedSVD
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.preprocessing import normalize
        vec = TfidfVectorizer(tokenizer=tokenize, lowercase=False, token_pattern=None, sublinear_tf=True)
        x = vec.fit_transform(texts)
        svd = TruncatedSVD(n_components=min(48, x.shape[1] - 1, x.shape[0] - 1), random_state=0)
        mat = normalize(svd.fit_transform(x)).astype("float32")
        return cls("lsa", mat, None, (vec, svd))

    def save(self, art: Path):
        np.save(art / "dense.npy", self.matrix)
        (art / "dense_meta.json").write_text(json.dumps({"backend": self.backend, "model": self.model_name}))
        if self._lsa:
            import joblib
            joblib.dump(self._lsa, art / "lsa.joblib")

    @classmethod
    def load(cls, art: Path):
        meta = json.loads((art / "dense_meta.json").read_text())
        mat = np.load(art / "dense.npy")
        if meta["backend"] == "lsa":
            import joblib
            return cls("lsa", mat, None, joblib.load(art / "lsa.joblib"))
        return cls("sbert", mat, meta["model"])

    # ---- query -----------------------------------------------------------------
    def encode_query(self, q: str) -> np.ndarray:
        if self.backend == "sbert":
            if self._st is None:
                from sentence_transformers import SentenceTransformer
                self._st = SentenceTransformer(self.model_name)
            return np.asarray(self._st.encode([q], normalize_embeddings=True)[0], dtype="float32")
        from sklearn.preprocessing import normalize
        vec, svd = self._lsa
        return normalize(svd.transform(vec.transform([q])))[0].astype("float32")
