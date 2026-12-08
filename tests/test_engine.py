import json

from eval.metrics import is_correct
from eval.run_eval import load, run, summarize
from src import config
from src.answer.reader import validate_citations
from src.ingest.build import chunk_body, load_docs
from src.retrieve.fusion import rrf


def test_rrf_rewards_agreement():
    s = rrf([[1, 2, 3], [3, 2, 9]])
    assert max(s, key=s.get) in (2, 3) and s[2] > s[1]


def test_ingest_is_deterministic_and_ids_unique():
    a = [d["meta"]["id"] for d in load_docs()]
    b = [d["meta"]["id"] for d in load_docs()]
    assert a == b and len(a) == len(set(a)) and 120 <= len(a) <= 200


def test_chunking_respects_limit():
    body = "\n\n".join(["word " * 70] * 3)
    assert len(chunk_body(body, 120)) == 3


def test_citation_validation_rejects_unseen_doc():
    assert validate_citations(["A"], {"A", "B"}) and not validate_citations(["A", "Z"], {"A", "B"})


def test_planted_multihop_needs_graph(engine):
    q = "Who must approve a release of Inventory-Service?"
    g = engine.query(q, "engineer", "hybrid_graph")
    h = engine.query(q, "engineer", "hybrid")
    assert not g.answer.abstained and "Team Identity" in g.answer.text
    assert g.trace["graph"] and all("-" in p for p in g.trace["graph"])   # relationship path is returned
    assert h.answer.abstained                                              # plain hybrid lacks the chain


def test_zero_unauthorized_exposure(engine):
    qs = [q for q in load("dev") + load("test") if q["category"] == "permission_restricted" and q["role"] == "engineer"]
    assert qs
    for q in qs:
        for v in ("dense", "hybrid", "hybrid_graph"):
            r = engine.query(q["question"], "engineer", v)
            assert not r.unauthorized_exposure and r.answer.abstained
            assert not any(d.startswith("PM-") or d in q["gold_evidence"] for d in r.ranked_docs)


def test_sre_lead_can_read_restricted(engine):
    r = engine.query("What was the root cause of INC-015?", "sre_lead", "hybrid_graph")
    assert not r.answer.abstained and r.answer.citations[0].startswith("PM-")


def test_answers_only_cite_context(engine):
    for q in load("dev"):
        r = engine.query(q["question"], q["role"], "hybrid_graph")
        assert validate_citations(r.answer.citations, set(r.context_docs))


def test_regression_dev_floor(engine):
    s = summarize(run(engine, load("dev")))["hybrid_graph"]
    assert s["multi_hop_correct"] >= 0.8 and s["single_hop_correct"] >= 0.95
    assert s["abstention_correct"] == 1.0 and s["unauthorized_exposures"] == 0
