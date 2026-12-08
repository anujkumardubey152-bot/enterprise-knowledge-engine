# Evaluation report (test split, 30 questions)

| Metric | dense | hybrid | hybrid_graph |
|---|---|---|---|
| Recall@5 | 63% | 75% | 98% |
| MRR | 0.71 | 0.92 | 1.00 |
| Single-hop correct | 100% | 100% | 100% |
| Multi-hop correct | 17% | 17% | 92% |
| Multi-hop Recall@5 | 29% | 52% | 96% |
| Citation precision | 100% | 100% | 93% |
| Abstention correct | 100% | 100% | 100% |
| Unauthorized exposures | 0 | 0 | 0 |
| p95 latency (ms) | 1.2 | 2.2 | 3.9 |
| Mean tokens | 339.3 | 346.7 | 340.7 |

## Graph slices (answer correctness)

| Slice | dense | hybrid | hybrid_graph |
|---|---|---|---|
| graph_needed (multi-hop, evidence spread over docs) | 0% | 0% | 100% |
| graph_unnecessary (one doc is enough) | 100% | 100% | 100% |
| graph_failure (stale catalogue edge) | 0% | 0% | 0% |

Graph-unnecessary slice cost: mean tokens / citation precision

| | dense | hybrid | hybrid_graph |
|---|---|---|---|
| mean tokens | 332 | 358 | 348 |
| citation precision | 100% | 100% | 50% |

## Failed questions (all variants)

- **Q-040** [dense, multi_approver] Which team has to sign off before Promo-Service can be released?
  - got: I can't answer that from the documents available to you. (reason: no_open_incident_evidence)
  - expected: ['Team Commerce']; gold evidence ['RB-001', 'SD-009', 'INC-034', 'OWN-008']; top5 ['OWN-009', 'SD-009', 'RB-019', 'INC-035', 'INC-017']
- **Q-040** [hybrid, multi_approver] Which team has to sign off before Promo-Service can be released?
  - got: I can't answer that from the documents available to you. (reason: no_open_incident_evidence)
  - expected: ['Team Commerce']; gold evidence ['RB-001', 'SD-009', 'INC-034', 'OWN-008']; top5 ['OWN-009', 'RB-019', 'SD-011', 'SD-009', 'INC-035']
- **Q-041** [dense, multi_approver] Who must approve a release of Shipping-Service?
  - got: I can't answer that from the documents available to you. (reason: no_open_incident_evidence)
  - expected: ['Team Payments']; gold evidence ['RB-001', 'SD-017', 'INC-023', 'OWN-010']; top5 ['OWN-017', 'SD-017', 'RB-001', 'INC-007', 'RB-027']
- **Q-041** [hybrid, multi_approver] Who must approve a release of Shipping-Service?
  - got: I can't answer that from the documents available to you. (reason: no_open_incident_evidence)
  - expected: ['Team Payments']; gold evidence ['RB-001', 'SD-017', 'INC-023', 'OWN-010']; top5 ['OWN-017', 'RB-001', 'SD-017', 'INC-007', 'RB-027']
- **Q-042** [dense, multi_approver] Which owner team's approval does the Billing-Service release need?
  - got: I can't answer that from the documents available to you. (reason: no_open_incident_evidence)
  - expected: ['Team Payments']; gold evidence ['RB-001', 'SD-012', 'INC-023', 'OWN-010']; top5 ['RB-001', 'OWN-012', 'INC-032', 'INC-018', 'SD-012']
- **Q-042** [hybrid, multi_approver] Which owner team's approval does the Billing-Service release need?
  - got: I can't answer that from the documents available to you. (reason: no_open_incident_evidence)
  - expected: ['Team Payments']; gold evidence ['RB-001', 'SD-012', 'INC-023', 'OWN-010']; top5 ['RB-001', 'OWN-012', 'INC-032', 'SD-012', 'INC-018']
- **Q-043** [dense, multi_approver] Which team has to sign off before Email-Gateway can be released?
  - got: I can't answer that from the documents available to you. (reason: policy_not_retrieved)
  - expected: ['Team Payments']; gold evidence ['RB-001', 'SD-019', 'INC-018', 'OWN-012']; top5 ['OWN-019', 'SD-019', 'SD-020', 'RB-029', 'INC-005']
- **Q-043** [hybrid, multi_approver] Which team has to sign off before Email-Gateway can be released?
  - got: I can't answer that from the documents available to you. (reason: policy_not_retrieved)
  - expected: ['Team Payments']; gold evidence ['RB-001', 'SD-019', 'INC-018', 'OWN-012']; top5 ['OWN-019', 'RB-029', 'SD-019', 'INC-005', 'SD-020']
- **Q-044** [dense, multi_approver] Who must approve a release of Checkout-API?
  - got: I can't answer that from the documents available to you. (reason: no_open_incident_evidence)
  - expected: ['Team Identity']; gold evidence ['RB-001', 'SD-016', 'INC-019', 'OWN-005']; top5 ['SD-016', 'OWN-016', 'RB-001', 'RB-026', 'INC-010']
