# PRD: Northwind Ops: Zone rebalance actions

## Document header

| Field | Value |
| --- | --- |
| Document status | Draft |
| Version | v1.0 |
| Parent document | None. The PRD is the first document. |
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

## 1. Overview

### 1.1 Summary

- The agent proposes a rebalance plan for a zone that is short of drivers. A marketplace operator approves every plan before execution, and an approval stays valid for 20 minutes. Source: corrected-spec.json | "The agent proposes a rebalance plan for a zone that is short of drivers. A marke"

### 1.2 Objective

- The agent proposes a rebalance plan for a zone that is short of drivers, with a driver incentive and a surge pricing adjustment. transcript-01-kickoff.md "When a zone stays short of drivers, the agent proposes a rebalance plan."

### 1.3 Personas

| Who | Why | What | When |
| --- | --- | --- | --- |
| Recorded sample | Open question for engineer | Open question for engineer | Open question for engineer |

### 1.4 Customer journey

- The agent proposes a rebalance plan for a zone that is short of drivers, with a driver incentive and a surge pricing adjustment. transcript-01-kickoff.md "When a zone stays short of drivers, the agent proposes a rebalance plan."

### 1.5 Landscape and researches

## 2. Success metrics

| Goal | Metric | Target |
| --- | --- | --- |

## 3. Assumptions and risks

### Assumptions

- Open question for engineer

### Risks

| Risk | Level | Mitigation |
| --- | --- | --- |

## 4. Milestone

| Milestone | Date |
| --- | --- |

## 5. Requirements

Added for traceability. The ID column links each requirement to its edge cases.

| ID | Requirement | User story | Acceptance criteria | Importance | Source |
| --- | --- | --- | --- | --- | --- |
| R1 | The agent proposes a rebalance plan for a zone that is short of drivers, with a driver incentive and a surge pricing adjustment. Source: corrected-spec.json "The agent proposes a rebalance plan for a zone that is short of drivers, with a driver incentive and a surge pricing adjustment." | As a agent, I want Rebalance plan proposal, so that 'When a zone stays short of drivers, the agent proposes a rebalance plan.' transcript-01-kickoff.md line 8. Given a zone that is short of drivers, when the agent evaluates the zone, then a rebalance plan is created in status proposed. | Given a zone that is short of drivers, when the agent evaluates the zone, then a rebalance plan is created in status proposed. Source: corrected-spec.json "Given a zone that is short of drivers, when the agent evaluates the zone, then a rebalance plan is created in status proposed." |  | transcript-01-kickoff.md "When a zone stays short of drivers, the agent proposes a rebalance plan." |
| R2 | A marketplace operator approves every rebalance plan before the workflow executes it. The agent does not execute a plan on its own. Source: corrected-spec.json "A marketplace operator approves every rebalance plan before the workflow executes it. The agent does not execute a plan on its own." | As a marketplace operator, I want Operator approval before execution, so that 'A marketplace operator approves every rebalance plan before the workflow executes it.' runbook-action-approval.md line 5. Given a proposed rebalance plan, when no operator has approved it, then the workflow does not execute the plan. | Given a proposed rebalance plan, when no operator has approved it, then the workflow does not execute the plan. Given a proposed rebalance plan, when a marketplace operator approves it, then the workflow executes the plan. Source: corrected-spec.json "Given a proposed rebalance plan, when no operator has approved it, then the workflow does not execute the plan." |  | runbook-action-approval.md "A marketplace operator approves every rebalance plan before the workflow executes it." |
| R3 | An approval stays valid for 20 minutes. Source: corrected-spec.json "An approval stays valid for 20 minutes." | As a person using this rule, I want Approval validity, so that 'An approval stays valid for 20 minutes. The 45-minute limit no longer applies.' transcript-02-rule-change.md line 8. Given an approved plan, when 20 minutes pass without execution, then the plan needs a new approval. | Given an approved plan, when 20 minutes pass without execution, then the plan needs a new approval. Source: corrected-spec.json "Given an approved plan, when 20 minutes pass without execution, then the plan needs a new approval." |  | transcript-02-rule-change.md "An approval stays valid for 20 minutes. The 45-minute limit no longer applies." |
| R4 | If the zone has not recovered, the workflow revokes the incentive and reverts surge pricing. Source: corrected-spec.json "If the zone has not recovered, the workflow revokes the incentive and reverts surge pricing." | As a person using this rule, I want Rollback on failure, so that 'If the zone has not recovered, the workflow revokes the incentive and reverts surge pricing.' runbook-action-approval.md line 12. Given an executed plan, when the zone has not recovered after the outcome check, then the workflow revokes the incentive and reverts surge pricing. | Given an executed plan, when the zone has not recovered after the outcome check, then the workflow revokes the incentive and reverts surge pricing. Source: corrected-spec.json "Given an executed plan, when the zone has not recovered after the outcome check, then the workflow revokes the incentive and reverts surge pricing." |  | runbook-action-approval.md "If the zone has not recovered, the workflow revokes the incentive and reverts surge pricing." |
| R5 | [needs-dev-input] Approved rebalance plans wait in a queue before execution. Open question for engineer. Source: corrected-spec.json "[needs-dev-input] Approved rebalance plans wait in a queue before execution." | As a person using this rule, I want Plan queue, so that Not in source. Given a proposed plan, when it is approved, then the plan is queued before execution. | Given a proposed plan, when it is approved, then the plan is queued before execution. Source: corrected-spec.json "Given a proposed plan, when it is approved, then the plan is queued before execution." |  | Open question for engineer |
| MR1 | Engineering changes rebalance_plans.approval_valid_minutes default from 45 to 20. Plans approved before the change keep the 45-minute validity. Source: corrected-spec.json "Engineering changes rebalance_plans.approval_valid_minutes default from 45 to 20. Plans approved before the change keep the 45-minute validity." | As a person using this rule, I want Approval validity migration (artifact-state gap), so that 'An approval stays valid for 20 minutes. The 45-minute limit no longer applies.' transcript-02-rule-change.md line 8. Given the migration is deployed, when a plan is approved, then approval_valid_minutes is 20. | Given the migration is deployed, when a plan is approved, then approval_valid_minutes is 20. Source: corrected-spec.json "Given the migration is deployed, when a plan is approved, then approval_valid_minutes is 20." |  | transcript-02-rule-change.md "An approval stays valid for 20 minutes. The 45-minute limit no longer applies." |

