"""Reproducible evaluation:  python -m eval.run_eval --split dev
The held-out test split needs --final (look at it once, after tuning on dev)."""
import argparse, json, sys
from collections import defaultdict
from pathlib import Path

from eval.metrics import citation_precision, is_correct, mean, mrr, p95, recall_at_k
from src import config
from src.retrieve.engine import VARIANTS, Engine

RES = Path(__file__).parent / "results"


def load(split):
    return [json.loads(l) for l in open(config.DATA / "eval" / f"questions_{split}.jsonl")]


def run(engine, qs, variants=VARIANTS):
    engine.query("warm up", "engineer", "hybrid_graph")
    rows = []
    for q in qs:
        for v in variants:
            r = engine.query(q["question"], q["role"], v)
            answerable = q["expect"] == "answer"
            rows.append(dict(
                qid=q["id"], variant=v, category=q["category"], group=q["group"], tags=q["tags"], role=q["role"], expect=q["expect"],
                correct=is_correct(q, r.answer), abstained=r.answer.abstained, reason=r.answer.reason,
                recall5=recall_at_k(q["gold_evidence"], r.ranked_docs) if answerable else None,
                mrr=mrr(q["gold_evidence"], r.ranked_docs) if answerable else None,
                cit_prec=citation_precision(q["gold_evidence"], r.answer.citations) if answerable and not r.answer.abstained else None,
                exposed=r.unauthorized_exposure, latency_ms=r.latency_ms, tokens=r.tokens, route=r.route,
                answer=r.answer.text, citations=r.answer.citations, top5=r.ranked_docs[:5], gold=q["gold_evidence"], question=q["question"],
                gold_answer=q["gold_answer"]))
    return rows


def summarize(rows):
    out = {}
    for v in VARIANTS:
        rs = [r for r in rows if r["variant"] == v]
        ans = [r for r in rs if r["expect"] == "answer"]
        multi = [r for r in rs if r["category"] == "multi_hop"]
        single = [r for r in rs if r["category"] == "single_hop"]
        abst = [r for r in rs if r["expect"] == "abstain"]
        unans = [r for r in rs if r["category"] == "unanswerable"]
        out[v] = {
            "n": len(rs),
            "recall@5": mean(r["recall5"] for r in ans), "mrr": mean(r["mrr"] for r in ans),
            "single_hop_correct": mean(r["correct"] for r in single), "multi_hop_correct": mean(r["correct"] for r in multi),
            "citation_precision": mean(r["cit_prec"] for r in ans),
            "abstention_correct": mean(r["correct"] for r in abst),
            "unanswerable_abstention": mean(r["correct"] for r in unans),
            "unauthorized_exposures": sum(r["exposed"] for r in rs),
            "p95_latency_ms": p95([r["latency_ms"] for r in rs]), "mean_tokens": mean(r["tokens"] for r in rs),
            "multi_hop_recall@5": mean(r["recall5"] for r in multi),
            "graph_needed_correct": mean(r["correct"] for r in rs if "graph_needed" in r["tags"]),
            "graph_unnecessary_correct": mean(r["correct"] for r in rs if "graph_unnecessary" in r["tags"]),
            "graph_failure_correct": mean(r["correct"] for r in rs if "graph_failure" in r["tags"]),
            "graph_unnecessary_mean_tokens": mean(r["tokens"] for r in rs if "graph_unnecessary" in r["tags"]),
            "graph_unnecessary_cit_prec": mean(r["cit_prec"] for r in rs if "graph_unnecessary" in r["tags"]),
        }
    return out


def fmt(x, pct=False, nd=2):
    if x is None:
        return "n/a"
    return f"{x*100:.0f}%" if pct else f"{x:.{nd}f}"


def report(split, summ, rows) -> str:
    cols = [("Recall@5", "recall@5", 1), ("MRR", "mrr", 0), ("Single-hop correct", "single_hop_correct", 1),
            ("Multi-hop correct", "multi_hop_correct", 1), ("Multi-hop Recall@5", "multi_hop_recall@5", 1),
            ("Citation precision", "citation_precision", 1), ("Abstention correct", "abstention_correct", 1),
            ("Unauthorized exposures", "unauthorized_exposures", None), ("p95 latency (ms)", "p95_latency_ms", None),
            ("Mean tokens", "mean_tokens", None)]
    md = [f"# Evaluation report ({split} split, {len({r['qid'] for r in rows})} questions)\n",
          "| Metric | " + " | ".join(VARIANTS) + " |", "|---|" + "---|" * len(VARIANTS)]
    for label, key, pct in cols:
        cells = []
        for v in VARIANTS:
            x = summ[v][key]
            cells.append(str(x) if pct is None and key == "unauthorized_exposures" else (fmt(x, True) if pct else fmt(x, False, 1 if pct is None else 2)))
        md.append(f"| {label} | " + " | ".join(cells) + " |")
    md += ["", "## Graph slices (answer correctness)\n", "| Slice | " + " | ".join(VARIANTS) + " |", "|---|" + "---|" * len(VARIANTS)]
    for label, key in [("graph_needed (multi-hop, evidence spread over docs)", "graph_needed_correct"),
                       ("graph_unnecessary (one doc is enough)", "graph_unnecessary_correct"),
                       ("graph_failure (stale catalogue edge)", "graph_failure_correct")]:
        md.append(f"| {label} | " + " | ".join(fmt(summ[v][key], True) for v in VARIANTS) + " |")
    md += ["", "Graph-unnecessary slice cost: mean tokens / citation precision\n", "| | " + " | ".join(VARIANTS) + " |", "|---|" + "---|" * len(VARIANTS),
           "| mean tokens | " + " | ".join(fmt(summ[v]["graph_unnecessary_mean_tokens"], False, 0) for v in VARIANTS) + " |",
           "| citation precision | " + " | ".join(fmt(summ[v]["graph_unnecessary_cit_prec"], True) for v in VARIANTS) + " |"]
    md += ["", "## Failed questions (all variants)\n"]
    for r in rows:
        if not r["correct"]:
            md.append(f"- **{r['qid']}** [{r['variant']}, {r['group']}] {r['question']}\n  - got: {r['answer']} (reason: {r['reason']})\n  - expected: {r['gold_answer'] or 'abstain'}; gold evidence {r['gold']}; top5 {r['top5']}")
    return "\n".join(md) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "test"], default="dev")
    ap.add_argument("--final", action="store_true", help="required for the held-out test split")
    a = ap.parse_args()
    if a.split == "test" and not a.final:
        sys.exit("The test split is held out. Tune on dev; pass --final for the one final run.")
    engine = Engine()
    rows = run(engine, load(a.split))
    summ = summarize(rows)
    RES.mkdir(exist_ok=True)
    (RES / f"{a.split}_summary.json").write_text(json.dumps(summ, indent=1))
    (RES / f"{a.split}_per_question.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    md = report(a.split, summ, rows)
    (RES / f"{a.split}_report.md").write_text(md)
    print(md.split("## Failed")[0])


if __name__ == "__main__":
    main()
