# PRD: Northwind Ops driver risk enforcement

## Document header

| Field | Value |
| --- | --- |
| Target date |  |
| Epic link |  |
| Document status | Approved |
| Person in charge | Product Lead |
| Designs |  |
| Reference documents | corrected-spec.json |
| Version | v1.0 |
| Reviewer | Risk Ops Lead |
| Created | 2026-12-31 |
| Last updated | 2026-12-31 |
| Parent document | None. The PRD is the first document. |

## Change history

| Date | Version | Change | Author |
| --- | --- | --- | --- |
| 2026-12-31 | v1.0 | After sample written from the corrected spec and the evidence files. | Product Lead |

## Decisions

| ID | Decision | Options considered | Chosen option | Why | Who decides | Source quote | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D1 | Which suspension rule the spec follows | Keep the written runbook; change the runbook to match the kickoff decision | Keep the written runbook | The recorded clarify answer keeps reviewer approval until the runbook is amended. | Product Lead | runbook-enforcement-policy.md "A risk ops reviewer approves every suspension before it takes effect." | approved |
| D2 | Driver explanation window | 60 hours; 36 hours | 36 hours | The later rule change says the 60-hour window no longer applies. | Risk Ops Lead | transcript-02-rule-change.md "The driver has 36 hours to submit an explanation in the driver app. The 60-hour window no longer applies." | approved |
| D3 | Backup approver when the assigned reviewer is away | Keep the reviewer approval rule and list the backup approver as an open owner decision; let the agent suspend the driver when the reviewer is away | Keep the reviewer approval rule and list the backup approver as an open owner decision | The sources do not name a backup approver. | Product Lead | transcript-02-rule-change.md "If the assigned reviewer is away, we have not decided who approves the suspension." | approved |
| D4 | Reviewer decision deadline | Drop the 12-hour deadline and keep the decision record as an assumption; keep 12 hours and mark it as needing owner input | Drop the 12-hour deadline and keep the decision record as an assumption | No source sets a reviewer decision deadline. | Product Lead | runbook-enforcement-policy.md "The reviewer records the approval decision and the reason." | approved |

## 1. Overview

### 1.1 Summary

- The risk engine opens driver risk cases. A risk ops reviewer approves every suspension. Drivers explain within 36 hours, and a penalty is posted only after two director approvals. Source: corrected-spec.json | "The risk engine opens driver risk cases. A risk ops reviewer approves every suspension. Drivers explain within 36 hours, and a penalty is posted only after two director approvals."

### 1.2 Objective

- A risk ops reviewer approves every suspension before it takes effect. Source: runbook-enforcement-policy.md | "A risk ops reviewer approves every suspension before it takes effect."

### 1.3 Personas

| Who | Why | What | When |
| --- | --- | --- | --- |
| Risk ops reviewer | Suspension still needs a person. Source: transcript-02-rule-change.md "Suspension still needs a person." | A risk ops reviewer approves every suspension before it takes effect. Source: runbook-enforcement-policy.md "A risk ops reviewer approves every suspension before it takes effect." | Before the suspension takes effect. Source: runbook-enforcement-policy.md "before it takes effect." |
| Driver | The driver has 36 hours to submit an explanation in the driver app. Source: transcript-02-rule-change.md "The driver has 36 hours to submit an explanation in the driver app." | The driver submits an explanation in the driver app. Source: transcript-02-rule-change.md "submit an explanation in the driver app" | Within 36 hours. Source: transcript-02-rule-change.md "The driver has 36 hours to submit an explanation in the driver app." |
| Risk ops lead | A driver can appeal a suspension once, and the risk ops lead decides the appeal. Source: runbook-enforcement-policy.md "A driver can appeal a suspension once, and the risk ops lead decides the appeal." | The risk ops lead decides the appeal. Source: runbook-enforcement-policy.md "the risk ops lead decides the appeal." | After a driver appeals. Source: runbook-enforcement-policy.md "A driver can appeal a suspension once" |

### 1.4 Customer journey