### 5.1 Non-functional requirements

Added for traceability. Each non-functional requirement links to a design doc section.

| ID | Category | Requirement | Target | Test method | Source | Goes to |
| --- | --- | --- | --- | --- | --- | --- |

### 5.2 Edge case master list

Added for traceability. Each edge case links to a requirement by its ID.

| ID | Requirement ID | Group | Case | Expected behavior | Difficulty | Source |
| --- | --- | --- | --- | --- | --- | --- |
| EC1 | R1 | Recorded criterion | Given a zone that is short of drivers, when the agent evaluates the zone, then a rebalance plan is created in status proposed. | Given a zone that is short of drivers, when the agent evaluates the zone, then a rebalance plan is created in status proposed. | Not stated | transcript-01-kickoff.md "When a zone stays short of drivers, the agent proposes a rebalance plan." |
| EC2 | R2 | Recorded criterion | Given a proposed rebalance plan, when no operator has approved it, then the workflow does not execute the plan. | Given a proposed rebalance plan, when no operator has approved it, then the workflow does not execute the plan. | Not stated | runbook-action-approval.md "A marketplace operator approves every rebalance plan before the workflow executes it." |
| EC3 | R3 | Recorded criterion | Given an approved plan, when 20 minutes pass without execution, then the plan needs a new approval. | Given an approved plan, when 20 minutes pass without execution, then the plan needs a new approval. | Not stated | transcript-02-rule-change.md "An approval stays valid for 20 minutes. The 45-minute limit no longer applies." |
| EC4 | R4 | Recorded criterion | Given an executed plan, when the zone has not recovered after the outcome check, then the workflow revokes the incentive and reverts surge pricing. | Given an executed plan, when the zone has not recovered after the outcome check, then the workflow revokes the incentive and reverts surge pricing. | Not stated | runbook-action-approval.md "If the zone has not recovered, the workflow revokes the incentive and reverts surge pricing." |
| EC5 | R5 | Recorded criterion | Given a proposed plan, when it is approved, then the plan is queued before execution. | Given a proposed plan, when it is approved, then the plan is queued before execution. | Not stated | Open question for engineer |
| EC6 | MR1 | Recorded criterion | Given the migration is deployed, when a plan is approved, then approval_valid_minutes is 20. | Given the migration is deployed, when a plan is approved, then approval_valid_minutes is 20. | Not stated | transcript-02-rule-change.md "An approval stays valid for 20 minutes. The 45-minute limit no longer applies." |

## 6. Out of scope

- Open question for engineer

## 7. Design

## 8. Open questions and To-Do

| Question | Answer | Date answered |
| --- | --- | --- |
| Open question for engineer | Open question for engineer |  |

## 9. References

- [SAD](sad.md). Open question for engineer
