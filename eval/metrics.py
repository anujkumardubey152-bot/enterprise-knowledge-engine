import re
import numpy as np


def is_correct(q: dict, ans) -> bool:
    if q["expect"] == "abstain":
        return ans.abstained
    if ans.abstained:
        return False
    text, gold, mode = ans.text, q["gold_answer"], q["answer_match"]
    if mode == "teams":
        return set(re.findall(r"Team [A-Z][a-z]+", text)) == set(gold)
    if mode == "word":
        return all(re.search(r"\b" + re.escape(g) + r"\b", text) for g in gold)
    return all(g.lower() in text.lower() for g in gold)


def recall_at_k(gold, ranked, k=5):
    return len(set(gold) & set(ranked[:k])) / len(gold) if gold else None


def mrr(gold, ranked):
    for r, d in enumerate(ranked, 1):
        if d in gold:
            return 1.0 / r
    return 0.0


def citation_precision(gold, cited):
    return len(set(cited) & set(gold)) / len(cited) if cited else None


def mean(xs):
    xs = [x for x in xs if x is not None]
    return float(np.mean(xs)) if xs else None


def p95(xs):
    return float(np.percentile(xs, 95)) if xs else None
