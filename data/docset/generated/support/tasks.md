# TASKS: Help centre tickets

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
| D1 | Which recorded rule the doc follows | Keep the recorded corrected spec; reopen the draft | Keep the recorded corrected spec | The recorded sample already applied the clarify answers. | Recorded sample | transcript-support.md "Customers open a ticket in the help centre with a subject and a description." | approved |

## Task list

| Task | Requirement | Acceptance criterion | Test | Owner role | Dependencies | Size | Completion criteria | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T1 | R1 | Given a signed-in customer, when they submit a subject and a description, then a ticket id is shown. Source: corrected-spec.json "Given a signed-in customer, when they submit a subject and a description, then a ticket id is shown." | Test T1: Given a signed-in customer, when they submit a subject and a description, then a ticket id is shown. | Recorded sample | none |  | transcript-support.md "Customers open a ticket in the help centre with a subject and a description." | transcript-support.md "Customers open a ticket in the help centre with a subject and a description." |
| T2 | R2 | Given a ticket whose subject or description contains urgent, when it is created, then a human agent is assigned within 15 minutes. Source: corrected-spec.json "Given a ticket whose subject or description contains urgent, when it is created, then a human agent is assigned within 15 minutes." | Test T2: Given a ticket whose subject or description contains urgent, when it is created, then a human agent is assigned within 15 minutes. | Recorded sample | none |  | transcript-support.md "A ticket with the word urgent goes to a human agent within 15 minutes." | transcript-support.md "A ticket with the word urgent goes to a human agent within 15 minutes." |
| T3 | R3 | Given a new ticket, when 4 hours pass, then a first reply has been sent. Source: corrected-spec.json "Given a new ticket, when 4 hours pass, then a first reply has been sent." | Test T3: Given a new ticket, when 4 hours pass, then a first reply has been sent. | Recorded sample | none |  | policy-support.md "Every new ticket receives a first reply within 4 hours." | policy-support.md "Every new ticket receives a first reply within 4 hours." |
