# HLD: Northwind Ops enforcement service

## Document header

| Field | Value |
| --- | --- |
| Version | v1.0 |
| Document status | Approved |
| Module or service | Enforcement service |
| Parent document | [sad.md](sad.md) |
| Author | Engineering Lead |
| Reviewer | Product Lead |
| Created | 2026-12-31 |
| Last updated | 2026-12-31 |
| Classification |  |

## Change history

| Date | Version | Change | Author |
| --- | --- | --- | --- |
| 2026-12-31 | v1.0 | After sample written from the approved SAD and the evidence files. | Engineering Lead |

## Decisions

| ID | Decision | Options considered | Chosen option | Why | Who decides | Source quote | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D1 | Suspension mode in the enforcement service | AUTO_SUSPEND_ENABLED stays True; AUTO_SUSPEND_ENABLED is set to False | Set AUTO_SUSPEND_ENABLED from True to False | The agent must not suspend a driver without a reviewer. | Engineering Lead | corrected-spec.json "Engineering sets AUTO_SUSPEND_ENABLED from True to False in windows.py, so the agent cannot suspend a driver without a reviewer." | approved |

## I. General

### 1.1 Objectives

| Objective from SAD | Objective of this service | SAD reference |
| --- | --- | --- |
| Human approval before suspension. Source: runbook-enforcement-policy.md "A risk ops reviewer approves every suspension before it takes effect." | The agent never suspends a driver on its own. Source: runbook-enforcement-policy.md "The agent never suspends a driver on its own." | SAD element: Risk ops reviewer |

### 1.2 Scopes

#### 1.2.1 In scope

- Driver risk cases. Source: corrected-spec.json | "The risk engine opens driver risk cases."
- Explanation window migration. Source: corrected-spec.json | "Engineering changes the explanation window from the current 60 hours to 36 hours"

#### 1.2.2 Out of scope

- Merchant and customer risk cases. Source: corrected-spec.json | "Merchant and customer risk cases"
- Changes to the risk scoring model. Source: corrected-spec.json | "Changes to the risk scoring model"

### 1.3 Expected scale and SLA

Added for traceability. The PRD NFR ID column links to the non-functional requirements in the PRD.

| Metric | Target | Source | PRD NFR ID |
| --- | --- | --- | --- |
| Explanation window | The driver has 36 hours to submit an explanation in the driver app. Source: transcript-02-rule-change.md "The driver has 36 hours to submit an explanation in the driver app." | transcript-02-rule-change.md "The driver has 36 hours to submit an explanation in the driver app. The 60-hour window no longer applies." |  |
| Retention | Enforcement records are retained for 5 years. Source: runbook-enforcement-policy.md "Enforcement records are retained for 5 years." | runbook-enforcement-policy.md "Enforcement records are retained for 5 years." | NFR1 |

## II. Tech stack and dependencies

### 2.1 Tech stack

| No. | Tech stack | Version | Note |
| --- | --- | --- | --- |

### 2.2 Dependencies

| No. | Dependency | Version | Purpose |
| --- | --- | --- | --- |
| 1 | risk_cases |  | Current production schema. Source: db-enforcement-schema.sql "CREATE TABLE risk_cases" |

## III. Component architecture

### 3.1 Internal service decomposition

### 3.2 Component descriptions

| No. | Component | Description | Purpose | SAD element |
| --- | --- | --- | --- | --- |
| 1 | Case intake | The risk engine opens a case record for each driver case that crosses a risk threshold. Source: runbook-enforcement-policy.md "The risk engine opens a case record for each driver case that crosses a risk threshold." | Store the driver id, the risk score and the detection time. Source: runbook-enforcement-policy.md "Each case record stores the driver id, the risk score and the detection time." | Risk engine |
| 2 | Suspension approval | A risk ops reviewer approves every suspension before it takes effect. Source: runbook-enforcement-policy.md "A risk ops reviewer approves every suspension before it takes effect." | Keep a person in the suspension path. Source: transcript-02-rule-change.md "Suspension still needs a person." | Risk ops reviewer |
| 3 | Explanation window | The driver has 36 hours to submit an explanation in the driver app. Source: transcript-02-rule-change.md "The driver has 36 hours to submit an explanation in the driver app." | Compute the explanation deadline. Source: code-explanation-window.py.txt "Deadline by which the driver must submit an explanation." | Driver app |
| 4 | Penalty posting | A penalty is posted only after the operations director and the marketplace director both approve the case. Source: runbook-enforcement-policy.md "A penalty is posted only after the operations director and the marketplace director both approve the case." | Post a penalty only after both directors approve. Source: runbook-enforcement-policy.md "both approve the case" | Operations director |
| 5 | Appeal handling | A driver can appeal a suspension once, and the risk ops lead decides the appeal. Source: runbook-enforcement-policy.md "A driver can appeal a suspension once, and the risk ops lead decides the appeal." | Send the appeal to the risk ops lead. Source: transcript-01-kickoff.md "The appeal goes to the risk ops lead." | Risk ops lead |
| 6 | Case storage | risk_cases stores the case fields. Source: db-enforcement-schema.sql "CREATE TABLE risk_cases" | Store status, reviewer and times. Source: db-enforcement-schema.sql "reviewer_id" | Enforcement service |

