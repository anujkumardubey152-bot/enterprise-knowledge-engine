"""Bounded, access-aware graph traversal. Returns relationship paths with provenance."""
from dataclasses import dataclass, field

from src.config import MAX_HOPS


@dataclass
class GraphResult:
    plan: str
    paths: list = field(default_factory=list)   # each path = list of edge dicts
    docs: dict = field(default_factory=dict)    # doc_id -> min hop


def _edge(g, u, v, rel):
    for d in (g.get_edge_data(u, v) or {}).values():
        if d["rel"] == rel:
            return {"src": u, "rel": rel, "dst": v, "doc": d["doc"], "source": d["source"]}
    return None


def _out(g, u, rel):
    return [v for _, v, d in g.out_edges(u, data=True) if d["rel"] == rel]


def _in(g, v, rel):
    return [u for u, _, d in g.in_edges(v, data=True) if d["rel"] == rel]


def render_path(g, path) -> str:
    nm = lambda n: g.nodes[n]["name"]
    parts = []
    for e in path:
        arrow = f"{nm(e['src'])} -{e['rel']}-> {nm(e['dst'])}"
        if e["rel"] == "AFFECTED":
            arrow += f" [{g.nodes[e['src']].get('status')}]"
        parts.append(arrow)
    return "; ".join(parts)


def traverse(g, plan: str, ents, allowed_docs: set, max_hops: int = MAX_HOPS) -> GraphResult:
    res = GraphResult(plan)
    paths = []
    if plan == "approval_path" and ents.services:
        x = ents.services[0]
        for dep in _out(g, x, "DEPENDS_ON"):                       # hop 1
            dep_edge = _edge(g, x, dep, "DEPENDS_ON")
            for inc in _in(g, dep, "AFFECTED"):                    # hop 2
                if g.nodes[inc].get("status") != "open":
                    continue
                for team in _out(g, dep, "OWNED_BY"):              # hop 2
                    paths.append([dep_edge, _edge(g, inc, dep, "AFFECTED"), _edge(g, dep, team, "OWNED_BY")])
    elif plan == "incident_owner" and ents.incidents:
        inc = ents.incidents[0]
        for svc in _out(g, inc, "AFFECTED"):                       # hop 1
            for team in _out(g, svc, "OWNED_BY"):                  # hop 2
                paths.append([_edge(g, inc, svc, "AFFECTED"), _edge(g, svc, team, "OWNED_BY")])
    elif plan == "neighborhood" and ents.services:
        frontier, seen = [ents.services[0]], {ents.services[0]}
        for hop in range(1, min(max_hops, 2) + 1):                 # bounded BFS
            nxt = []
            for u in frontier:
                for v in _out(g, u, "DEPENDS_ON"):
                    paths.append([_edge(g, u, v, "DEPENDS_ON")])
                    if v not in seen:
                        seen.add(v); nxt.append(v)
            frontier = nxt
        for u in seen:
            for t in _out(g, u, "OWNED_BY"):
                paths.append([_edge(g, u, t, "OWNED_BY")])
    # access-aware: drop any path whose supporting document the role may not read
    for p in paths:
        if all(e["doc"] in allowed_docs for e in p) and len(p) <= max_hops:
            res.paths.append(p)
            for hop, e in enumerate(p, 1):
                res.docs[e["doc"]] = min(res.docs.get(e["doc"], 99), 1 if e["rel"] == "DEPENDS_ON" or hop == 1 else 2)
    return res
