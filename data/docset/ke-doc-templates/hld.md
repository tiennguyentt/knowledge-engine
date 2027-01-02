# HLD: [Module or service]

Format source: "HLD MODULE/SERVICE - TEMPLATE v1.0". Section order follows that template.

## Document header

| Field (English) | Original label | Value |
| --- | --- | --- |
| Document version | Phiên bản tài liệu | [vX.Y] |
| Document status | Trạng thái | DRAFT / IN REVIEW / APPROVED. Product statuses: Draft, Ready for review, Approved, Rejected |
| Module or service | Tên Module/Service | [name] |
| Parent document | Parent Document | SAD - [name] - [vX.Y] |
| Author | Tác giả | [role] |
| Reviewer | Người review | [role] |
| Created | Ngày tạo | [YYYY-MM-DD] |
| Last updated | Cập nhật lần cuối | [YYYY-MM-DD] |
| Classification | Phân loại | [classification] |

## Change history

| Date | Version | Change | Author |
| --- | --- | --- | --- |
| [YYYY-MM-DD] | [vX.Y] | [change] | [role] |

## Decisions

| ID | Decision | Options considered | Chosen option | Why | Who decides | Source quote | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [D1] | [decision] | [options] | [chosen] | [why] | [role] | [file] "[quote]" | proposed / approved |

## I. General

### 1.1 Objectives

| Objective from SAD | Objective of this service | SAD reference |
| --- | --- | --- |
| [objective] | [objective] | [reference] |

### 1.2 Scopes

#### 1.2.1 In scope

Original: In Scope (Service này chủ trì)

[items]

#### 1.2.2 Out of scope

Original: Out of Scope (Service này không làm)

[items]

### 1.3 Expected scale and SLA

Added for traceability. The PRD NFR ID column links to the non-functional requirements in the PRD.

| Metric | Target | Source | PRD NFR ID |
| --- | --- | --- | --- |
| [metric] | [target] | [source] | [NFR1] |

## II. Tech stack and dependencies

### 2.1 Tech stack

| No. | Tech stack | Version | Note |
| --- | --- | --- | --- |
| 1 | [stack] | [version] | [note] |

### 2.2 Dependencies

| No. | Dependency | Version | Purpose |
| --- | --- | --- | --- |
| 1 | [dependency] | [version] | [purpose] |

## III. Component architecture

### 3.1 Internal service decomposition

[diagram]

### 3.2 Component descriptions

| No. | Component | Description | Purpose | SAD element |
| --- | --- | --- | --- | --- |
| 1 | [component] | [description] | [purpose] | [SAD element] |

### 3.3 Key technical decisions

| No. | Key decision | Description and reasons |
| --- | --- | --- |
| 1 | [decision] | [reasons] |

## IV. Integration and communication

### 4.1 Integration and communication patterns

| No. | Communication type | Service | Protocol | Description |
| --- | --- | --- | --- | --- |
| 1 | [type] | [service] | [protocol] | [description] |

### 4.2 API overview

| API | Purpose | Component |
| --- | --- | --- |
| [api] | [purpose] | [component] |

### 4.3 Configuration and feature flags

| No. | Config key | Value | Environment | Description |
| --- | --- | --- | --- | --- |
| 1 | [key] | [value] | [environment] | [description] |

## V. Data and data flow architecture

### 5.1 Logical and physical data model

| Entity | Fields | Source |
| --- | --- | --- |
| [entity] | [fields] | [source] |

### 5.2 High-level data flow

[flow]

### 5.3 Scheduled jobs overview

| No. | Job name | Schedule | Description | Lock |
| --- | --- | --- | --- | --- |
| 1 | [job] | [schedule] | [description] | [lock] |

## VI. Deployment requirements

Original: DEPLOYMENT REQUIREMENTS (ĐẶC THÙ SERVICE)

### 6.1 Resource sizing and autoscaling

| Aspect | Baseline | Service requirement |
| --- | --- | --- |
| [aspect] | [baseline] | [requirement] |

### 6.2 CI/CD strategy

[strategy]

## VII. NFR implementation strategy

### 7.1 Security design

[design]

### 7.2 Performance and reliability

[design]

### 7.3 Observability implementation

[design]

## VIII. Risks, assumptions and mitigations

### 8.1 Application risks

| No. | Risk | Impact | Mitigation |
| --- | --- | --- | --- |
| 1 | [risk] | [impact] | [mitigation] |

### 8.2 Technical assumptions

| No. | Assumption | Impact if wrong |
| --- | --- | --- |
| 1 | [assumption] | [impact] |

### 8.3 Mitigation strategies

[strategies]