### 3.3 Key technical decisions

| No. | Key decision | Description and reasons |
| --- | --- | --- |
| 1 | Set AUTO_SUSPEND_ENABLED from True to False | The agent cannot suspend a driver without a reviewer. Source: corrected-spec.json "Engineering sets AUTO_SUSPEND_ENABLED from True to False in windows.py, so the agent cannot suspend a driver without a reviewer." |

## IV. Integration and communication

### 4.1 Integration and communication patterns

| No. | Communication type | Service | Protocol | Description |
| --- | --- | --- | --- | --- |
| 1 | Driver explanation | Driver app |  | The driver submits an explanation in the driver app. Source: transcript-02-rule-change.md "submit an explanation in the driver app" |

### 4.2 API overview

| API | Purpose | Component |
| --- | --- | --- |
| explanation_deadline | Deadline by which the driver must submit an explanation. Source: code-explanation-window.py.txt "Deadline by which the driver must submit an explanation." | Explanation window |

### 4.3 Configuration and feature flags

| No. | Config key | Value | Environment | Description |
| --- | --- | --- | --- | --- |
| 1 | EXPLANATION_WINDOW_HOURS | 60 today. Source: code-explanation-window.py.txt "EXPLANATION_WINDOW_HOURS = 60" | Current production. Source: code-explanation-window.py.txt "current production code" | Target is 36 hours. Source: corrected-spec.json "EXPLANATION_WINDOW_HOURS 60 to 36 in windows.py" |
| 2 | AUTO_SUSPEND_ENABLED | True today. Source: code-explanation-window.py.txt "AUTO_SUSPEND_ENABLED = True" | Current production. Source: code-explanation-window.py.txt "current production code" | Target is False. Source: corrected-spec.json "Engineering sets AUTO_SUSPEND_ENABLED from True to False in windows.py, so the agent cannot suspend a driver without a reviewer." |

## V. Data and data flow architecture

### 5.1 Logical and physical data model

| Entity | Fields | Source |
| --- | --- | --- |
| risk_cases | driver_id, risk_score, status, explanation_window_hours, reviewer_id, detected_at, suspended_at. Source: db-enforcement-schema.sql "CREATE TABLE risk_cases" | db-enforcement-schema.sql "CREATE TABLE risk_cases" |

### 5.2 High-level data flow

- The risk engine opens a case record for each driver case that crosses a risk threshold. Source: runbook-enforcement-policy.md | "The risk engine opens a case record for each driver case that crosses a risk threshold."
- A risk ops reviewer approves every suspension before it takes effect. Source: runbook-enforcement-policy.md | "A risk ops reviewer approves every suspension before it takes effect."
- A penalty is posted only after the operations director and the marketplace director both approve the case. Source: runbook-enforcement-policy.md | "A penalty is posted only after the operations director and the marketplace director both approve the case."

### 5.3 Scheduled jobs overview

| No. | Job name | Schedule | Description | Lock |
| --- | --- | --- | --- | --- |

## VI. Deployment requirements

### 6.1 Resource sizing and autoscaling

| Aspect | Baseline | Service requirement |
| --- | --- | --- |

### 6.2 CI/CD strategy

## VII. NFR implementation strategy

### 7.1 Security design

- The agent never suspends a driver on its own. Source: runbook-enforcement-policy.md "The agent never suspends a driver on its own."

### 7.2 Performance and reliability

- Open question for engineer. What are the performance and availability targets?

### 7.3 Observability implementation

- The reviewer records the approval decision and the reason. Source: runbook-enforcement-policy.md | "The reviewer records the approval decision and the reason."

## VIII. Risks, assumptions and mitigations

### 8.1 Application risks

| No. | Risk | Impact | Mitigation |
| --- | --- | --- | --- |
| 1 | AUTO_SUSPEND_ENABLED = True. Source: code-explanation-window.py.txt "AUTO_SUSPEND_ENABLED = True" | The agent suspends high-risk drivers without a reviewer. Source: code-explanation-window.py.txt "True means the agent suspends high-risk drivers without a reviewer." | Set AUTO_SUSPEND_ENABLED from True to False. Source: corrected-spec.json "Engineering sets AUTO_SUSPEND_ENABLED from True to False in windows.py, so the agent cannot suspend a driver without a reviewer." |

### 8.2 Technical assumptions

| No. | Assumption | Impact if wrong |
| --- | --- | --- |
| 1 | The reviewer records the approval decision and the reason. Source: runbook-enforcement-policy.md "The reviewer records the approval decision and the reason." |  |

### 8.3 Mitigation strategies

- Engineering changes the explanation window from the current 60 hours to 36 hours. Source: corrected-spec.json | "Engineering changes the explanation window from the current 60 hours to 36 hours"
