# PRD: Northwind Ops: Automation graduation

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
| D1 | Which recorded rule the doc follows | Keep the recorded corrected spec; reopen the draft | Keep the recorded corrected spec | The recorded sample already applied the clarify answers. | Recorded sample | transcript-02-rule-change.md "A rule moves to automatic execution only after 300 evaluations. The 150-evaluation minimum no longer applies." | approved |

## 1. Overview

### 1.1 Summary

- An advisory rule moves to automatic execution only after 300 evaluations and a recorded approval by the ops sponsor. Source: corrected-spec.json | "An advisory rule moves to automatic execution only after 300 evaluations and a r"

### 1.2 Objective

- A rule moves to automatic execution only after 300 evaluations. transcript-02-rule-change.md "A rule moves to automatic execution only after 300 evaluations. The 150-evaluation minimum no longer applies."

### 1.3 Personas

| Who | Why | What | When |
| --- | --- | --- | --- |
| Recorded sample | Open question for engineer | Open question for engineer | Open question for engineer |

### 1.4 Customer journey

- A rule moves to automatic execution only after 300 evaluations. transcript-02-rule-change.md "A rule moves to automatic execution only after 300 evaluations. The 150-evaluation minimum no longer applies."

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
| R1 | A rule moves to automatic execution only after 300 evaluations. Source: corrected-spec.json "A rule moves to automatic execution only after 300 evaluations." | As a person using this rule, I want Minimum evaluations, so that 'A rule moves to automatic execution only after 300 evaluations. The 150-evaluation minimum no longer applies.' transcript-02-rule-change.md line 8. Given a rule with 299 evaluations, when graduation is requested, then the rule is not eligible for automatic execution. | Given a rule with 299 evaluations, when graduation is requested, then the rule is not eligible for automatic execution. Given a rule with 300 evaluations, when graduation is requested, then the rule is eligible for automatic execution. Source: corrected-spec.json "Given a rule with 299 evaluations, when graduation is requested, then the rule is not eligible for automatic execution." |  | transcript-02-rule-change.md "A rule moves to automatic execution only after 300 evaluations. The 150-evaluation minimum no longer applies." |
| R2 | The ops sponsor approves every move to automatic execution, and the approval is recorded. Source: corrected-spec.json "The ops sponsor approves every move to automatic execution, and the approval is recorded." | As a person using this rule, I want Graduation sign-off, so that 'The ops sponsor approves every move to automatic execution, and the approval is recorded.' policy-automation-governance.md line 5. Given an eligible rule, when the ops sponsor approves the move, then the rule moves to automatic execution and the approval is recorded. | Given an eligible rule, when the ops sponsor approves the move, then the rule moves to automatic execution and the approval is recorded. Given an eligible rule, when the ops sponsor has not approved the move, then the rule stays advisory. Source: corrected-spec.json "Given an eligible rule, when the ops sponsor approves the move, then the rule moves to automatic execution and the approval is recorded." |  | policy-automation-governance.md "The ops sponsor approves every move to automatic execution, and the approval is recorded." |
| R3 | When the data feed is stale, automatic actions stop and the rule goes back to advice only. Source: corrected-spec.json "When the data feed is stale, automatic actions stop and the rule goes back to advice only." | As a person using this rule, I want Stale data fallback, so that 'When the data feed is stale, automatic actions stop and the rule goes back to advice only.' policy-automation-governance.md line 8. Given a rule in automatic execution, when the data feed is stale, then automatic actions stop and the rule goes back to advice only. | Given a rule in automatic execution, when the data feed is stale, then automatic actions stop and the rule goes back to advice only. Source: corrected-spec.json "Given a rule in automatic execution, when the data feed is stale, then automatic actions stop and the rule goes back to advice only." |  | transcript-01-kickoff.md "When the data feed is stale, automatic actions stop and the rule goes back to advice only." |
| R4 | Every automatic action writes a decision record with the rule id and the outcome before the next action starts. Source: corrected-spec.json "Every automatic action writes a decision record with the rule id and the outcome before the next action starts." | As a person using this rule, I want Decision record, so that 'Every automatic action writes a decision record with the rule id and the outcome.' policy-automation-governance.md line 11. Given an automatic action, when it finishes, then a decision record with the rule id and the outcome is stored. | Given an automatic action, when it finishes, then a decision record with the rule id and the outcome is stored. Source: corrected-spec.json "Given an automatic action, when it finishes, then a decision record with the rule id and the outcome is stored." |  | policy-automation-governance.md "Every automatic action writes a decision record with the rule id and the outcome." |
| R5 | [needs-owner-input] No source sets a review period for graduated rules. Open question for engineer. Source: corrected-spec.json "[needs-owner-input] No source sets a review period for graduated rules." | As a person using this rule, I want Graduation review period, so that Not in source. Given a graduated rule, when the owner sets a review period, then a review task is created after that period. | Given a graduated rule, when the owner sets a review period, then a review task is created after that period. Source: corrected-spec.json "Given a graduated rule, when the owner sets a review period, then a review task is created after that period." |  | Open question for engineer |

### 5.1 Non-functional requirements

Added for traceability. Each non-functional requirement links to a design doc section.

| ID | Category | Requirement | Target | Test method | Source | Goes to |
| --- | --- | --- | --- | --- | --- | --- |

### 5.2 Edge case master list

Added for traceability. Each edge case links to a requirement by its ID.

| ID | Requirement ID | Group | Case | Expected behavior | Difficulty | Source |
| --- | --- | --- | --- | --- | --- | --- |
| EC1 | R1 | Recorded criterion | Given a rule with 299 evaluations, when graduation is requested, then the rule is not eligible for automatic execution. Open question for engineer | Given a rule with 299 evaluations, when graduation is requested, then the rule is not eligible for automatic execution. Open question for engineer | Not stated | transcript-02-rule-change.md "A rule moves to automatic execution only after 300 evaluations. The 150-evaluation minimum no longer applies." |
| EC2 | R2 | Recorded criterion | Given an eligible rule, when the ops sponsor approves the move, then the rule moves to automatic execution and the approval is recorded. | Given an eligible rule, when the ops sponsor approves the move, then the rule moves to automatic execution and the approval is recorded. | Not stated | policy-automation-governance.md "The ops sponsor approves every move to automatic execution, and the approval is recorded." |
| EC3 | R3 | Recorded criterion | Given a rule in automatic execution, when the data feed is stale, then automatic actions stop and the rule goes back to advice only. | Given a rule in automatic execution, when the data feed is stale, then automatic actions stop and the rule goes back to advice only. | Not stated | transcript-01-kickoff.md "When the data feed is stale, automatic actions stop and the rule goes back to advice only." |
| EC4 | R4 | Recorded criterion | Given an automatic action, when it finishes, then a decision record with the rule id and the outcome is stored. | Given an automatic action, when it finishes, then a decision record with the rule id and the outcome is stored. | Not stated | policy-automation-governance.md "Every automatic action writes a decision record with the rule id and the outcome." |
| EC5 | R5 | Recorded criterion | Given a graduated rule, when the owner sets a review period, then a review task is created after that period. | Given a graduated rule, when the owner sets a review period, then a review task is created after that period. | Not stated | Open question for engineer |

## 6. Out of scope

- Open question for engineer

## 7. Design

## 8. Open questions and To-Do

| Question | Answer | Date answered |
| --- | --- | --- |
| Open question for engineer | Open question for engineer |  |

## 9. References

- [SAD](sad.md). Open question for engineer
