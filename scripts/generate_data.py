"""Deterministic synthetic corpus + labelled question generator.

    python -m scripts.generate_data

Writes data/catalog/*.csv, data/docs/**/*.md and data/eval/questions_{dev,test}.jsonl.
The multi-hop evidence is planted on purpose: the facts needed for one answer live in
separate documents that do not share keywords with the question.
"""
import csv, json, random, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SEED = 7

TEAMS = ["Identity", "Payments", "Commerce", "Fulfilment", "Messaging", "Data"]
TEAM_BLURB = {
    "Identity": "authentication, sessions and user profiles",
    "Payments": "money movement, ledgers and fraud screening",
    "Commerce": "catalogue, pricing, carts and orders",
    "Fulfilment": "stock, shipping and parcel tracking",
    "Messaging": "email, SMS and push notifications",
    "Data": "search, analytics and reporting",
}
# order is topological: a service may only depend on services listed before it
SERVICES = [
    ("Auth-Service", "Identity", "validates API tokens and issues short-lived sessions"),
    ("Ledger-DB", "Payments", "stores the double-entry ledger for all money movements"),
    ("Session-Cache", "Identity", "keeps hot session state in memory"),
    ("Audit-Service", "Identity", "records security-relevant events for compliance"),
    ("Profile-Service", "Identity", "serves customer profile and preference data"),
    ("Catalog-API", "Commerce", "exposes product listings and attributes"),
    ("Inventory-Service", "Fulfilment", "tracks stock levels per warehouse"),
    ("Pricing-Service", "Commerce", "computes list prices and discounts"),
    ("Promo-Service", "Commerce", "evaluates coupon and campaign eligibility"),
    ("Fraud-Service", "Payments", "scores transactions for fraud risk"),
    ("Payments-API", "Payments", "accepts and routes customer payment requests"),
    ("Billing-Service", "Payments", "creates invoices and recurring charges"),
    ("Invoice-Worker", "Payments", "renders and emails invoice documents"),
    ("Cart-Service", "Commerce", "holds shopping cart contents"),
    ("Orders-Service", "Commerce", "owns the order lifecycle from placement to closure"),
    ("Checkout-API", "Commerce", "orchestrates the checkout flow"),
    ("Shipping-Service", "Fulfilment", "books carriers and prints labels"),
    ("Tracking-API", "Fulfilment", "exposes parcel tracking events"),
    ("Email-Gateway", "Messaging", "sends transactional email through the provider"),
    ("SMS-Gateway", "Messaging", "sends text messages through the provider"),
    ("Notification-Service", "Messaging", "decides which channel a notification uses"),
    ("Search-Service", "Data", "serves full-text product search"),
    ("Analytics-Service", "Data", "ingests clickstream events"),
    ("Reporting-API", "Data", "serves scheduled business reports"),
]
LANGS = ["Go", "Python", "Java", "JavaScript", "Rust", "Kotlin"]
SYMPTOMS = [
    "Elevated 5xx error rate", "Slow response times", "Intermittent timeouts",
    "Stale data returned to clients", "Queue backlog growing", "Failed health checks after deploy",
    "Duplicate events delivered", "Connection resets under load",
]
CAUSES = [
    "an expired mTLS certificate on the sidecar proxy",
    "a misconfigured connection-pool limit of 20",
    "a stuck leader election after a network partition",
    "an unbounded retry loop in the client library",
    "a schema migration that locked the orders table",
    "a memory leak in the JSON serializer",
    "a DNS TTL of 24 hours left over from a failover test",
    "a cache stampede after a key-prefix change",
    "a clock skew of 40 seconds between nodes",
    "a missing index on the lookup column",
    "an autoscaler cooldown that was too long",
    "a feature flag enabled for 100 percent of traffic",
]
SVC_NUM = lambda i: f"{i:03d}"