- The risk engine opens a case record for each driver case that crosses a risk threshold. Source: runbook-enforcement-policy.md | "The risk engine opens a case record for each driver case that crosses a risk threshold."
- The driver has 36 hours to submit an explanation in the driver app. Source: transcript-02-rule-change.md | "The driver has 36 hours to submit an explanation in the driver app."
- A risk ops reviewer approves every suspension before it takes effect. Source: runbook-enforcement-policy.md | "A risk ops reviewer approves every suspension before it takes effect."
- A penalty is posted only after the operations director and the marketplace director both approve the case. Source: runbook-enforcement-policy.md | "A penalty is posted only after the operations director and the marketplace director both approve the case."
- A driver can appeal a suspension once, and the risk ops lead decides the appeal. Source: runbook-enforcement-policy.md | "A driver can appeal a suspension once, and the risk ops lead decides the appeal."

### 1.5 Landscape and researches

## 2. Success metrics

| Goal | Metric | Target |
| --- | --- | --- |

## 3. Assumptions and risks

### Assumptions

- The reviewer records the approval decision and the reason. No source sets a reviewer decision deadline. Source: corrected-spec.json | "[needs-owner-input] The reviewer records the approval decision and the reason. No source sets a reviewer decision deadline."

### Risks

| Risk | Level | Mitigation |
| --- | --- | --- |
| The agent suspends high-risk drivers without a reviewer. Source: code-explanation-window.py.txt "AUTO_SUSPEND_ENABLED = True" |  | A risk ops reviewer approves every suspension before it takes effect. Source: runbook-enforcement-policy.md "A risk ops reviewer approves every suspension before it takes effect." |

## 4. Milestone

| Milestone | Date |
| --- | --- |

## 5. Requirements

Added for traceability. The ID column links each requirement to its edge cases.

