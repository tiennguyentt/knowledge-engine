# SAD: Northwind Ops driver risk enforcement

## Document header

| Field | Value |
| --- | --- |
| Version | v1.0 |
| Document status | Approved |
| System or platform | Northwind Ops driver risk enforcement |
| Author | Engineering Lead |
| Reviewer | Product Lead |
| Created | 2026-12-31 |
| Last updated | 2026-12-31 |
| Classification |  |
| Parent document | [prd.md](prd.md) |

## Change history

| Date | Version | Change | Author |
| --- | --- | --- | --- |
| 2026-12-31 | v1.0 | After sample written from the approved PRD and the evidence files. | Engineering Lead |

## Decisions

| ID | Decision | Options considered | Chosen option | Why | Who decides | Source quote | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D1 | Who approves a suspension | A risk ops reviewer; the agent on its own | A risk ops reviewer approves every suspension before it takes effect | The written runbook requires a reviewer, and the recorded clarify answer keeps that runbook. | Product Lead | runbook-enforcement-policy.md "A risk ops reviewer approves every suspension before it takes effect." | approved |
| D2 | Who approves a penalty | The agent when it suspends the driver; the operations director and the marketplace director | Both directors approve the case before a penalty is posted | The later rule change and the runbook both require two director approvals. | Compliance Officer | transcript-02-rule-change.md "A penalty is posted only after the operations director and the marketplace director both approve the case." | approved |

## I. General

### 1.1 Objectives

| Content | Reference |
| --- | --- |
| Problem statement | PRD [prd.md](prd.md). The risk engine opens driver risk cases. Source: corrected-spec.json "The risk engine opens driver risk cases." |

### 1.2 Scope of document

- Driver risk cases. Source: corrected-spec.json | "The risk engine opens driver risk cases."
- Merchant and customer risk cases. Source: corrected-spec.json | "Merchant and customer risk cases"
- Changes to the risk scoring model. Source: corrected-spec.json | "Changes to the risk scoring model"

### 1.3 Expected scale

| Metric | Value | Source |
| --- | --- | --- |

### 1.4 Design principles and architecture drivers

#### 1.4.1 Design principles

| No. | Principle | Description | Architectural impact |
| --- | --- | --- | --- |
| 1 | Human approval before suspension | A risk ops reviewer approves every suspension before it takes effect. Source: runbook-enforcement-policy.md "A risk ops reviewer approves every suspension before it takes effect." | The agent never suspends a driver on its own. Source: runbook-enforcement-policy.md "The agent never suspends a driver on its own." |
| 2 | Two approvals before a penalty | A penalty is posted only after the operations director and the marketplace director both approve the case. Source: runbook-enforcement-policy.md "A penalty is posted only after the operations director and the marketplace director both approve the case." | Penalty posting waits for both directors. Source: runbook-enforcement-policy.md "A penalty is posted only after the operations director and the marketplace director both approve the case." |

#### 1.4.2 Architecture drivers

| No. | Driver | Triggers | Architectural impact | Source |
| --- | --- | --- | --- | --- |
| 1 | Reviewer approval | A case with a risk score of 0.88 or higher. Source: transcript-01-kickoff.md "A case with a risk score of 0.88 or higher is suspended automatically by the agent." | Suspension still needs a person. Source: transcript-02-rule-change.md "Suspension still needs a person." | transcript-02-rule-change.md "Suspension still needs a person. A risk ops reviewer approves every suspension before it takes effect." |
| 2 | Explanation window | The driver explanation window changes to 36 hours. Source: transcript-02-rule-change.md "We are changing the driver explanation window." | The code and the database still use 60 hours. Source: transcript-02-rule-change.md "Not yet. The code and the database still use 60 hours." | transcript-02-rule-change.md "The driver has 36 hours to submit an explanation in the driver app. The 60-hour window no longer applies." |

## II. Platform baseline

### 2.1 Technology standards

| Group | Standard | Version | Note |
| --- | --- | --- | --- |

### 2.2 NFR targets

Added for traceability. The PRD NFR ID column links to the non-functional requirements in the PRD.

| NFR | Target | Measurement | Scope | PRD NFR ID |
| --- | --- | --- | --- | --- |
| Retention | Enforcement records are retained for 5 years. Source: runbook-enforcement-policy.md "Enforcement records are retained for 5 years." | Close a case and check that the enforcement record is still stored before 5 years have passed after closure. Source: corrected-spec.json "Given a closed case, when 5 years have not passed after closure, then the enforcement record is still stored." | Enforcement records. Source: runbook-enforcement-policy.md "Enforcement records are retained for 5 years." | NFR1 |

