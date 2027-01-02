# PRD: AnDigi v1 — Claims FNOL & AI Triage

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
| D1 | Which recorded rule the doc follows | Keep the recorded corrected spec; reopen the draft | Keep the recorded corrected spec | The recorded sample already applied the clarify answers. | Recorded sample | policy-claims-handling.md "Approved claims are paid within 48 hours of the approval decision." | approved |

## 1. Overview

### 1.1 Summary

- Customers file first-notice-of-loss in the app. AI triage scores each claim; low-value clean claims are auto-approved instantly and paid fast; flagged or high-value claims route to human adjusters. Source: corrected-spec.json | "Customers file first-notice-of-loss in the app. AI triage scores each claim; low"

### 1.2 Objective

- The app lets a policyholder file a claim with photos, an incident description, and the incident date, creating a claim in status fnol. policy-claims-handling.md "Approved claims are paid within 48 hours of the approval decision."

### 1.3 Personas

| Who | Why | What | When |
| --- | --- | --- | --- |
| Recorded sample | Open question for engineer | Open question for engineer | Open question for engineer |

### 1.4 Customer journey

- The app lets a policyholder file a claim with photos, an incident description, and the incident date, creating a claim in status fnol. policy-claims-handling.md "Approved claims are paid within 48 hours of the approval decision."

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
| R1 | The app lets a policyholder file a claim with photos, an incident description, and the incident date, creating a claim in status fnol. Source: corrected-spec.json "The app lets a policyholder file a claim with photos, an incident description, and the incident date, creating a claim in status fnol." | As a person using this rule, I want FNOL submission, so that 'Approved claims are paid within 48 hours of the approval decision.' policy-claims-handling.md line 10. Given an active policy, when the customer submits FNOL with at least one photo, then a claim record is created with status fnol and a claim id is shown. | Given an active policy, when the customer submits FNOL with at least one photo, then a claim record is created with status fnol and a claim id is shown. Given a lapsed policy, when the customer attempts FNOL, then submission is rejected with the lapse reason. Source: corrected-spec.json "Given an active policy, when the customer submits FNOL with at least one photo, then a claim record is created with status fnol and a claim id is shown." |  | policy-claims-handling.md "Approved claims are paid within 48 hours of the approval decision." |
| R2 | Claims under 5,000,000 VND with a passing triage score and no fraud flag are auto-approved instantly, and the system must disburse the payout within 48 hours of approval. Source: corrected-spec.json "Claims under 5,000,000 VND with a passing triage score and no fraud flag are auto-approved instantly, and the system must disburse the payout within 48 hours of approval." | As a person using this rule, I want Instant auto-approval for low-value claims, so that Not in source. Given a claim under 5,000,000 VND with triage score above the threshold and no fraud flag, when triage completes, then the claim is approved without human review. | Given a claim under 5,000,000 VND with triage score above the threshold and no fraud flag, when triage completes, then the claim is approved without human review. Given an approved claim, when disbursement runs, then the payout must be processed within 48 hours. Source: corrected-spec.json "Given a claim under 5,000,000 VND with triage score above the threshold and no fraud flag, when triage completes, then the claim is approved without human review." |  | transcript-02-claims-ops.md "payout" |
| R3 | [needs-compliance-input] Customer e-KYC data must be re-verified periodically, and claims from customers with expired verification are held until re-verification completes. Open question for engineer. Source: corrected-spec.json "[needs-compliance-input] Customer e-KYC data must be re-verified periodically, and claims from customers with expired verification are held until re-verification completes." | As a person using this rule, I want Periodic e-KYC re-verification, so that Not in source. Given a customer whose last e-KYC verification is older than 90 days, when they file a claim, then the claim is held in status review until re-verification completes. | Given a customer whose last e-KYC verification is older than 90 days, when they file a claim, then the claim is held in status review until re-verification completes. Source: corrected-spec.json "Given a customer whose last e-KYC verification is older than 90 days, when they file a claim, then the claim is held in status review until re-verification completes." |  | Open question for engineer |
| R4 | Any claim with a fraud flag routes to a human investigator; the AI never clears its own fraud flag, and the investigation record is retained for ten years. Source: corrected-spec.json "Any claim with a fraud flag routes to a human investigator; the AI never clears its own fraud flag, and the investigation record is retained for ten years." | As a person using this rule, I want Fraud flag routing, so that 'Policyholder identity is verified electronically (e-KYC) at onboarding.' policy-claims-handling.md line 14. Given a fraud flag on any claim, when triage completes, then the claim is assigned to a human investigator and cannot be auto-approved. | Given a fraud flag on any claim, when triage completes, then the claim is assigned to a human investigator and cannot be auto-approved. Given a completed investigation, when the decision is recorded, then the record is retained for 10 years. Source: corrected-spec.json "Given a fraud flag on any claim, when triage completes, then the claim is assigned to a human investigator and cannot be auto-approved." |  | policy-claims-handling.md "Policyholder identity is verified electronically (e-KYC) at onboarding." |
| R5 | [needs-dev-input] Triage session tokens are stored in a session store with a 30-minute TTL to keep the FNOL flow stateless across app restarts. Open question for engineer. Source: corrected-spec.json "[needs-dev-input] Triage session tokens are stored in a session store with a 30-minute TTL to keep the FNOL flow stateless across app restarts." | As a person using this rule, I want Triage session storage, so that 'Approved claims are paid within 48 hours of the approval decision.' policy-claims-handling.md line 10. Given an interrupted FNOL session, when the customer reopens the app within 30 minutes, then the draft claim is restored. | Given an interrupted FNOL session, when the customer reopens the app within 30 minutes, then the draft claim is restored. Source: corrected-spec.json "Given an interrupted FNOL session, when the customer reopens the app within 30 minutes, then the draft claim is restored." |  | policy-claims-handling.md "Approved claims are paid within 48 hours of the approval decision." |
| R6 | Claims of 5,000,000 VND or more are reviewed by a human adjuster who records a decision within 3 business days. Source: corrected-spec.json "Claims of 5,000,000 VND or more are reviewed by a human adjuster who records a decision within 3 business days." | As a person using this rule, I want High-value claim review, so that Not in source. Given a claim of 5,000,000 VND or more, when triage completes, then the claim enters status review assigned to an adjuster. | Given a claim of 5,000,000 VND or more, when triage completes, then the claim enters status review assigned to an adjuster. Given an assigned adjuster, when 3 business days elapse without a decision, then the claim escalates to the claims ops lead. Source: corrected-spec.json "Given a claim of 5,000,000 VND or more, when triage completes, then the claim enters status review assigned to an adjuster." |  | transcript-01-founder-direction.md "Customers" |
| MR1 | Update PAYOUT_SLA_HOURS in code to 48 to align with policy, ensuring migration to handle existing claims. Source: corrected-spec.json "Update PAYOUT_SLA_HOURS in code to 48 to align with policy, ensuring migration to handle existing claims." | As a person using this rule, I want PAYOUT_SLA_HOURS migration, so that 'Approved claims are paid within 48 hours of the approval decision.' policy-claims-handling.md line 10. Given PAYOUT_SLA_HOURS is currently 120, when the migration runs, then it is updated to 48. | Given PAYOUT_SLA_HOURS is currently 120, when the migration runs, then it is updated to 48. Given existing claims with PAYOUT_SLA_HOURS=120, when the migration runs, then their payout timing is recalculated based on 48-hour SLA. Source: corrected-spec.json "Given PAYOUT_SLA_HOURS is currently 120, when the migration runs, then it is updated to 48." |  | policy-claims-handling.md "Approved claims are paid within 48 hours of the approval decision." |

