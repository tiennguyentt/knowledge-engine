# SAD: Northwind Ops: Zone rebalance actions

## Document header

| Field | Value |
| --- | --- |
| Document status | Draft |
| Version | v1.0 |
| Parent document | [prd.md](prd.md) |
| Created | 2026-12-31 |
| Last updated | 2026-12-31 |

## Change history

| Date | Version | Change | Author |
| --- | --- | --- | --- |
| 2026-12-31 | v1.0 | Recorded sample written from the corrected spec and the evidence files. | Recorded sample |

## Decisions

| ID | Decision | Options considered | Chosen option | Why | Who decides | Source quote | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D1 | Which recorded rule the doc follows | Keep the recorded corrected spec; reopen the draft | Keep the recorded corrected spec | The recorded sample already applied the clarify answers. | Recorded sample | transcript-01-kickoff.md "When a zone stays short of drivers, the agent proposes a rebalance plan." | approved |

## I. General

- Open question for engineer

### 1.1 Objectives

- Open question for engineer

### 1.2 Scope of document

- Open question for engineer

### 1.3 Expected scale

- Open question for engineer

### 1.4 Design principles and architecture drivers

- Open question for engineer

#### 1.4.1 Design principles

- Open question for engineer

#### 1.4.2 Architecture drivers

- Open question for engineer

## II. Platform baseline

- Open question for engineer

### 2.1 Technology standards

- Open question for engineer

### 2.2 NFR targets

Added for traceability. The PRD NFR ID column links to the non-functional requirements in the PRD.

| NFR | Target | Measurement | Scope | PRD NFR ID |
| --- | --- | --- | --- | --- |

### 2.3 Security baseline

- Open question for engineer

### 2.4 Observability baseline

- Open question for engineer

### 2.5 CI/CD and deployment baseline

- Open question for engineer

### 2.6 Backup and DR baseline

- Open question for engineer

## III. Architecture landscape

- Open question for engineer

### 3.1 Domain landscape (system context)

| Element | Role |
| --- | --- |
| Recorded sample | transcript-01-kickoff.md "When a zone stays short of drivers, the agent proposes a rebalance plan." |

### 3.2 Domain responsibilities

| Actor | Responsibility | Requirement |
| --- | --- | --- |
| R1 owner | Rebalance plan proposal. transcript-01-kickoff.md "When a zone stays short of drivers, the agent proposes a rebalance plan." | R1 |
| R2 owner | Operator approval before execution. runbook-action-approval.md "A marketplace operator approves every rebalance plan before the workflow executes it." | R2 |
| R3 owner | Approval validity. transcript-02-rule-change.md "An approval stays valid for 20 minutes. The 45-minute limit no longer applies." | R3 |
| R4 owner | Rollback on failure. runbook-action-approval.md "If the zone has not recovered, the workflow revokes the incentive and reverts surge pricing." | R4 |
| R5 owner | Plan queue. Open question for engineer | R5 |

### 3.3 Integration

- Open question for engineer

### 3.4 Cross-domain event rules

| Rule | Requirement |
| --- | --- |
| Approval boundary. runbook-action-approval.md "A marketplace operator approves every rebalance plan before the workflow executes it." | R2 |

## IV. Deployment topology

- Open question for engineer

### 4.1 Multi-cloud and market strategy

- Open question for engineer

### 4.2 Network architecture principles

- Open question for engineer

### 4.3 HA and DR strategy

- Open question for engineer

### 4.4 Market deployment extensions

- Open question for engineer

## V. Cross-domain flow

- Open question for engineer

### 5.1 List of cross-domain flows

- Open question for engineer

### 5.2 Domain-level interaction diagram

- Open question for engineer

### 5.3 Responsibility breakdown

- Open question for engineer

## VI. Constraints

- Open question for engineer

## VII. Assumptions

- Open question for engineer

## VIII. Dependencies

- Open question for engineer

## IX. Architecture decision records

- Open question for engineer

## X. Open decisions and risks

- Open question for engineer