### 2.3 Security baseline

| Aspect | Standard solution | Description |
| --- | --- | --- |
| Suspension approval | Source: runbook-enforcement-policy.md "A risk ops reviewer approves every suspension before it takes effect." | Source: runbook-enforcement-policy.md "The agent never suspends a driver on its own." |

### 2.4 Observability baseline

| Item | Required standard |
| --- | --- |

### 2.5 CI/CD and deployment baseline

| Item | Required standard |
| --- | --- |

### 2.6 Backup and DR baseline

| Item | Required standard |
| --- | --- |

## III. Architecture landscape

### 3.1 Domain landscape (system context)

| Domain or system | Type | Boundary and responsibility | Reference |
| --- | --- | --- | --- |
| Risk engine | System | The risk engine opens a case record for each driver case that crosses a risk threshold. Source: runbook-enforcement-policy.md "The risk engine opens a case record for each driver case that crosses a risk threshold." | R1 |
| Driver app | System | The driver has 36 hours to submit an explanation in the driver app. Source: transcript-02-rule-change.md "The driver has 36 hours to submit an explanation in the driver app." | R3 |
| Enforcement service | System | services/enforcement/windows.py. Source: code-explanation-window.py.txt "services/enforcement/windows.py" | MR1 |

### 3.2 Domain responsibilities

| Actor or domain | Responsibility | PRD requirement | Source |
| --- | --- | --- | --- |
| Risk engine | The risk engine scores each driver case and opens a case record with the driver id and the risk score. Source: transcript-01-kickoff.md "The risk engine scores each driver case and opens a case record with the driver id and the risk score." | R1 | transcript-01-kickoff.md "The risk engine scores each driver case and opens a case record with the driver id and the risk score." |
| Risk ops reviewer | A risk ops reviewer approves every suspension before it takes effect. Source: runbook-enforcement-policy.md "A risk ops reviewer approves every suspension before it takes effect." | R2 | runbook-enforcement-policy.md "A risk ops reviewer approves every suspension before it takes effect." |
| Driver | The driver has 36 hours to submit an explanation in the driver app. Source: transcript-02-rule-change.md "The driver has 36 hours to submit an explanation in the driver app." | R3 | transcript-02-rule-change.md "The driver has 36 hours to submit an explanation in the driver app." |
| Operations director | A penalty is posted only after the operations director and the marketplace director both approve the case. Source: runbook-enforcement-policy.md "A penalty is posted only after the operations director and the marketplace director both approve the case." | R4 | runbook-enforcement-policy.md "the operations director and the marketplace director both approve the case." |
| Marketplace director | A penalty is posted only after the operations director and the marketplace director both approve the case. Source: runbook-enforcement-policy.md "A penalty is posted only after the operations director and the marketplace director both approve the case." | R4 | runbook-enforcement-policy.md "the operations director and the marketplace director both approve the case." |
| Risk ops lead | A driver can appeal a suspension once, and the risk ops lead decides the appeal. Source: runbook-enforcement-policy.md "A driver can appeal a suspension once, and the risk ops lead decides the appeal." | R8 | runbook-enforcement-policy.md "the risk ops lead decides the appeal." |

### 3.3 Integration

| Integration | Connected system | Form | Protocol | Purpose |
| --- | --- | --- | --- | --- |
| Driver explanation | Driver app | The driver submits an explanation in the driver app. Source: transcript-02-rule-change.md "submit an explanation in the driver app" |  | The driver has 36 hours to submit an explanation. Source: transcript-02-rule-change.md "The driver has 36 hours to submit an explanation in the driver app." |

### 3.4 Cross-domain event rules

| Rule | Description |
| --- | --- |
| Approval boundary: suspension | A risk ops reviewer approves every suspension before it takes effect. PRD requirement R2. Source: runbook-enforcement-policy.md "A risk ops reviewer approves every suspension before it takes effect." |
| Approval boundary: penalty | A penalty is posted only after the operations director and the marketplace director both approve the case. PRD requirement R4. Source: runbook-enforcement-policy.md "A penalty is posted only after the operations director and the marketplace director both approve the case." |

## IV. Deployment topology

### 4.1 Multi-cloud and market strategy

| Market | Primary cloud | Primary region | Backup region |
| --- | --- | --- | --- |

### 4.2 Network architecture principles

| Principle | Description |
| --- | --- |

