# TASKS: Northwind Ops: Zone rebalance actions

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
| D1 | Which recorded rule the doc follows | Keep the recorded corrected spec; reopen the draft | Keep the recorded corrected spec | The recorded sample already applied the clarify answers. | Recorded sample | transcript-01-kickoff.md "When a zone stays short of drivers, the agent proposes a rebalance plan." | approved |

## Task list

| Task | Requirement | Acceptance criterion | Test | Owner role | Dependencies | Size | Completion criteria | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T1 | R1 | Given a zone that is short of drivers, when the agent evaluates the zone, then a rebalance plan is created in status proposed. Source: corrected-spec.json "Given a zone that is short of drivers, when the agent evaluates the zone, then a rebalance plan is created in status proposed." | Test T1: Given a zone that is short of drivers, when the agent evaluates the zone, then a rebalance plan is created in status proposed. | Recorded sample | none |  | transcript-01-kickoff.md "When a zone stays short of drivers, the agent proposes a rebalance plan." | transcript-01-kickoff.md "When a zone stays short of drivers, the agent proposes a rebalance plan." |
| T2 | R2 | Given a proposed rebalance plan, when no operator has approved it, then the workflow does not execute the plan. Source: corrected-spec.json "Given a proposed rebalance plan, when no operator has approved it, then the workflow does not execute the plan." | Test T2: Given a proposed rebalance plan, when no operator has approved it, then the workflow does not execute the plan. | Recorded sample | none |  | runbook-action-approval.md "A marketplace operator approves every rebalance plan before the workflow executes it." | runbook-action-approval.md "A marketplace operator approves every rebalance plan before the workflow executes it." |
| T3 | R2 | Given a proposed rebalance plan, when a marketplace operator approves it, then the workflow executes the plan. Source: corrected-spec.json "Given a proposed rebalance plan, when a marketplace operator approves it, then the workflow executes the plan." | Test T3: Given a proposed rebalance plan, when a marketplace operator approves it, then the workflow executes the plan. | Recorded sample | none |  | runbook-action-approval.md "A marketplace operator approves every rebalance plan before the workflow executes it." | runbook-action-approval.md "A marketplace operator approves every rebalance plan before the workflow executes it." |
| T4 | R3 | Given an approved plan, when 20 minutes pass without execution, then the plan needs a new approval. Source: corrected-spec.json "Given an approved plan, when 20 minutes pass without execution, then the plan needs a new approval." | Test T4: Given an approved plan, when 20 minutes pass without execution, then the plan needs a new approval. | Recorded sample | none |  | transcript-02-rule-change.md "An approval stays valid for 20 minutes. The 45-minute limit no longer applies." | transcript-02-rule-change.md "An approval stays valid for 20 minutes. The 45-minute limit no longer applies." |
| T5 | R4 | Given an executed plan, when the zone has not recovered after the outcome check, then the workflow revokes the incentive and reverts surge pricing. Source: corrected-spec.json "Given an executed plan, when the zone has not recovered after the outcome check, then the workflow revokes the incentive and reverts surge pricing." | Test T5: Given an executed plan, when the zone has not recovered after the outcome check, then the workflow revokes the incentive and reverts surge pricing. | Recorded sample | none |  | runbook-action-approval.md "If the zone has not recovered, the workflow revokes the incentive and reverts surge pricing." | runbook-action-approval.md "If the zone has not recovered, the workflow revokes the incentive and reverts surge pricing." |
| T6 | R5 | Given a proposed plan, when it is approved, then the plan is queued before execution. Source: corrected-spec.json "Given a proposed plan, when it is approved, then the plan is queued before execution." | Test T6: Given a proposed plan, when it is approved, then the plan is queued before execution. | Recorded sample | none |  | Open question for engineer | Open question for engineer |
| T7 | MR1 | Given the migration is deployed, when a plan is approved, then approval_valid_minutes is 20. Source: corrected-spec.json "Given the migration is deployed, when a plan is approved, then approval_valid_minutes is 20." | Test T7: Given the migration is deployed, when a plan is approved, then approval_valid_minutes is 20. | Recorded sample | none |  | transcript-02-rule-change.md "An approval stays valid for 20 minutes. The 45-minute limit no longer applies." | transcript-02-rule-change.md "An approval stays valid for 20 minutes. The 45-minute limit no longer applies." |
