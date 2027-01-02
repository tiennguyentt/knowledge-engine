# PRD: [Feature name]

Format source: "PRD - Template", plus the two AI app PRDs written by the product owner of those pages. Section order follows those PRDs. The template adds Open questions and To-Do.

## Document header

| Field (English) | Original label | Value |
| --- | --- | --- |
| Target date | Target date | [YYYY-MM-DD] |
| Epic link | Epic Link | [link] |
| Document status | Document status | [DRAFT] / Ready for review / Approved / Rejected |
| Person in charge | PIC members | [role] |
| Designs | Designs | [link] |
| Reference documents | Refs Docs | [link] |
| Version | Version | [vX.Y] |
| Reviewer | Reviewer | [role] |
| Created | Created | [YYYY-MM-DD] |
| Last updated | Last updated | [YYYY-MM-DD] |
| Parent document | Parent document | None. The PRD is the first document. |

## Change history

| Date | Version | Change | Author |
| --- | --- | --- | --- |
| [YYYY-MM-DD] | [vX.Y] | [change] | [role] |

## Decisions

| ID | Decision | Options considered | Chosen option | Why | Who decides | Source quote | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [D1] | [decision] | [options] | [chosen] | [why] | [role] | [file] "[quote]" | proposed / approved |

## 1. Overview

### 1.1 Summary

[summary]

### 1.2 Objective

[objective]

### 1.3 Personas

| Who | Why | What | When |
| --- | --- | --- | --- |
| [user] | [need] | [action] | [moment] |

### 1.4 Customer journey

[journey]

### 1.5 Landscape and researches

Original: Landscape & Researches

[research]

## 2. Success metrics

Original: Success Metrics

| Goal | Metric | Target |
| --- | --- | --- |
| [goal] | [metric] | [target] |

## 3. Assumptions and risks

Original: Assumption & risks

### Assumptions

[assumptions]

### Risks

| Risk | Level | Mitigation |
| --- | --- | --- |
| [risk] | [level] | [mitigation] |

## 4. Milestone

| Milestone | Date |
| --- | --- |
| [milestone] | [YYYY-MM-DD] |

## 5. Requirements

Added for traceability. The ID column links each requirement to its edge cases.

| ID | Requirement | User story | Acceptance criteria | Importance | Source |
| --- | --- | --- | --- | --- | --- |
| [R1] | [requirement] | [story] | Given [state], when [action], then [result]. | [HIGH] | [file] "[quote]" |

### 5.1 Non-functional requirements

Added for traceability. Each non-functional requirement links to a design doc section.

Categories: performance, availability, security, privacy, audit, recovery.

| ID | Category | Requirement | Target | Test method | Source | Goes to |
| --- | --- | --- | --- | --- | --- | --- |
| [NFR1] | [category] | [requirement] | [numeric target] | [test method] | [file] "[quote]" | SAD 2.2 NFR targets; HLD 1.3 Expected scale and SLA |

Write a numeric target with digits. If the sources give no target, write Open question for engineer. An NFR without a numeric target blocks approval.

Separate multiple destinations in Goes to with a semicolon.

### 5.2 Edge case master list

Added for traceability. Each edge case links to a requirement by its ID.

| ID | Requirement ID | Group | Case | Expected behavior | Difficulty | Source |
| --- | --- | --- | --- | --- | --- | --- |
| [EC1] | [R1] | [group] | [edge case] | [expected behavior] | [difficulty] | [file] "[quote]" |

If a requirement has no edge case, add a row for that requirement. Write None, because [reason] in the Case column.

## 6. Out of scope

[items]

## 7. Design

[design links]

## 8. Open questions and To-Do

Original: Open questions & To-Do

| Question | Answer | Date answered |
| --- | --- | --- |
| [question] | [answer] | [YYYY-MM-DD] |

## 9. References

Original: References/Q&A

[references]