### 4.3 HA and DR strategy

### 4.4 Market deployment extensions

| Market | Document |
| --- | --- |

## V. Cross-domain flow

### 5.1 List of cross-domain flows

| Flow ID | Flow name | Description | Domains | Protocol |
| --- | --- | --- | --- | --- |
| F-01 | Case intake | The risk engine opens a case record for each driver case that crosses a risk threshold. Source: runbook-enforcement-policy.md "The risk engine opens a case record for each driver case that crosses a risk threshold." | Risk engine |  |
| F-02 | Suspension approval | A risk ops reviewer approves every suspension before it takes effect. Source: runbook-enforcement-policy.md "A risk ops reviewer approves every suspension before it takes effect." | Risk ops reviewer |  |
| F-03 | Driver explanation | The driver has 36 hours to submit an explanation in the driver app. Source: transcript-02-rule-change.md "The driver has 36 hours to submit an explanation in the driver app." | Driver app |  |
| F-04 | Penalty posting | A penalty is posted only after the operations director and the marketplace director both approve the case. Source: runbook-enforcement-policy.md "A penalty is posted only after the operations director and the marketplace director both approve the case." | Operations director; marketplace director |  |

### 5.2 Domain-level interaction diagram

### 5.3 Responsibility breakdown

| Flow ID | Domain | Role | Main event or API | Reference |
| --- | --- | --- | --- | --- |
| F-01 | Risk engine | Opens the case record. Source: runbook-enforcement-policy.md "The risk engine opens a case record for each driver case that crosses a risk threshold." | Case record. Source: runbook-enforcement-policy.md "opens a case record" | R1 |
| F-02 | Risk ops reviewer | Approves every suspension. Source: runbook-enforcement-policy.md "A risk ops reviewer approves every suspension before it takes effect." | Approval. Source: runbook-enforcement-policy.md "approves every suspension" | R2 |
| F-04 | Operations director and marketplace director | Both approve the case before a penalty is posted. Source: runbook-enforcement-policy.md "A penalty is posted only after the operations director and the marketplace director both approve the case." | Penalty approval. Source: runbook-enforcement-policy.md "both approve the case" | R4 |

## VI. Constraints

| Constraint | Description | Impact |
| --- | --- | --- |
| Current code uses 60 hours | EXPLANATION_WINDOW_HOURS = 60. Source: code-explanation-window.py.txt "EXPLANATION_WINDOW_HOURS = 60" | The code and the database still use 60 hours. Source: transcript-02-rule-change.md "Not yet. The code and the database still use 60 hours." |
| Current suspension mode | AUTO_SUSPEND_ENABLED = True. Source: code-explanation-window.py.txt "AUTO_SUSPEND_ENABLED = True" | The agent suspends high-risk drivers without a reviewer. Source: code-explanation-window.py.txt "True means the agent suspends high-risk drivers without a reviewer." |

## VII. Assumptions

| Assumption | Description | Impact if wrong |
| --- | --- | --- |
| Reviewer decision record | The reviewer records the approval decision and the reason. No source sets a reviewer decision deadline. Source: corrected-spec.json "[needs-owner-input] The reviewer records the approval decision and the reason. No source sets a reviewer decision deadline." |  |

## VIII. Dependencies

| Dependency | Type | Status | Impact |
| --- | --- | --- | --- |
| Explanation window migration | Code and database | Not yet. The code and the database still use 60 hours. Source: transcript-02-rule-change.md "Not yet. The code and the database still use 60 hours." | Cases opened before the change keep the 60-hour window. Source: corrected-spec.json "Cases opened before the change keep the 60-hour window." |

## IX. Architecture decision records

| ADR | Decision | Status |
| --- | --- | --- |
| ADR-001 | Keep the written runbook. Source: corrected-spec.json "Keep the written runbook" | approved |
| ADR-002 | Keep the reviewer approval rule and list the backup approver as an open owner decision. Source: corrected-spec.json "Keep the reviewer approval rule and list the backup approver as an open owner decision" | approved |

## X. Open decisions and risks

| Item | Owner | Status |
| --- | --- | --- |
| Backup approver when the assigned reviewer is away, until the owner decides. Source: corrected-spec.json "Backup approver when the assigned reviewer is away, until the owner decides" | Product Lead | Open question for engineer |
| Review session storage. Source: corrected-spec.json "[needs-dev-input] Review session state persists server-side with a 20-minute TTL so a reviewer can resume a case after a page reload." | Engineering Lead | Open question for engineer |