| ID | Requirement | User story | Acceptance criteria | Importance | Source |
| --- | --- | --- | --- | --- | --- |
| R1 | The risk engine opens a case record for each driver case that crosses a risk threshold, with the driver id and the risk score. Source: corrected-spec.json "The risk engine opens a case record for each driver case that crosses a risk threshold, with the driver id and the risk score." | As a person using this rule, I want Case intake, so that 'The risk engine scores each driver case and opens a case record with the driver id and the risk score.' transcript-01-kickoff.md line 8. Given a driver case that crosses a risk threshold, when the risk engine scores it, then a case record is created with the driver id and the risk score. | Given a driver case that crosses a risk threshold, when the risk engine scores it, then a case record is created with the driver id and the risk score. Source: corrected-spec.json "Given a driver case that crosses a risk threshold, when the risk engine scores it, then a case record is created with the driver id and the risk score." |  | transcript-01-kickoff.md "The risk engine scores each driver case and opens a case record with the driver id and the risk score." |
| R2 | A risk ops reviewer approves every suspension before it takes effect, including cases with a risk score of 0.88 or higher. The agent never suspends a driver on its own. Source: corrected-spec.json "A risk ops reviewer approves every suspension before it takes effect, including cases with a risk score of 0.88 or higher. The agent never suspends a driver on its own." | As a reviewer, I want Reviewer approval before suspension, so that 'A risk ops reviewer approves every suspension before it takes effect.' runbook-enforcement-policy.md line 8. Given a case with a risk score of 0.88 or higher, when the risk engine scores it, then the case enters status pending_approval and the driver is not suspended. | Given a case with a risk score of 0.88 or higher, when the risk engine scores it, then the case enters status pending_approval and the driver is not suspended. Source: corrected-spec.json "Given a case with a risk score of 0.88 or higher, when the risk engine scores it, then the case enters status pending_approval and the driver is not suspended." Given a case in status pending_approval, when a risk ops reviewer approves it, then the suspension takes effect and the reviewer id is recorded. Source: corrected-spec.json "Given a case in status pending_approval, when a risk ops reviewer approves it, then the suspension takes effect and the reviewer id is recorded." |  | runbook-enforcement-policy.md "A risk ops reviewer approves every suspension before it takes effect." |
| R3 | The driver has 36 hours to submit an explanation in the driver app. Source: corrected-spec.json "The driver has 36 hours to submit an explanation in the driver app." | As a driver, I want Driver explanation window, so that 'The driver has 36 hours to submit an explanation in the driver app. The 60-hour window no longer applies.' transcript-02-rule-change.md line 8. Given an open case, when the driver opens the driver app, then the app shows the hours left of the 36-hour explanation window. | Given an open case, when the driver opens the driver app, then the app shows the hours left of the 36-hour explanation window. Source: corrected-spec.json "Given an open case, when the driver opens the driver app, then the app shows the hours left of the 36-hour explanation window." |  | transcript-02-rule-change.md "The driver has 36 hours to submit an explanation in the driver app. The 60-hour window no longer applies." |
| R4 | A penalty is posted only after the operations director and the marketplace director both approve the case. Source: corrected-spec.json "A penalty is posted only after the operations director and the marketplace director both approve the case." | As a person using this rule, I want Penalty posting after two approvals, so that 'A penalty is posted only after the operations director and the marketplace director both approve the case.' runbook-enforcement-policy.md line 15. Given a case approved by the operations director only, when penalty posting runs, then no penalty is posted. | Given a case approved by the operations director only, when penalty posting runs, then no penalty is posted. Source: corrected-spec.json "Given a case approved by the operations director only, when penalty posting runs, then no penalty is posted." Given a case approved by both directors, when penalty posting runs, then the penalty is posted to the driver account. Source: corrected-spec.json "Given a case approved by both directors, when penalty posting runs, then the penalty is posted to the driver account." |  | runbook-enforcement-policy.md "A penalty is posted only after the operations director and the marketplace director both approve the case." |
| R5 | The reviewer records the approval decision and the reason. No source sets a reviewer decision deadline. Source: corrected-spec.json "[needs-owner-input] The reviewer records the approval decision and the reason. No source sets a reviewer decision deadline." | As a person using this rule, I want Reviewer decision record, so that 'The reviewer records the approval decision and the reason.' runbook-enforcement-policy.md line 16. Given a reviewer decision on a case, when the reviewer saves it, then the decision and the reason are stored on the case. | Given a reviewer decision on a case, when the reviewer saves it, then the decision and the reason are stored on the case. Source: corrected-spec.json "Given a reviewer decision on a case, when the reviewer saves it, then the decision and the reason are stored on the case." |  | runbook-enforcement-policy.md "The reviewer records the approval decision and the reason." |
| R6 | Review session storage. Open question for engineer | As a person using this rule, I want Review session storage, so that Not in source. Given an interrupted review, when the reviewer reopens the case within 20 minutes, then the review draft is restored. | Given an interrupted review, when the reviewer reopens the case within 20 minutes, then the review draft is restored. Source: corrected-spec.json "Given an interrupted review, when the reviewer reopens the case within 20 minutes, then the review draft is restored." |  |  |
| R7 | Enforcement records are retained for 5 years. Source: runbook-enforcement-policy.md "Enforcement records are retained for 5 years." | As a person using this rule, I want Enforcement record retention, so that 'Enforcement records are retained for 5 years.' runbook-enforcement-policy.md line 22. Given a closed case, when 5 years have not passed after closure, then the enforcement record is still stored. | Given a closed case, when 5 years have not passed after closure, then the enforcement record is still stored. Source: corrected-spec.json "Given a closed case, when 5 years have not passed after closure, then the enforcement record is still stored." |  | runbook-enforcement-policy.md "Enforcement records are retained for 5 years." |
| R8 | A driver can appeal a suspension once, and the risk ops lead decides the appeal. Source: runbook-enforcement-policy.md "A driver can appeal a suspension once, and the risk ops lead decides the appeal." | As a driver, I want Driver appeal, so that 'A driver can appeal a suspension once, and the risk ops lead decides the appeal.' runbook-enforcement-policy.md line 19. Given a suspended driver, when the driver submits an appeal, then the appeal is assigned to the risk ops lead. | Given a suspended driver, when the driver submits an appeal, then the appeal is assigned to the risk ops lead. Source: corrected-spec.json "Given a suspended driver, when the driver submits an appeal, then the appeal is assigned to the risk ops lead." Given a driver who already appealed, when the driver submits a second appeal, then the appeal is rejected. Source: corrected-spec.json "Given a driver who already appealed, when the driver submits a second appeal, then the appeal is rejected." |  | runbook-enforcement-policy.md "A driver can appeal a suspension once, and the risk ops lead decides the appeal." |
| MR1 | Engineering changes the explanation window from the current 60 hours to 36 hours. Source: corrected-spec.json "Engineering changes the explanation window from the current 60 hours to 36 hours" | As a person using this rule, I want Explanation window migration (artifact-state gap), so that 'The driver has 36 hours to submit an explanation in the driver app. The 60-hour window no longer applies.' transcript-02-rule-change.md line 8. Given the migration is deployed, when a case is opened, then the explanation deadline is 36 hours after detected_at. | Given the migration is deployed, when a case is opened, then the explanation deadline is 36 hours after detected_at. Source: corrected-spec.json "Given the migration is deployed, when a case is opened, then the explanation deadline is 36 hours after detected_at." Given a case opened before the migration, when deadlines are computed, then the 60-hour window applies. Source: corrected-spec.json "Given a case opened before the migration, when deadlines are computed, then the 60-hour window applies." |  | code-explanation-window.py.txt "EXPLANATION_WINDOW_HOURS = 60" |
| MR2 | Engineering sets AUTO_SUSPEND_ENABLED from True to False in windows.py, so the agent cannot suspend a driver without a reviewer. Source: corrected-spec.json "Engineering sets AUTO_SUSPEND_ENABLED from True to False in windows.py, so the agent cannot suspend a driver without a reviewer." | As a person using this rule, I want Suspension mode migration (artifact-state gap), so that 'A risk ops reviewer approves every suspension before it takes effect.' runbook-enforcement-policy.md line 8. Given the migration is deployed, when a case with a risk score of 0.88 or higher is scored, then the case waits for a reviewer and AUTO_SUSPEND_ENABLED is False. | Given the migration is deployed, when a case with a risk score of 0.88 or higher is scored, then the case waits for a reviewer and AUTO_SUSPEND_ENABLED is False. Source: corrected-spec.json "Given the migration is deployed, when a case with a risk score of 0.88 or higher is scored, then the case waits for a reviewer and AUTO_SUSPEND_ENABLED is False." |  | code-explanation-window.py.txt "AUTO_SUSPEND_ENABLED = True" |

