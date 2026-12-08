"""Repeatable ingestion:  python -m src.ingest.build

docs (markdown + front-matter) -> chunks with stable IDs -> manifest (versions/hashes)
-> dense index -> knowledge graph.  Output goes to artifacts/.
"""
import hashlib, json, re, sys
from pathlib import Path

from src.config import ART, DATA
from src.index.dense import DenseIndex
from src.index.graph import build_graph, save_graph

FM = re.compile(r"\A---\n(.*?)\n---\n(.*)\Z", re.S)


def parse_doc(path: Path) -> dict:
    m = FM.match(path.read_text(encoding="utf-8"))
    if not m:
        raise ValueError(f"{path}: missing front-matter")
    meta = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(":")
        meta[k.strip()] = v.strip()
    for req in ("id", "type", "access", "version"):
        if req not in meta:
            raise ValueError(f"{path}: front-matter lacks '{req}'")
    return {"meta": meta, "body": m.group(2).strip(), "path": str(path.relative_to(DATA))}


def chunk_body(body: str, max_words: int = 120) -> list[str]:
    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    chunks, cur, n = [], [], 0
    for p in paras:
        w = len(p.split())
        if cur and n + w > max_words:
            chunks.append("\n".join(cur)); cur, n = [], 0
        cur.append(p); n += w
    if cur:
        chunks.append("\n".join(cur))
    return chunks


def load_docs(data_dir: Path = DATA) -> list[dict]:
    docs = [parse_doc(p) for p in sorted((data_dir / "docs").rglob("*.md"))]
    ids = [d["meta"]["id"] for d in docs]
    assert len(ids) == len(set(ids)), "duplicate document IDs"
    return sorted(docs, key=lambda d: d["meta"]["id"])


def build(data_dir: Path = DATA, art_dir: Path = ART) -> dict:
    art_dir.mkdir(parents=True, exist_ok=True)
    docs = load_docs(data_dir)
    old = {}
    if (art_dir / "manifest.json").exists():
        old = json.loads((art_dir / "manifest.json").read_text())
    chunks, manifest = [], {}
    for d in docs:
        m = d["meta"]
        sha = hashlib.sha1(d["body"].encode()).hexdigest()[:10]
        parts = chunk_body(d["body"])
        manifest[m["id"]] = {"version": int(m["version"]), "sha": sha, "access": m["access"], "type": m["type"],
                             "path": d["path"], "chunks": len(parts)}
        for i, text in enumerate(parts):
            chunks.append({"chunk_id": f"{m['id']}#{i}", "doc_id": m["id"], "doc_type": m["type"], "access": m["access"],
                           "version": int(m["version"]), "title": m.get("title", m["id"]), "text": text})
    changed = [k for k, v in manifest.items() if old.get(k, {}).get("sha") != v["sha"]]
    removed = [k for k in old if k not in manifest]
    (art_dir / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True))
    with open(art_dir / "chunks.jsonl", "w") as f:
        for c in chunks:
            f.write(json.dumps(c) + "\n")
    dense = DenseIndex.build([c["text"] for c in chunks])
    dense.save(art_dir)
    graph = build_graph(data_dir / "catalog", docs)
    save_graph(graph, art_dir / "graph.json")
    stats = {"docs": len(docs), "chunks": len(chunks), "changed_docs": len(changed), "removed_docs": len(removed),
             "graph_nodes": graph.number_of_nodes(), "graph_edges": graph.number_of_edges(), "embedder": dense.backend}
    print(json.dumps(stats))
    return stats


if __name__ == "__main__":
    build()
