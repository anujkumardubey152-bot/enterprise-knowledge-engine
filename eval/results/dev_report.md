# Evaluation report (dev split, 30 questions)

| Metric | dense | hybrid | hybrid_graph |
|---|---|---|---|
| Recall@5 | 78% | 76% | 99% |
| MRR | 0.93 | 0.95 | 1.00 |
| Single-hop correct | 100% | 100% | 100% |
| Multi-hop correct | 25% | 17% | 92% |
| Multi-hop Recall@5 | 58% | 54% | 98% |
| Citation precision | 100% | 100% | 94% |
| Abstention correct | 100% | 100% | 100% |
| Unauthorized exposures | 0 | 0 | 0 |
| p95 latency (ms) | 0.8 | 1.1 | 2.2 |
| Mean tokens | 355.1 | 363.9 | 356.4 |

## Graph slices (answer correctness)

| Slice | dense | hybrid | hybrid_graph |
|---|---|---|---|
| graph_needed (multi-hop, evidence spread over docs) | 11% | 0% | 100% |
| graph_unnecessary (one doc is enough) | 100% | 100% | 100% |
| graph_failure (stale catalogue edge) | 0% | 0% | 0% |

Graph-unnecessary slice cost: mean tokens / citation precision

| | dense | hybrid | hybrid_graph |
|---|---|---|---|
| mean tokens | 346 | 368 | 358 |
| citation precision | 100% | 100% | 50% |

## Failed questions (all variants)

- **Q-010** [dense, multi_approver] Who must approve a release of Inventory-Service?
  - got: I can't answer that from the documents available to you. (reason: no_open_incident_evidence)
  - expected: ['Team Identity']; gold evidence ['RB-001', 'SD-007', 'INC-026', 'OWN-003']; top5 ['SD-007', 'OWN-007', 'RB-001', 'RB-017', 'SD-010']
- **Q-010** [hybrid, multi_approver] Who must approve a release of Inventory-Service?
  - got: I can't answer that from the documents available to you. (reason: no_open_incident_evidence)
  - expected: ['Team Identity']; gold evidence ['RB-001', 'SD-007', 'INC-026', 'OWN-003']; top5 ['SD-007', 'RB-001', 'OWN-007', 'RB-017', 'SD-010']
- **Q-011** [dense, multi_approver] Which owner team's approval does the Cart-Service release need?
  - got: I can't answer that from the documents available to you. (reason: no_open_incident_evidence)
  - expected: ['Team Payments']; gold evidence ['RB-001', 'SD-014', 'INC-023', 'OWN-010']; top5 ['RB-001', 'SD-014', 'OWN-014', 'INC-033', 'INC-025']
- **Q-011** [hybrid, multi_approver] Which owner team's approval does the Cart-Service release need?
  - got: I can't answer that from the documents available to you. (reason: no_open_incident_evidence)
  - expected: ['Team Payments']; gold evidence ['RB-001', 'SD-014', 'INC-023', 'OWN-010']; top5 ['RB-001', 'OWN-014', 'SD-014', 'INC-033', 'RB-024']
- **Q-012** [dense, multi_approver] Which team has to sign off before Invoice-Worker can be released?
  - got: I can't answer that from the documents available to you. (reason: no_open_incident_evidence)
  - expected: ['Team Payments']; gold evidence ['RB-001', 'SD-013', 'INC-018', 'OWN-012']; top5 ['OWN-013', 'SD-013', 'RB-023', 'RB-001', 'RB-003']
- **Q-012** [hybrid, multi_approver] Which team has to sign off before Invoice-Worker can be released?
  - got: I can't answer that from the documents available to you. (reason: no_open_incident_evidence)
  - expected: ['Team Payments']; gold evidence ['RB-001', 'SD-013', 'INC-018', 'OWN-012']; top5 ['OWN-013', 'RB-023', 'SD-013', 'RB-001', 'RB-034']
- **Q-013** [dense, multi_approver] Who must approve a release of Tracking-API?
  - got: I can't answer that from the documents available to you. (reason: no_open_incident_evidence)
  - expected: ['Team Commerce']; gold evidence ['RB-001', 'SD-018', 'INC-009', 'OWN-006']; top5 ['OWN-018', 'SD-018', 'RB-001', 'INC-015', 'RB-028']
- **Q-013** [hybrid, multi_approver] Who must approve a release of Tracking-API?
  - got: I can't answer that from the documents available to you. (reason: no_open_incident_evidence)
  - expected: ['Team Commerce']; gold evidence ['RB-001', 'SD-018', 'INC-009', 'OWN-006']; top5 ['OWN-018', 'SD-018', 'INC-015', 'RB-028', 'SD-022']