### 5.1 Non-functional requirements

Added for traceability. Each non-functional requirement links to a design doc section.

| ID | Category | Requirement | Target | Test method | Source | Goes to |
| --- | --- | --- | --- | --- | --- | --- |
| NFR1 | privacy | Retain enforcement records. | 5 years | Close a case and check that the enforcement record is still stored before 5 years have passed after closure. | runbook-enforcement-policy.md "Enforcement records are retained for 5 years." | SAD 2.2 NFR targets; HLD 1.3 Expected scale and SLA |

### 5.2 Edge case master list

Added for traceability. Each edge case links to a requirement by its ID.

| ID | Requirement ID | Group | Case | Expected behavior | Difficulty | Source |
| --- | --- | --- | --- | --- | --- | --- |
| EC1 | R1 | Case intake | The driver id is missing. | The database requires a driver id. | Not stated | db-enforcement-schema.sql "driver_id                BIGINT NOT NULL" |
| EC2 | R2 | Suspension | The risk score is 0.88 or higher. | The case enters status pending_approval. The driver is not suspended. | Not stated | corrected-spec.json "Given a case with a risk score of 0.88 or higher, when the risk engine scores it, then the case enters status pending_approval and the driver is not suspended." |
| EC3 | R2 | Suspension | The assigned reviewer is away. | Open question for engineer. Who approves the suspension? | Not stated | transcript-02-rule-change.md "If the assigned reviewer is away, we have not decided who approves the suspension." |
| EC4 | R3 | Explanation | The previous 60-hour window is used. | The 60-hour window no longer applies. The driver has 36 hours to submit an explanation. | Not stated | transcript-02-rule-change.md "The driver has 36 hours to submit an explanation in the driver app. The 60-hour window no longer applies." |
| EC5 | R4 | Penalty | Only the operations director approved the case. | No penalty is posted. | Not stated | corrected-spec.json "Given a case approved by the operations director only, when penalty posting runs, then no penalty is posted." |
| EC6 | R5 | Review record | No reviewer decision has been recorded yet. | The reviewer id can be null. | Not stated | db-enforcement-schema.sql "reviewer_id              BIGINT,                         -- nullable: no reviewer decision recorded yet" |
| EC7 | R6 | Review session | The reviewer reopens an interrupted review within 20 minutes. | The review draft is restored. | Not stated | corrected-spec.json "Given an interrupted review, when the reviewer reopens the case within 20 minutes, then the review draft is restored." |
| EC8 | R7 | Records | The case is closed, and 5 years have not passed after closure. | The enforcement record is still stored. | Not stated | corrected-spec.json "Given a closed case, when 5 years have not passed after closure, then the enforcement record is still stored." |
| EC9 | R8 | Appeals | The driver submits a second appeal. | The appeal is rejected. | Not stated | corrected-spec.json "Given a driver who already appealed, when the driver submits a second appeal, then the appeal is rejected." |
| EC10 | MR1 | Migration | The case was opened before the migration. | The 60-hour window applies. | Not stated | corrected-spec.json "Given a case opened before the migration, when deadlines are computed, then the 60-hour window applies." |
| EC11 | MR2 | Migration | After migration, the risk engine scores a case with a risk score of 0.88 or higher. | The case waits for a reviewer. AUTO_SUSPEND_ENABLED is False. | Not stated | corrected-spec.json "Given the migration is deployed, when a case with a risk score of 0.88 or higher is scored, then the case waits for a reviewer and AUTO_SUSPEND_ENABLED is False." |

