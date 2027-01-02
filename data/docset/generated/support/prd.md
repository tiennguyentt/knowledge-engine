# PRD: Help centre tickets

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
| D1 | Which recorded rule the doc follows | Keep the recorded corrected spec; reopen the draft | Keep the recorded corrected spec | The recorded sample already applied the clarify answers. | Recorded sample | transcript-support.md "Customers open a ticket in the help centre with a subject and a description." | approved |

## 1. Overview

### 1.1 Summary

- Customers open tickets. Urgent tickets go to a human. First reply follows the support policy. Source: corrected-spec.json | "Customers open tickets. Urgent tickets go to a human. First reply follows the su"

### 1.2 Objective

- The help centre lets a customer open a ticket with a subject and a description. transcript-support.md "Customers open a ticket in the help centre with a subject and a description."

### 1.3 Personas

| Who | Why | What | When |
| --- | --- | --- | --- |
| Recorded sample | Open question for engineer | Open question for engineer | Open question for engineer |

### 1.4 Customer journey

- The help centre lets a customer open a ticket with a subject and a description. transcript-support.md "Customers open a ticket in the help centre with a subject and a description."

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
| R1 | The help centre lets a customer open a ticket with a subject and a description. Source: corrected-spec.json "The help centre lets a customer open a ticket with a subject and a description." | As a person using this rule, I want Ticket intake, so that 'Customers open a ticket in the help centre with a subject and a description.' transcript-support.md line 3. Given a signed-in customer, when they submit a subject and a description, then a ticket id is shown. | Given a signed-in customer, when they submit a subject and a description, then a ticket id is shown. Source: corrected-spec.json "Given a signed-in customer, when they submit a subject and a description, then a ticket id is shown." |  | transcript-support.md "Customers open a ticket in the help centre with a subject and a description." |
| R2 | A ticket with the word urgent goes to a human agent within 15 minutes. Source: corrected-spec.json "A ticket with the word urgent goes to a human agent within 15 minutes." | As a person using this rule, I want Urgent ticket routing, so that 'A ticket with the word urgent goes to a human agent within 15 minutes.' transcript-support.md line 5. Given a ticket whose subject or description contains urgent, when it is created, then a human agent is assigned within 15 minutes. | Given a ticket whose subject or description contains urgent, when it is created, then a human agent is assigned within 15 minutes. Source: corrected-spec.json "Given a ticket whose subject or description contains urgent, when it is created, then a human agent is assigned within 15 minutes." |  | transcript-support.md "A ticket with the word urgent goes to a human agent within 15 minutes." |
| R3 | Every new ticket receives a first reply within 4 hours. Source: corrected-spec.json "Every new ticket receives a first reply within 4 hours." | As a person using this rule, I want First reply time, so that 'Every new ticket receives a first reply within 4 hours.' policy-support.md line 3. Given a new ticket, when 4 hours pass, then a first reply has been sent. | Given a new ticket, when 4 hours pass, then a first reply has been sent. Source: corrected-spec.json "Given a new ticket, when 4 hours pass, then a first reply has been sent." |  | policy-support.md "Every new ticket receives a first reply within 4 hours." |

### 5.1 Non-functional requirements

Added for traceability. Each non-functional requirement links to a design doc section.

| ID | Category | Requirement | Target | Test method | Source | Goes to |
| --- | --- | --- | --- | --- | --- | --- |

### 5.2 Edge case master list

Added for traceability. Each edge case links to a requirement by its ID.

| ID | Requirement ID | Group | Case | Expected behavior | Difficulty | Source |
| --- | --- | --- | --- | --- | --- | --- |
| EC1 | R1 | Recorded criterion | Given a signed-in customer, when they submit a subject and a description, then a ticket id is shown. | Given a signed-in customer, when they submit a subject and a description, then a ticket id is shown. | Not stated | transcript-support.md "Customers open a ticket in the help centre with a subject and a description." |
| EC2 | R2 | Recorded criterion | Given a ticket whose subject or description contains urgent, when it is created, then a human agent is assigned within 15 minutes. | Given a ticket whose subject or description contains urgent, when it is created, then a human agent is assigned within 15 minutes. | Not stated | transcript-support.md "A ticket with the word urgent goes to a human agent within 15 minutes." |
| EC3 | R3 | Recorded criterion | Given a new ticket, when 4 hours pass, then a first reply has been sent. | Given a new ticket, when 4 hours pass, then a first reply has been sent. | Not stated | policy-support.md "Every new ticket receives a first reply within 4 hours." |

## 6. Out of scope

- Open question for engineer

## 7. Design

## 8. Open questions and To-Do

| Question | Answer | Date answered |
| --- | --- | --- |
| Open question for engineer | Open question for engineer |  |

## 9. References

- [SAD](sad.md). Open question for engineer
