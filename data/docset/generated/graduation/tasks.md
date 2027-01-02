# TASKS: Northwind Ops: Automation graduation

## Document header

| Field | Value |
| --- | --- |
| Document status | Draft |
| Version | v1.0 |
| Parent document | [lld.md](lld.md) |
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

## Task list

| Task | Requirement | Acceptance criterion | Test | Owner role | Dependencies | Size | Completion criteria | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T1 | R1 | Given a rule with 299 evaluations, when graduation is requested, then the rule is not eligible for automatic execution. Source: corrected-spec.json "Given a rule with 299 evaluations, when graduation is requested, then the rule is not eligible for automatic execution." | Test T1: Given a rule with 299 evaluations, when graduation is requested, then the rule is not eligible for automatic execution. | Recorded sample | none |  | transcript-02-rule-change.md "A rule moves to automatic execution only after 300 evaluations. The 150-evaluation minimum no longer applies." | transcript-02-rule-change.md "A rule moves to automatic execution only after 300 evaluations. The 150-evaluation minimum no longer applies." |
| T2 | R1 | Given a rule with 300 evaluations, when graduation is requested, then the rule is eligible for automatic execution. Source: corrected-spec.json "Given a rule with 300 evaluations, when graduation is requested, then the rule is eligible for automatic execution." | Test T2: Given a rule with 300 evaluations, when graduation is requested, then the rule is eligible for automatic execution. | Recorded sample | none |  | transcript-02-rule-change.md "A rule moves to automatic execution only after 300 evaluations. The 150-evaluation minimum no longer applies." | transcript-02-rule-change.md "A rule moves to automatic execution only after 300 evaluations. The 150-evaluation minimum no longer applies." |
| T3 | R2 | Given an eligible rule, when the ops sponsor approves the move, then the rule moves to automatic execution and the approval is recorded. Source: corrected-spec.json "Given an eligible rule, when the ops sponsor approves the move, then the rule moves to automatic execution and the approval is recorded." | Test T3: Given an eligible rule, when the ops sponsor approves the move, then the rule moves to automatic execution and the approval is recorded. | Recorded sample | none |  | policy-automation-governance.md "The ops sponsor approves every move to automatic execution, and the approval is recorded." | policy-automation-governance.md "The ops sponsor approves every move to automatic execution, and the approval is recorded." |
| T4 | R2 | Given an eligible rule, when the ops sponsor has not approved the move, then the rule stays advisory. Source: corrected-spec.json "Given an eligible rule, when the ops sponsor has not approved the move, then the rule stays advisory." | Test T4: Given an eligible rule, when the ops sponsor has not approved the move, then the rule stays advisory. | Recorded sample | none |  | policy-automation-governance.md "The ops sponsor approves every move to automatic execution, and the approval is recorded." | policy-automation-governance.md "The ops sponsor approves every move to automatic execution, and the approval is recorded." |
| T5 | R3 | Given a rule in automatic execution, when the data feed is stale, then automatic actions stop and the rule goes back to advice only. Source: corrected-spec.json "Given a rule in automatic execution, when the data feed is stale, then automatic actions stop and the rule goes back to advice only." | Test T5: Given a rule in automatic execution, when the data feed is stale, then automatic actions stop and the rule goes back to advice only. | Recorded sample | none |  | transcript-01-kickoff.md "When the data feed is stale, automatic actions stop and the rule goes back to advice only." | transcript-01-kickoff.md "When the data feed is stale, automatic actions stop and the rule goes back to advice only." |
| T6 | R4 | Given an automatic action, when it finishes, then a decision record with the rule id and the outcome is stored. Source: corrected-spec.json "Given an automatic action, when it finishes, then a decision record with the rule id and the outcome is stored." | Test T6: Given an automatic action, when it finishes, then a decision record with the rule id and the outcome is stored. | Recorded sample | none |  | policy-automation-governance.md "Every automatic action writes a decision record with the rule id and the outcome." | policy-automation-governance.md "Every automatic action writes a decision record with the rule id and the outcome." |
| T7 | R5 | Given a graduated rule, when the owner sets a review period, then a review task is created after that period. Source: corrected-spec.json "Given a graduated rule, when the owner sets a review period, then a review task is created after that period." | Test T7: Given a graduated rule, when the owner sets a review period, then a review task is created after that period. | Recorded sample | none |  | Open question for engineer | Open question for engineer |
