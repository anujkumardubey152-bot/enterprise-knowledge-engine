import hashlib, json, time, uuid
from collections import OrderedDict
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from src import config

app = FastAPI(title="Enterprise Knowledge Intelligence Engine", version="1.0")
_engine = None
_traces: "OrderedDict[str, dict]" = OrderedDict()


def get_engine():
    global _engine
    if _engine is None:
        from src.retrieve.engine import Engine
        _engine = Engine()
    return _engine


class QueryIn(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    # Demo only: the role is self-declared. In production derive it from an authenticated token.
    role: Literal["engineer", "sre_lead"] = "engineer"
    variant: Literal["dense", "hybrid", "hybrid_graph"] = "hybrid_graph"


@app.middleware("http")
async def timing(request: Request, call_next):
    t0 = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Process-Time-Ms"] = f"{(time.perf_counter() - t0) * 1000:.1f}"
    return response


@app.get("/health")
def health():
    e = get_engine()
    return {"status": "ok", "chunks": len(e.chunks), "graph_edges": e.graph.number_of_edges(),
            "embedder": e.dense.backend, "reranker": e.reranker.backend}


@app.post("/query")
def query(body: QueryIn):
    trace_id = uuid.uuid4().hex[:12]
    try:
        r = get_engine().query(body.question, body.role, body.variant)
    except Exception as exc:  # never leak internals to the caller
        _log({"trace_id": trace_id, "error": type(exc).__name__})
        raise HTTPException(status_code=500, detail=f"internal error (trace {trace_id})")
    out = {"trace_id": trace_id, "answer": r.answer.text, "abstained": r.answer.abstained, "citations": r.answer.citations,
           "graph_path": r.trace["graph"], "route": r.route, "role": r.role, "variant": r.variant,
           "latency_ms": round(r.latency_ms, 2), "approx_tokens": r.tokens}
    _traces[trace_id] = {**out, "context_docs": r.context_docs, "ranked_docs": r.ranked_docs[:10],
                         "abstain_reason": r.answer.reason, "embedder": r.trace["embedder"], "reranker": r.trace["reranker"]}
    while len(_traces) > 200:
        _traces.popitem(last=False)
    # log metadata only - never the raw question text
    _log({"trace_id": trace_id, "variant": r.variant, "role": r.role, "route": r.route, "latency_ms": round(r.latency_ms, 2),
          "tokens": r.tokens, "abstained": r.answer.abstained, "reason": r.answer.reason,
          "q_sha1": hashlib.sha1(body.question.encode()).hexdigest()[:10], "q_len": len(body.question)})
    return out


@app.get("/trace/{trace_id}")
def trace(trace_id: str):
    if trace_id not in _traces:
        raise HTTPException(404, "unknown or expired trace id")
    return _traces[trace_id]


def _log(rec: dict):
    config.LOGS.mkdir(exist_ok=True)
    with open(config.LOGS / "queries.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")


PAGE = """<!doctype html><meta charset=utf-8><title>Knowledge Engine</title>
<style>body{font:15px system-ui;max-width:760px;margin:2rem auto;padding:0 1rem}input,select,button{font:inherit;padding:.4rem}
#q{width:100%;box-sizing:border-box}pre{background:#f4f4f4;padding:.7rem;white-space:pre-wrap}.abs{color:#a40}</style>
<h2>Enterprise Knowledge Intelligence Engine</h2>
<input id=q value="Who must approve a release of Inventory-Service?">
<p><select id=role><option>engineer</option><option>sre_lead</option></select>
<select id=variant><option>hybrid_graph</option><option>hybrid</option><option>dense</option></select>
<button onclick=ask()>Ask</button></p><div id=out></div>
<script>async function ask(){const r=await fetch('/query',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({question:q.value,role:role.value,variant:variant.value})});const d=await r.json();
out.innerHTML=r.ok?`<p class="${d.abstained?'abs':''}"><b>${d.answer}</b></p><p>Citations: ${d.citations.join(', ')||'-'}</p>
<p>Route: ${d.route} &middot; ${d.latency_ms} ms &middot; ~${d.approx_tokens} tokens &middot; trace ${d.trace_id}</p>
<pre>${d.graph_path.join('\\n')||'(no graph path)'}</pre>`:`<pre>${JSON.stringify(d)}</pre>`}</script>"""


@app.get("/", response_class=HTMLResponse)
def ui():
    return PAGE
