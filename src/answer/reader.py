"""Offline extractive reader (deterministic, no API key). It answers ONLY from the
passages and graph paths it is given and abstains otherwise. An LLM reader (llm.py)
can replace it; both go through the same citation validation."""
import re
from dataclasses import dataclass, field

SVC = r"[A-Z][a-z]+-(?:Service|API|DB|Gateway|Cache|Worker)"
OWN_RE = re.compile(rf"(?P<name>{SVC}) \(SVC-\d+\) is owned by (?P<team>Team [A-Z][a-z]+)")
SD_RE = re.compile(rf"(?P<name>{SVC}) \(SVC-\d+\) is a Tier (?P<tier>\d) service written in (?P<lang>[A-Za-z]+)\.")
DEPS_RE = re.compile(r"Depends on: (?P<deps>.+?)\.\s*(?:\n|$)")
INC_RE = re.compile(rf"Affected service: (?P<name>{SVC}) \(SVC-\d+\)\. Status: (?P<status>\w+)\.")
INC_OWNER_RE = re.compile(r"Owner of affected service: (?P<team>Team [A-Z][a-z]+)\.")
RB_RE = re.compile(rf"Restart runbook for (?P<name>{SVC})\.\s*Step 1: (?P<step>[^\n]+?)\.\s*(?:\n|$)")
FO_RE = re.compile(rf"Failover procedure for (?P<name>{SVC}): Step 1: (?P<step>[^.]+)\.")
PM_RE = re.compile(r"Root cause of (?P<inc>INC-\d{3}): (?P<cause>[^.]+)\.")
POLICY_RE = re.compile(r"owner team of every direct dependency that currently has an open incident")
INC_ID = re.compile(r"INC-\d{3}")


@dataclass
class Answer:
    text: str
    abstained: bool = False
    citations: list = field(default_factory=list)
    reason: str = "ok"
    graph_path: list = field(default_factory=list)


def abstain(reason: str) -> Answer:
    return Answer("I can't answer that from the documents available to you.", True, [], reason)


def extract_facts(chunks):
    f = dict(owners={}, deps={}, sd={}, incs={}, rb={}, fo={}, pm={}, policy=None)
    for c in chunks:
        t, d = c["text"], c["doc_id"]
        for m in OWN_RE.finditer(t):
            f["owners"][m["name"]] = (m["team"], d)
        m = SD_RE.search(t)
        if m:
            f["sd"][m["name"]] = (m["tier"], m["lang"], d)
            dm = DEPS_RE.search(t)
            if dm:
                names = [] if dm["deps"].strip() == "none" else re.findall(SVC, dm["deps"])
                f["deps"][m["name"]] = (names, d)
        m = INC_RE.search(t)
        if m and d.startswith("INC-"):
            om = INC_OWNER_RE.search(t)
            f["incs"][d] = dict(name=m["name"], status=m["status"], owner=om["team"] if om else None)
        for m in RB_RE.finditer(t):
            f["rb"][m["name"]] = (m["step"], d)
        for m in FO_RE.finditer(t):
            f["fo"][m["name"]] = (m["step"], d)
        for m in PM_RE.finditer(t):
            f["pm"][m["inc"]] = (m["cause"], d)
        if POLICY_RE.search(t):
            f["policy"] = d
    return f