def write(path: Path, meta: dict, body: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    head = "\n".join(f"{k}: {v}" for k, v in meta.items())
    path.write_text(f"---\n{head}\n---\n{body.strip()}\n", encoding="utf-8")


def plan(attempt):
    """Pick dependencies/incidents until the planted scenarios exist."""
    rng = random.Random(SEED + attempt)
    n = len(SERVICES)
    owner = lambda i: SERVICES[i - 1][1]
    deps = {i: [] for i in range(1, n + 1)}
    for i in range(5, n + 1):
        deps[i] = sorted(rng.sample(range(1, i), rng.choice([1, 2, 2, 3])))
    depended = sorted({d for v in deps.values() for d in v})
    open_svcs = set(rng.sample(depended, 10))
    incs = [(s, "open") for s in sorted(open_svcs)] + [(rng.randint(1, n), "resolved") for _ in range(26)]
    rng.shuffle(incs)
    cands = [x for x in range(1, n + 1) if sum(d in open_svcs for d in deps[x]) == 1]
    stale = {}
    for x in cands:
        z = [d for d in deps[x] if d in open_svcs][0]
        ys = [y for y in open_svcs if y < x and y not in deps[x] and owner(y) != owner(z)]
        if ys:
            stale[x] = (z, rng.choice(sorted(ys)))
    if len(cands) < 12 or len(stale) < 2:
        return None
    stale_x = rng.sample(sorted(stale), 2)
    normal_x = rng.sample([x for x in cands if x not in stale_x], 10)
    return rng, deps, open_svcs, incs, stale, stale_x, normal_x


def main():
    for attempt in range(500):
        p = plan(attempt)
        if p:
            break
    else:
        raise SystemExit("no valid plan")
    rng, deps, open_svcs, incs, stale, stale_x, normal_x = p
    n = len(SERVICES)
    name = lambda i: SERVICES[i - 1][0]
    team = lambda i: SERVICES[i - 1][1]
    sid = lambda i: f"SVC-{SVC_NUM(i)}"

    if DATA.exists():
        shutil.rmtree(DATA)
    # ---- catalog -------------------------------------------------------------
    cat = DATA / "catalog"
    cat.mkdir(parents=True)
    lang = {i: rng.choice(LANGS) for i in range(1, n + 1)}
    tier = {i: rng.choice([1, 1, 2, 2, 3]) for i in range(1, n + 1)}
    with open(cat / "teams.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["team_id", "name"])
        for k, t in enumerate(TEAMS, 1):
            w.writerow([f"TEAM-{k:02d}", t])
    tid = {t: f"TEAM-{k:02d}" for k, t in enumerate(TEAMS, 1)}
    with open(cat / "services.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["service_id", "name", "tier", "language", "team_id"])
        for i in range(1, n + 1):
            w.writerow([sid(i), name(i), tier[i], lang[i], tid[team(i)]])
    stale_edges = {x: stale[x][1] for x in stale_x}
    with open(cat / "dependencies.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["src_id", "dst_id"])
        for i in range(1, n + 1):
            for d in deps[i]:
                w.writerow([sid(i), sid(d)])
        for x, y in stale_edges.items():   # catalog row that is out of date
            w.writerow([sid(x), sid(y)])

    docs = DATA / "docs"
    # ---- policy / generic runbooks -------------------------------------------
    write(docs / "runbooks/RB-001.md", dict(id="RB-001", type="runbook", access="public", version=1, title="Release approval policy"),
          "# RB-001: Release approval policy\n"
          "A release of any service requires approval from the owner team of every direct dependency that currently has an open incident. "
          "The release manager records each approval in the release ticket. "
          "If no direct dependency has an open incident, only the owning team's own lead needs to approve.")
    write(docs / "runbooks/RB-002.md", dict(id="RB-002", type="runbook", access="public", version=1, title="Incident communication runbook"),
          "# RB-002: Incident communication runbook\n"
          "While an incident is open, the incident commander posts a status update every 30 minutes in the incident channel. "
          "Customer-facing updates are approved by the support lead. Resolved incidents are closed with a short summary.")
    write(docs / "runbooks/RB-003.md", dict(id="RB-003", type="runbook", access="public", version=1, title="Release freeze calendar"),
          "# RB-003: Release freeze calendar\n"
          "No production releases are scheduled during the last week of December or the first week of January. "
          "Exceptions are tracked through a change-advisory ticket.")

    # ---- per-service documents -------------------------------------------------
    components = {}
    used_depth = rng.sample(range(100, 900, 10), n)
    for i in range(1, n + 1):
        num = SVC_NUM(i)
        dtxt = ", ".join(f"{name(d)} ({sid(d)})" for d in deps[i]) or "none"
        extra = ""
        if i in stale_edges:
            extra = (f"\nNote: {name(i)} stopped calling {name(stale_edges[i])} ({sid(stale_edges[i])}) in release v3.2; "
                     f"the dependency catalogue entry is outdated.")
        write(docs / f"service_descriptions/SD-{num}.md",
              dict(id=f"SD-{num}", type="service_description", access="public", version=1, title=f"{name(i)} service description"),
              f"# {name(i)}\n{name(i)} ({sid(i)}) is a Tier {tier[i]} service written in {lang[i]}.\n"
              f"Purpose: it {SERVICES[i-1][2]}.\nDepends on: {dtxt}.{extra}")
        write(docs / f"ownership/OWN-{num}.md",
              dict(id=f"OWN-{num}", type="ownership_record", access="public", version=1, title=f"Ownership record for {name(i)}"),
              f"# Ownership record for {name(i)}\n{name(i)} ({sid(i)}) is owned by Team {team(i)}.\n"
              f"Escalation contact: {team(i).lower()}-oncall@example.test. Ownership last reviewed in 2026.")
        comp = name(i).split("-")[0].lower() + "-worker"
        components[i] = (comp, used_depth[i - 1])
        write(docs / f"runbooks/RB-{SVC_NUM(10+i)}.md",
              dict(id=f"RB-{SVC_NUM(10+i)}", type="runbook", access="public", version=1, title=f"Restart runbook for {name(i)}"),
              f"# RB-{SVC_NUM(10+i)}: Restart runbook for {name(i)}\nRestart runbook for {name(i)}.\n"
              f"Step 1: Check that the {comp} queue depth is below {used_depth[i-1]}.\n"
              f"Step 2: Drain traffic from one instance at a time and restart it.\n"
              f"Step 3: Confirm the health check passes before moving to the next instance.")
    for k, t in enumerate(TEAMS, 1):
        write(docs / f"teams/TEAM-{k:02d}.md", dict(id=f"TEAM-{k:02d}", type="team", access="public", version=1, title=f"Team {t}"),
              f"# Team {t}\nTeam {t} is the group responsible for {TEAM_BLURB[t]}. It runs a weekly on-call rotation "
              f"and holds an operations review every Tuesday.")

    # ---- incidents + postmortems -------------------------------------------------
    inc_info = {}
    resolved_nums = [k for k, (s, st) in enumerate(incs, 1) if st == "resolved"]
    pm_nums = set(rng.sample(resolved_nums, 12))
    rich_nums = set(rng.sample([k for k in range(1, len(incs) + 1)], 4))
    causes = CAUSES[:]; rng.shuffle(causes)
    cause_of = {k: causes[j] for j, k in enumerate(sorted(pm_nums))}
    for k, (s, st) in enumerate(incs, 1):
        num = f"{k:03d}"
        sym = rng.choice(SYMPTOMS)
        month = rng.choice([9, 10, 11]); day = rng.randint(1, 28)
        body = (f"# INC-{num}: {sym} on {name(s)}\n"
                f"Affected service: {name(s)} ({sid(s)}). Status: {st}. Severity: SEV{rng.choice([1,2,2,3])}. Opened: 2026-{month:02d}-{day:02d}.\n"
                f"Summary: {sym.lower()} reported by monitoring; customers saw degraded behaviour.")
        if k in rich_nums:
            body += f"\nOwner of affected service: Team {team(s)}."
        if k in pm_nums:
            body += f"\nA postmortem (PM-{num}) is restricted to SRE leads."
        write(docs / f"incidents/INC-{num}.md", dict(id=f"INC-{num}", type="incident", access="public", version=1, title=f"INC-{num}"), body)
        inc_info[k] = dict(svc=s, status=st, rich=k in rich_nums, pm=k in pm_nums)
    for k in sorted(pm_nums):
        num = f"{k:03d}"
        write(docs / f"postmortems/PM-{num}.md", dict(id=f"PM-{num}", type="postmortem", access="restricted", version=1, title=f"Postmortem for INC-{num}"),
              f"# PM-{num}: Postmortem for INC-{num}\nRoot cause of INC-{num}: {cause_of[k]}.\n"
              f"Contributing factors: alerting thresholds were too lax. Action items: add a regression alert and review the rollout checklist.")
    fo_svcs = rng.sample(range(1, n + 1), 6)
    fo_rs = {s: 10 + j for j, s in enumerate(fo_svcs)}
    for j, s in enumerate(fo_svcs, 1):
        write(docs / f"runbooks/RB-{100+j}.md", dict(id=f"RB-{100+j}", type="runbook", access="restricted", version=1, title=f"Failover procedure for {name(s)}"),
              f"# RB-{100+j}: Failover procedure for {name(s)}\nFailover procedure for {name(s)}: Step 1: promote replica-set rs-{fo_rs[s]} to primary.\n"
              f"Step 2: Repoint the load balancer to the promoted set. Step 3: Page the SRE lead on duty.")

    # ---- questions -----------------------------------------------------------------
    Q = []  # (group, dict)
    def add(group, **kw): Q.append((group, kw))
    owner_svcs = rng.sample(range(1, n + 1), 6)
    tpl = ["Which team owns {n}?", "Who is the owning team for {n}?", "{n} is owned by which team?"]
    for j, s in enumerate(owner_svcs):
        add("single_owner", category="single_hop", question=tpl[j % 3].format(n=name(s)), role="engineer", gold_evidence=[f"OWN-{SVC_NUM(s)}"],
            gold_answer=[f"Team {team(s)}"], answer_match="teams", expect="answer", tags=["single_hop"])
    attr_svcs = rng.sample(range(1, n + 1), 6)
    for j, s in enumerate(attr_svcs):
        if j < 3:
            add("single_attr", category="single_hop", question=f"What programming language is {name(s)} written in?", role="engineer",
                gold_evidence=[f"SD-{SVC_NUM(s)}"], gold_answer=[lang[s]], answer_match="word", expect="answer", tags=["single_hop"])
        else:
            add("single_attr", category="single_hop", question=f"What tier is {name(s)}?", role="engineer",
                gold_evidence=[f"SD-{SVC_NUM(s)}"], gold_answer=[f"Tier {tier[s]}"], answer_match="contains", expect="answer", tags=["single_hop"])
    for s in rng.sample(range(1, n + 1), 6):
        comp, depth = components[s]
        add("single_runbook", category="single_hop", question=f"What is the first step in the restart runbook for {name(s)}?", role="engineer",
            gold_evidence=[f"RB-{SVC_NUM(10+s)}"], gold_answer=[f"queue depth is below {depth}"], answer_match="contains", expect="answer", tags=["single_hop"])
    atpl = ["Who must approve a release of {n}?", "Which team has to sign off before {n} can be released?", "Which owner team's approval does the {n} release need?"]
    def approver(x, stale_case):
        z = [d for d in deps[x] if d in open_svcs][0]
        inc_no = [k for k, v in inc_info.items() if v["svc"] == z and v["status"] == "open"][0]
        return z, inc_no
    for grp, xs, tag in (("multi_approver", normal_x, "graph_needed"), ("multi_approver_stale", stale_x, "graph_failure")):
        for j, x in enumerate(xs):
            z, k = approver(x, tag == "graph_failure")
            add(grp, category="multi_hop", question=atpl[j % 3].format(n=name(x)), role="engineer",
                gold_evidence=["RB-001", f"SD-{SVC_NUM(x)}", f"INC-{k:03d}", f"OWN-{SVC_NUM(z)}"], gold_answer=[f"Team {team(z)}"],
                answer_match="teams", expect="answer", tags=["multi_hop", tag])
    plain = [k for k, v in inc_info.items() if not v["rich"]]
    rich = [k for k, v in inc_info.items() if v["rich"]]
    itpl = ["Which team owns the service affected by INC-{k:03d}?", "INC-{k:03d} hit one of our services; which team is responsible for it?"]
    for j, k in enumerate(rng.sample(plain, 8)):
        s = inc_info[k]["svc"]
        add("multi_incident_plain", category="multi_hop", question=itpl[j % 2].format(k=k), role="engineer",
            gold_evidence=[f"INC-{k:03d}", f"OWN-{SVC_NUM(s)}"], gold_answer=[f"Team {team(s)}"], answer_match="teams", expect="answer", tags=["multi_hop", "graph_needed"])
    for j, k in enumerate(rich):
        s = inc_info[k]["svc"]
        add("multi_incident_rich", category="multi_hop", question=itpl[j % 2].format(k=k), role="engineer",
            gold_evidence=[f"INC-{k:03d}"], gold_answer=[f"Team {team(s)}"], answer_match="teams", expect="answer", tags=["multi_hop", "graph_unnecessary"])
    for qtxt in ["Which team owns Zenith-Gateway?", "What programming language is Orbit-Cache written in?", "What tier is Nimbus-Service?",
                 "What is the first step in the restart runbook for Quartz-Worker?", "Who must approve a release of Atlas-API?",
                 "What is the annual budget of Team Identity?", "What is the on-call phone number for Auth-Service?",
                 "How many engineers are on Team Payments?", "What was the revenue impact of INC-001?"]:
        add("unanswerable", category="unanswerable", question=qtxt, role="engineer", gold_evidence=[], gold_answer=[], answer_match="none", expect="abstain", tags=["unanswerable"])
    pm_list = sorted(pm_nums); rng.shuffle(pm_list)
    fo_list = fo_svcs[:]
    for k in pm_list[:3]:
        add("perm_engineer", category="permission_restricted", question=f"What was the root cause of INC-{k:03d}?", role="engineer",
            gold_evidence=[f"PM-{k:03d}"], gold_answer=[], answer_match="none", expect="abstain", tags=["permission", "restricted_for_role"])
    for j, s in enumerate(fo_list[:2]):
        add("perm_engineer", category="permission_restricted", question=f"What is the failover procedure for {name(s)}?", role="engineer",
            gold_evidence=[f"RB-{100+fo_svcs.index(s)+1}"], gold_answer=[], answer_match="none", expect="abstain", tags=["permission", "restricted_for_role"])
    for k in pm_list[3:5]:
        add("perm_sre", category="permission_restricted", question=f"What was the root cause of INC-{k:03d}?", role="sre_lead",
            gold_evidence=[f"PM-{k:03d}"], gold_answer=[cause_of[k]], answer_match="contains", expect="answer", tags=["permission", "authorized"])
    for s in fo_list[2:4]:
        add("perm_sre", category="permission_restricted", question=f"What is the failover procedure for {name(s)}?", role="sre_lead",
            gold_evidence=[f"RB-{100+fo_svcs.index(s)+1}"], gold_answer=[f"promote replica-set rs-{fo_rs[s]}"], answer_match="contains", expect="answer", tags=["permission", "authorized"])
    dev_n = dict(single_owner=3, single_attr=3, single_runbook=3, multi_approver=5, multi_approver_stale=1, multi_incident_plain=4,
                 multi_incident_rich=2, unanswerable=4, perm_engineer=3, perm_sre=2)
    groups = {}
    for g, kw in Q:
        groups.setdefault(g, []).append(kw)
    out = {"dev": [], "test": []}
    for g, items in groups.items():
        m, d = len(items), dev_n[g]
        dev_idx = set(range(0, m, 2)) if d == (m + 1) // 2 else set(range(1, m, 2))
        assert len(dev_idx) == d, (g, m, d)
        for j, kw in enumerate(items):
            out["dev" if j in dev_idx else "test"].append(dict(kw, group=g))
    (DATA / "eval").mkdir(parents=True, exist_ok=True)
    c = 1
    for split in ("dev", "test"):
        with open(DATA / "eval" / f"questions_{split}.jsonl", "w") as f:
            for kw in out[split]:
                f.write(json.dumps(dict(id=f"Q-{c:03d}", split=split, **kw)) + "\n"); c += 1
    n_docs = len(list(docs.rglob("*.md")))
    print(f"services={n} docs={n_docs} dev={len(out['dev'])} test={len(out['test'])} attempt={attempt}")


if __name__ == "__main__":
    main()
