"""Knowledge graph: 3 entity types (Service, Team, Incident), 3 relationship types.

  Service -DEPENDS_ON-> Service   (catalog: dependencies.csv)
  Service -OWNED_BY->   Team      (catalog: services.csv)
  Incident -AFFECTED->  Service   (EXTRACTED from incident notes)

Every edge carries provenance: `doc` (the document that supports it) and `source`.
"""
import csv, json, re
from pathlib import Path

import networkx as nx

SVC = r"[A-Z][a-z]+-(?:Service|API|DB|Gateway|Cache|Worker)"
INC_RE = re.compile(rf"Affected service: (?P<name>{SVC}) \((?P<sid>SVC-\d+)\)\. Status: (?P<status>\w+)\. Severity: (?P<sev>SEV\d)")


def doc_for(prefix: str, svc_id: str) -> str:
    return f"{prefix}-{svc_id.split('-')[1]}"


def build_graph(catalog_dir: Path, docs: list[dict]) -> nx.MultiDiGraph:
    g = nx.MultiDiGraph()
    teams = {}
    with open(catalog_dir / "teams.csv") as f:
        for r in csv.DictReader(f):
            teams[r["team_id"]] = r["name"]
            g.add_node(r["team_id"], type="team", name=f"Team {r['name']}")
    with open(catalog_dir / "services.csv") as f:
        for r in csv.DictReader(f):
            g.add_node(r["service_id"], type="service", name=r["name"], tier=int(r["tier"]), language=r["language"])
            g.add_edge(r["service_id"], r["team_id"], rel="OWNED_BY", doc=doc_for("OWN", r["service_id"]), source="catalog:services.csv")
    with open(catalog_dir / "dependencies.csv") as f:
        for r in csv.DictReader(f):
            g.add_edge(r["src_id"], r["dst_id"], rel="DEPENDS_ON", doc=doc_for("SD", r["src_id"]), source="catalog:dependencies.csv")
    for d in docs:                      # relation extraction from incident notes
        if d["meta"]["type"] != "incident":
            continue
        m = INC_RE.search(d["body"])
        if not m or m["sid"] not in g:
            continue
        inc = d["meta"]["id"]
        g.add_node(inc, type="incident", name=inc, status=m["status"], severity=m["sev"])
        g.add_edge(inc, m["sid"], rel="AFFECTED", doc=inc, source=f"extracted:{inc}")
    return g


def save_graph(g: nx.MultiDiGraph, path: Path):
    data = {"nodes": [{"id": n, **a} for n, a in g.nodes(data=True)],
            "edges": [{"src": u, "dst": v, **a} for u, v, a in g.edges(data=True)]}
    path.write_text(json.dumps(data, indent=1))


def load_graph(path: Path) -> nx.MultiDiGraph:
    data = json.loads(path.read_text())
    g = nx.MultiDiGraph()
    for n in data["nodes"]:
        n = dict(n); g.add_node(n.pop("id"), **n)
    for e in data["edges"]:
        e = dict(e); g.add_edge(e.pop("src"), e.pop("dst"), **e)
    return g