- **Q-044** [hybrid, multi_approver] Who must approve a release of Checkout-API?
  - got: I can't answer that from the documents available to you. (reason: no_open_incident_evidence)
  - expected: ['Team Identity']; gold evidence ['RB-001', 'SD-016', 'INC-019', 'OWN-005']; top5 ['SD-016', 'OWN-016', 'RB-026', 'INC-010', 'INC-036']
- **Q-045** [dense, multi_approver_stale] Which team has to sign off before Notification-Service can be released?
  - got: I can't answer that from the documents available to you. (reason: no_open_incident_evidence)
  - expected: ['Team Messaging']; gold evidence ['RB-001', 'SD-021', 'INC-031', 'OWN-020']; top5 ['SD-021', 'OWN-021', 'RB-031', 'TEAM-05', 'RB-001']
- **Q-045** [hybrid, multi_approver_stale] Which team has to sign off before Notification-Service can be released?
  - got: I can't answer that from the documents available to you. (reason: no_open_incident_evidence)
  - expected: ['Team Messaging']; gold evidence ['RB-001', 'SD-021', 'INC-031', 'OWN-020']; top5 ['SD-021', 'OWN-021', 'RB-031', 'RB-001', 'TEAM-05']
- **Q-045** [hybrid_graph, multi_approver_stale] Which team has to sign off before Notification-Service can be released?
  - got: Releasing Notification-Service needs approval from Team Commerce (owner of Catalog-API, which has open incident INC-009). (reason: ok)
  - expected: ['Team Messaging']; gold evidence ['RB-001', 'SD-021', 'INC-031', 'OWN-020']; top5 ['SD-021', 'INC-009', 'OWN-006', 'RB-001', 'OWN-021']
- **Q-046** [dense, multi_incident_plain] INC-011 hit one of our services; which team is responsible for it?
  - got: I can't answer that from the documents available to you. (reason: owner_not_retrieved)
  - expected: ['Team Commerce']; gold evidence ['INC-011', 'OWN-015']; top5 ['TEAM-02', 'TEAM-06', 'TEAM-03', 'TEAM-01', 'TEAM-05']
- **Q-046** [hybrid, multi_incident_plain] INC-011 hit one of our services; which team is responsible for it?
  - got: I can't answer that from the documents available to you. (reason: owner_not_retrieved)
  - expected: ['Team Commerce']; gold evidence ['INC-011', 'OWN-015']; top5 ['INC-011', 'INC-001', 'TEAM-06', 'INC-004', 'TEAM-02']
- **Q-047** [dense, multi_incident_plain] INC-023 hit one of our services; which team is responsible for it?
  - got: I can't answer that from the documents available to you. (reason: incident_not_retrieved)
  - expected: ['Team Payments']; gold evidence ['INC-023', 'OWN-010']; top5 ['TEAM-06', 'TEAM-02', 'TEAM-01', 'TEAM-04', 'TEAM-05']
- **Q-047** [hybrid, multi_incident_plain] INC-023 hit one of our services; which team is responsible for it?
  - got: I can't answer that from the documents available to you. (reason: owner_not_retrieved)
  - expected: ['Team Payments']; gold evidence ['INC-023', 'OWN-010']; top5 ['INC-023', 'OWN-023', 'INC-006', 'TEAM-06', 'TEAM-01']
- **Q-048** [dense, multi_incident_plain] INC-034 hit one of our services; which team is responsible for it?
  - got: I can't answer that from the documents available to you. (reason: owner_not_retrieved)
  - expected: ['Team Commerce']; gold evidence ['INC-034', 'OWN-008']; top5 ['TEAM-06', 'TEAM-03', 'TEAM-01', 'TEAM-05', 'TEAM-04']
- **Q-048** [hybrid, multi_incident_plain] INC-034 hit one of our services; which team is responsible for it?
  - got: I can't answer that from the documents available to you. (reason: owner_not_retrieved)
  - expected: ['Team Commerce']; gold evidence ['INC-034', 'OWN-008']; top5 ['INC-034', 'TEAM-06', 'TEAM-03', 'TEAM-01', 'TEAM-05']
- **Q-049** [dense, multi_incident_plain] INC-004 hit one of our services; which team is responsible for it?
  - got: I can't answer that from the documents available to you. (reason: incident_not_retrieved)
  - expected: ['Team Payments']; gold evidence ['INC-004', 'OWN-011']; top5 ['TEAM-02', 'TEAM-01', 'TEAM-04', 'TEAM-06', 'TEAM-03']
- **Q-049** [hybrid, multi_incident_plain] INC-004 hit one of our services; which team is responsible for it?
  - got: I can't answer that from the documents available to you. (reason: owner_not_retrieved)
  - expected: ['Team Payments']; gold evidence ['INC-004', 'OWN-011']; top5 ['INC-004', 'OWN-004', 'INC-029', 'TEAM-06', 'TEAM-01']