- **Q-014** [dense, multi_approver] Which owner team's approval does the Pricing-Service release need?
  - got: I can't answer that from the documents available to you. (reason: no_open_incident_evidence)
  - expected: ['Team Identity']; gold evidence ['RB-001', 'SD-008', 'INC-019', 'OWN-005']; top5 ['RB-001', 'SD-008', 'OWN-008', 'INC-034', 'RB-018']
- **Q-014** [hybrid, multi_approver] Which owner team's approval does the Pricing-Service release need?
  - got: I can't answer that from the documents available to you. (reason: no_open_incident_evidence)
  - expected: ['Team Identity']; gold evidence ['RB-001', 'SD-008', 'INC-019', 'OWN-005']; top5 ['RB-001', 'OWN-008', 'SD-008', 'INC-034', 'RB-018']
- **Q-015** [dense, multi_approver_stale] Who must approve a release of Payments-API?
  - got: I can't answer that from the documents available to you. (reason: no_open_incident_evidence)
  - expected: ['Team Commerce']; gold evidence ['RB-001', 'SD-011', 'INC-035', 'OWN-009']; top5 ['SD-011', 'OWN-011', 'RB-001', 'INC-001', 'INC-004']
- **Q-015** [hybrid, multi_approver_stale] Who must approve a release of Payments-API?
  - got: I can't answer that from the documents available to you. (reason: policy_not_retrieved)
  - expected: ['Team Commerce']; gold evidence ['RB-001', 'SD-011', 'INC-035', 'OWN-009']; top5 ['SD-011', 'OWN-011', 'INC-001', 'RB-021', 'INC-004']
- **Q-015** [hybrid_graph, multi_approver_stale] Who must approve a release of Payments-API?
  - got: Releasing Payments-API needs approval from Team Commerce (owner of Promo-Service, which has open incident INC-035); Team Identity (owner of Session-Cache, which has open incident INC-026). (reason: ok)
  - expected: ['Team Commerce']; gold evidence ['RB-001', 'SD-011', 'INC-035', 'OWN-009']; top5 ['SD-011', 'INC-035', 'OWN-009', 'INC-026', 'OWN-003']
- **Q-016** [hybrid, multi_incident_plain] Which team owns the service affected by INC-029?
  - got: I can't answer that from the documents available to you. (reason: owner_not_retrieved)
  - expected: ['Team Identity']; gold evidence ['INC-029', 'OWN-004']; top5 ['INC-029', 'INC-015', 'INC-026', 'INC-016', 'INC-033']
- **Q-017** [dense, multi_incident_plain] Which team owns the service affected by INC-020?
  - got: I can't answer that from the documents available to you. (reason: owner_not_retrieved)
  - expected: ['Team Commerce']; gold evidence ['INC-020', 'OWN-006']; top5 ['INC-020', 'INC-031', 'INC-008', 'INC-002', 'INC-010']
- **Q-017** [hybrid, multi_incident_plain] Which team owns the service affected by INC-020?
  - got: I can't answer that from the documents available to you. (reason: owner_not_retrieved)
  - expected: ['Team Commerce']; gold evidence ['INC-020', 'OWN-006']; top5 ['INC-020', 'INC-031', 'INC-008', 'INC-002', 'INC-013']
- **Q-018** [dense, multi_incident_plain] Which team owns the service affected by INC-010?
  - got: I can't answer that from the documents available to you. (reason: owner_not_retrieved)
  - expected: ['Team Commerce']; gold evidence ['INC-010', 'OWN-016']; top5 ['INC-010', 'INC-020', 'INC-023', 'OWN-010', 'SD-014']
- **Q-018** [hybrid, multi_incident_plain] Which team owns the service affected by INC-010?
  - got: I can't answer that from the documents available to you. (reason: owner_not_retrieved)
  - expected: ['Team Commerce']; gold evidence ['INC-010', 'OWN-016']; top5 ['INC-010', 'INC-023', 'INC-016', 'INC-013', 'INC-026']
- **Q-019** [dense, multi_incident_plain] Which team owns the service affected by INC-003?
  - got: I can't answer that from the documents available to you. (reason: owner_not_retrieved)
  - expected: ['Team Messaging']; gold evidence ['INC-003', 'OWN-019']; top5 ['INC-003', 'INC-016', 'INC-026', 'INC-030', 'OWN-003']
- **Q-019** [hybrid, multi_incident_plain] Which team owns the service affected by INC-003?
  - got: I can't answer that from the documents available to you. (reason: owner_not_retrieved)
  - expected: ['Team Messaging']; gold evidence ['INC-003', 'OWN-019']; top5 ['INC-003', 'INC-016', 'INC-026', 'INC-030', 'INC-027']
