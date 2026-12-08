import re
from dataclasses import dataclass, field

SVC = r"[A-Z][a-z]+-(?:Service|API|DB|Gateway|Cache|Worker)"


@dataclass
class Entities:
    services: list = field(default_factory=list)    # SVC ids in order of appearance
    incidents: list = field(default_factory=list)   # INC ids that exist in the graph
    unknown_services: list = field(default_factory=list)


class EntityLinker:
    def __init__(self, graph):
        self.graph = graph
        self.names = {a["name"].lower(): n for n, a in graph.nodes(data=True) if a["type"] == "service"}

    def link(self, question: str) -> Entities:
        ql = question.lower()
        hits = []
        for name, nid in self.names.items():
            m = re.search(r"\b" + re.escape(name) + r"\b", ql)
            if m:
                hits.append((m.start(), nid))
        for m in re.finditer(r"\bsvc-\d{3}\b", ql):
            nid = m.group(0).upper()
            if nid in self.graph:
                hits.append((m.start(), nid))
        services = []
        for _, nid in sorted(hits):
            if nid not in services:
                services.append(nid)
        incidents = [i for i in dict.fromkeys(re.findall(r"INC-\d{3}", question.upper())) if i in self.graph]
        unknown = [n for n in re.findall(SVC, question) if n.lower() not in self.names]
        return Entities(services, incidents, unknown)