def read(question: str, chunks: list[dict], graph_paths=None, graph=None) -> Answer:
    f = extract_facts(chunks)
    q, ql = question, question.lower()
    names = re.findall(SVC, q)
    incs = INC_ID.findall(q.upper())
    gp = graph_paths or []

    if re.search(r"approv|sign[- ]?off", ql):
        if f["policy"] is None:
            return abstain("policy_not_retrieved")
        if not names:
            return abstain("no_entity")
        x = names[0]
        if gp:   # graph mode: use relationship paths + their provenance
            lines, cites, paths, teams = [], [f["policy"]], [], []
            for p in gp:
                dep, inc, team = graph.nodes[p[0]["dst"]]["name"], p[1]["src"], graph.nodes[p[2]["dst"]]["name"]
                teams.append(team)
                lines.append(f"{team} (owner of {dep}, which has open incident {inc})")
                cites += [e["doc"] for e in p]
                paths.append(p)
            return Answer(f"Releasing {x} needs approval from " + "; ".join(dict.fromkeys(lines)) + ".",
                          citations=list(dict.fromkeys(cites)), graph_path=paths)
        if x not in f["deps"]:
            return abstain("dependencies_not_retrieved")
        dep_names, sd_doc = f["deps"][x]
        lines, cites = [], [f["policy"], sd_doc]
        for dep in dep_names:
            for inc_id, inc in f["incs"].items():
                if inc["name"] == dep and inc["status"] == "open":
                    if dep not in f["owners"]:
                        return abstain("owner_not_retrieved")
                    team, od = f["owners"][dep]
                    lines.append(f"{team} (owner of {dep}, which has open incident {inc_id})")
                    cites += [inc_id, od]
        if not lines:
            return abstain("no_open_incident_evidence")
        return Answer(f"Releasing {x} needs approval from " + "; ".join(dict.fromkeys(lines)) + ".", citations=list(dict.fromkeys(cites)))

    if "root cause" in ql and incs:
        if incs[0] in f["pm"]:
            cause, d = f["pm"][incs[0]]
            return Answer(f"The root cause of {incs[0]} was {cause}.", citations=[d])
        return abstain("insufficient_evidence")
    if "failover" in ql and names:
        if names[0] in f["fo"]:
            step, d = f["fo"][names[0]]
            return Answer(f"Failover for {names[0]}: Step 1: {step}.", citations=[d])
        return abstain("insufficient_evidence")
    if incs and re.search(r"\bown|responsible|maintain", ql):
        inc = incs[0]
        if gp:
            p = gp[0]
            team = graph.nodes[p[-1]["dst"]]["name"]
            return Answer(f"{inc} affected {graph.nodes[p[0]['dst']]['name']}, which is owned by {team}.",
                          citations=list(dict.fromkeys(e["doc"] for e in p)), graph_path=[p])
        if inc not in f["incs"]:
            return abstain("incident_not_retrieved")
        rec = f["incs"][inc]
        if rec["owner"]:
            return Answer(f"{inc} affected {rec['name']}, which is owned by {rec['owner']}.", citations=[inc])
        if rec["name"] in f["owners"]:
            team, od = f["owners"][rec["name"]]
            return Answer(f"{inc} affected {rec['name']}, which is owned by {team}.", citations=[inc, od])
        return abstain("owner_not_retrieved")
    if re.search(r"first step|restart", ql) and names:
        if names[0] in f["rb"]:
            step, d = f["rb"][names[0]]
            return Answer(f"Step 1 of the {names[0]} restart runbook: {step}.", citations=[d])
        return abstain("insufficient_evidence")
    if re.search(r"language|written in|programming", ql) and names:
        if names[0] in f["sd"]:
            _, lang, d = f["sd"][names[0]]
            return Answer(f"{names[0]} is written in {lang}.", citations=[d])
        return abstain("insufficient_evidence")
    if re.search(r"\btier\b", ql) and names:
        if names[0] in f["sd"]:
            tier, _, d = f["sd"][names[0]]
            return Answer(f"{names[0]} is a Tier {tier} service.", citations=[d])
        return abstain("insufficient_evidence")
    if re.search(r"\bown|responsible for|maintain", ql) and names:
        if names[0] in f["owners"]:
            team, d = f["owners"][names[0]]
            return Answer(f"{names[0]} is owned by {team}.", citations=[d])
        return abstain("insufficient_evidence")
    return abstain("unsupported_question_type")


def validate_citations(citations: list[str], context_doc_ids: set[str]) -> bool:
    """Reject any answer citing a doc that was not in the retrieved context."""
    return all(c in context_doc_ids for c in citations)