### 5.1 Non-functional requirements

Added for traceability. Each non-functional requirement links to a design doc section.

| ID | Category | Requirement | Target | Test method | Source | Goes to |
| --- | --- | --- | --- | --- | --- | --- |

### 5.2 Edge case master list

Added for traceability. Each edge case links to a requirement by its ID.

| ID | Requirement ID | Group | Case | Expected behavior | Difficulty | Source |
| --- | --- | --- | --- | --- | --- | --- |
| EC1 | R1 | Recorded criterion | Given an active policy, when the customer submits FNOL with at least one photo, then a claim record is created with status fnol and a claim id is shown. | Given an active policy, when the customer submits FNOL with at least one photo, then a claim record is created with status fnol and a claim id is shown. | Not stated | policy-claims-handling.md "Approved claims are paid within 48 hours of the approval decision." |
| EC2 | R2 | Recorded criterion | Given a claim under 5,000,000 VND with triage score above the threshold and no fraud flag, when triage completes, then the claim is approved without human review. Open question for engineer | Given a claim under 5,000,000 VND with triage score above the threshold and no fraud flag, when triage completes, then the claim is approved without human review. Open question for engineer | Not stated | transcript-02-claims-ops.md "payout" |
| EC3 | R3 | Recorded criterion | Given a customer whose last e-KYC verification is older than 90 days, when they file a claim, then the claim is held in status review until re-verification completes. Open question for engineer | Given a customer whose last e-KYC verification is older than 90 days, when they file a claim, then the claim is held in status review until re-verification completes. Open question for engineer | Not stated | Open question for engineer |
| EC4 | R4 | Recorded criterion | Given a fraud flag on any claim, when triage completes, then the claim is assigned to a human investigator and cannot be auto-approved. | Given a fraud flag on any claim, when triage completes, then the claim is assigned to a human investigator and cannot be auto-approved. | Not stated | policy-claims-handling.md "Policyholder identity is verified electronically (e-KYC) at onboarding." |
| EC5 | R5 | Recorded criterion | Given an interrupted FNOL session, when the customer reopens the app within 30 minutes, then the draft claim is restored. Open question for engineer | Given an interrupted FNOL session, when the customer reopens the app within 30 minutes, then the draft claim is restored. Open question for engineer | Not stated | policy-claims-handling.md "Approved claims are paid within 48 hours of the approval decision." |
| EC6 | R6 | Recorded criterion | Given a claim of 5,000,000 VND or more, when triage completes, then the claim enters status review assigned to an adjuster. Open question for engineer | Given a claim of 5,000,000 VND or more, when triage completes, then the claim enters status review assigned to an adjuster. Open question for engineer | Not stated | transcript-01-founder-direction.md "Customers" |
| EC7 | MR1 | Recorded criterion | Given PAYOUT_SLA_HOURS is currently 120, when the migration runs, then it is updated to 48. Open question for engineer | Given PAYOUT_SLA_HOURS is currently 120, when the migration runs, then it is updated to 48. Open question for engineer | Not stated | policy-claims-handling.md "Approved claims are paid within 48 hours of the approval decision." |

## 6. Out of scope

- Open question for engineer

## 7. Design

## 8. Open questions and To-Do

| Question | Answer | Date answered |
| --- | --- | --- |
| Open question for engineer | Open question for engineer |  |

## 9. References

- [SAD](sad.md). Open question for engineer
