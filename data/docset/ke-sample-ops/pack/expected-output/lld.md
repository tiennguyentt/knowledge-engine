# LLD: Northwind Ops enforcement service

## Document header

| Field | Value |
| --- | --- |
| Version | v1.0 |
| Document status | Approved |
| Service or component | Enforcement service |
| Target language or framework | Current code: services/enforcement/windows.py. Source: code-explanation-window.py.txt "services/enforcement/windows.py: current production code (excerpt)" |
| Author | Engineering Lead |
| Reviewer | Product Lead |
| Created | 2026-12-31 |
| Last updated | 2026-12-31 |
| Classification |  |
| Parent document | [hld.md](hld.md) |

## Change history

| Date | Version | Change | Author |
| --- | --- | --- | --- |
| 2026-12-31 | v1.0 | After sample written from the approved HLD and the evidence files. | Engineering Lead |

## Decisions

| ID | Decision | Options considered | Chosen option | Why | Who decides | Source quote | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D1 | Explanation window stored in code and database | Keep 60 hours; change to 36 hours | Change EXPLANATION_WINDOW_HOURS and risk_cases.explanation_window_hours from 60 to 36 | The 60-hour window no longer applies, and the code and the database still use 60 hours. | Engineering Lead | transcript-02-rule-change.md "Not yet. The code and the database still use 60 hours." | approved |

## I. Source code structure

### 1.1 Tree structure

- services/enforcement/windows.py. Source: code-explanation-window.py.txt | "services/enforcement/windows.py"

### 1.2 Class and interface diagram

## II. Method signatures and algorithms

### 2.1 Component

#### 2.1.1 Method

| Method | Signature | Scope | Input parameters | Return values | HLD component |
| --- | --- | --- | --- | --- | --- |
| explanation_deadline | def explanation_deadline(detected_at): Source: code-explanation-window.py.txt "def explanation_deadline(detected_at):" |  | detected_at. Source: code-explanation-window.py.txt "def explanation_deadline(detected_at):" | detected_at + timedelta(hours=EXPLANATION_WINDOW_HOURS). Source: code-explanation-window.py.txt "return detected_at + timedelta(hours=EXPLANATION_WINDOW_HOURS)" | Explanation window |

#### 2.1.2 Flowchart or pseudo-code

- Return detected_at plus the explanation window hours. Source: code-explanation-window.py.txt | "return detected_at + timedelta(hours=EXPLANATION_WINDOW_HOURS)"

## III. Data architecture

### 3.1 Data dictionary

| Field name | Data type | Constraints | Default | HLD component |
| --- | --- | --- | --- | --- |
| driver_id | BIGINT | NOT NULL | No default declared. Source: db-enforcement-schema.sql "driver_id                BIGINT NOT NULL" | Case storage |
| risk_score | NUMERIC(4,2) | NOT NULL | No default declared. Source: db-enforcement-schema.sql "risk_score               NUMERIC(4,2) NOT NULL" | Case storage |
| status | TEXT | NOT NULL | open. Source: db-enforcement-schema.sql "status                   TEXT NOT NULL DEFAULT 'open'" | Case storage |
| explanation_window_hours | INTEGER | NOT NULL | 60. Source: db-enforcement-schema.sql "explanation_window_hours INTEGER NOT NULL DEFAULT 60" | Explanation window |
| reviewer_id | BIGINT | nullable. Source: db-enforcement-schema.sql "nullable: no reviewer decision recorded yet" | No default declared. Source: db-enforcement-schema.sql "reviewer_id              BIGINT,                         -- nullable: no reviewer decision recorded yet" | Suspension approval |
| detected_at | TIMESTAMPTZ | NOT NULL | No default declared. Source: db-enforcement-schema.sql "detected_at              TIMESTAMPTZ NOT NULL" | Case storage |
| suspended_at | TIMESTAMPTZ | No constraint declared. Source: db-enforcement-schema.sql "suspended_at             TIMESTAMPTZ" | No default declared. Source: db-enforcement-schema.sql "suspended_at             TIMESTAMPTZ" | Suspension approval |

### 3.2 Database DDL script and indexes

- CREATE TABLE risk_cases. Source: db-enforcement-schema.sql | "CREATE TABLE risk_cases ("
- explanation_window_hours INTEGER NOT NULL DEFAULT 60. Source: db-enforcement-schema.sql | "explanation_window_hours INTEGER NOT NULL DEFAULT 60"

## IV. Cache and performance implementation

### 4.1 Cache key patterns and TTL configuration

| Key pattern | TTL | HLD component |
| --- | --- | --- |

### 4.2 Cache implementation snippet

## V. Security and validation implementation

### 5.1 Authentication and authorization code pattern

| Aspect | Description | HLD component |
| --- | --- | --- |
| Suspension approval | A risk ops reviewer approves every suspension before it takes effect. Source: runbook-enforcement-policy.md "A risk ops reviewer approves every suspension before it takes effect." | Suspension approval |
| Penalty approval | A penalty is posted only after the operations director and the marketplace director both approve the case. Source: runbook-enforcement-policy.md "A penalty is posted only after the operations director and the marketplace director both approve the case." | Penalty posting |

### 5.2 Validation implementation details

- Each case record stores the driver id, the risk score and the detection time. Source: runbook-enforcement-policy.md "Each case record stores the driver id, the risk score and the detection time."

## VI. Integration, jobs and infrastructure code

### 6.1 Third-party client configuration

| Aspect | Description | HLD component |
| --- | --- | --- |

### 6.2 Scheduled job code structure

### 6.3 Infrastructure as code

## VII. Exception handling and observability

### 7.1 Exception handling and stack trace

| Aspect | Description | HLD component |
| --- | --- | --- |
| Second appeal | The appeal is rejected. Source: corrected-spec.json "Given a driver who already appealed, when the driver submits a second appeal, then the appeal is rejected." | Appeal handling |

### 7.2 Log statements and metrics code placement

- The reviewer records the approval decision and the reason. Source: runbook-enforcement-policy.md | "The reviewer records the approval decision and the reason."

## VIII. States

| State | Meaning | HLD component | Source |
| --- | --- | --- | --- |
| open | Default status of a new case record. Source: db-enforcement-schema.sql "TEXT NOT NULL DEFAULT 'open'" | Case storage | db-enforcement-schema.sql "open\ |
| pending_explanation | Open question for engineer | Explanation window | db-enforcement-schema.sql "pending_explanation" |
| pending_approval | The case waits for a reviewer. Source: corrected-spec.json "the case enters status pending_approval and the driver is not suspended." | Suspension approval | db-enforcement-schema.sql "pending_approval" |
| suspended | Open question for engineer | Suspension approval | db-enforcement-schema.sql "suspended" |
| closed | Open question for engineer | Case storage | db-enforcement-schema.sql "closed" |

## IX. Errors

| Error | Handling | HLD component | Source |
| --- | --- | --- | --- |
| Second appeal | Given a driver who already appealed, when the driver submits a second appeal, then the appeal is rejected. Source: corrected-spec.json "Given a driver who already appealed, when the driver submits a second appeal, then the appeal is rejected." | Appeal handling | runbook-enforcement-policy.md "A driver can appeal a suspension once, and the risk ops lead decides the appeal." |
| Penalty with one director | Given a case approved by the operations director only, when penalty posting runs, then no penalty is posted. Source: corrected-spec.json "Given a case approved by the operations director only, when penalty posting runs, then no penalty is posted." | Penalty posting | runbook-enforcement-policy.md "A penalty is posted only after the operations director and the marketplace director both approve the case." |