## 6. Out of scope

- Merchant and customer risk cases. Source: corrected-spec.json | "Merchant and customer risk cases"
- Changes to the risk scoring model. Source: corrected-spec.json | "Changes to the risk scoring model"
- Backup approver when the assigned reviewer is away, until the owner decides. Source: corrected-spec.json | "Backup approver when the assigned reviewer is away, until the owner decides"

## 7. Design

## 8. Open questions and To-Do

| Question | Answer | Date answered |
| --- | --- | --- |
| If the assigned reviewer is away, who approves the suspension? Source: corrected-spec.json "If the assigned reviewer is away, who approves the suspension?" Open question for engineer | Keep the reviewer approval rule and list the backup approver as an open owner decision. Source: corrected-spec.json "Keep the reviewer approval rule and list the backup approver as an open owner decision" |  |
| Review session storage has no source citation. Source: corrected-spec.json "[needs-dev-input] Review session state persists server-side with a 20-minute TTL so a reviewer can resume a case after a page reload." | Open question for engineer |  |

## 9. References

- [SAD](sad.md). Source: corrected-spec.json | "Northwind Ops: Driver risk enforcement"
- corrected-spec.json. Source: corrected-spec.json | "feature_name"
- transcript-01-kickoff.md. Source: transcript-01-kickoff.md | "Northwind Ops: Kickoff meeting (driver risk enforcement)"
- transcript-02-rule-change.md. Source: transcript-02-rule-change.md | "Northwind Ops: Enforcement rule change meeting"
- runbook-enforcement-policy.md. Source: runbook-enforcement-policy.md | "Northwind Ops Enforcement Runbook (published, v1.4)"
- code-explanation-window.py.txt. Source: code-explanation-window.py.txt | "services/enforcement/windows.py"
- db-enforcement-schema.sql. Source: db-enforcement-schema.sql | "CREATE TABLE risk_cases"
