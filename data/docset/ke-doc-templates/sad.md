# SAD: [System name]

Format source: "SAD PLATFORM - TEMPLATE v1.0", with actors, decision records and open decisions from "Project X - CIP - SAD". Section order follows the platform template.

## Document header

| Field (English) | Original label | Value |
| --- | --- | --- |
| Document version | Document Version | [vX.Y] |
| Document status | Trạng thái | DRAFT / IN REVIEW / APPROVED. Product statuses: Draft, Ready for review, Approved, Rejected |
| System or platform | Tên System/Platform | [name] |
| Author | Tác giả | [role] |
| Reviewer | Người review | [role] |
| Created | Ngày tạo | [YYYY-MM-DD] |
| Last updated | Cập nhật lần cuối | [YYYY-MM-DD] |
| Classification | Phân loại | [classification] |
| Parent document | Reference Document: PRD / BRD | [prd.md] |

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

| Content | Reference |
| --- | --- |
| Problem statement | PRD [link] |
| Success metrics | PRD [link] |

### 1.2 Scope of document

[scope]

### 1.3 Expected scale

| Metric | Value | Source |
| --- | --- | --- |
| [metric] | [value] | [source] |

### 1.4 Design principles and architecture drivers

#### 1.4.1 Design principles

Original: Design Principles (Nguyên tắc thiết kế toàn hệ thống)

| No. | Principle | Description | Architectural impact |
| --- | --- | --- | --- |
| 1 | [principle] | [description] | [impact] |

#### 1.4.2 Architecture drivers

Original: Architecture Drivers (Các yếu tố dẫn dắt kiến trúc)

| No. | Driver | Triggers | Architectural impact | Source |
| --- | --- | --- | --- | --- |
| 1 | [driver] | [trigger] | [impact] | [source] |

## II. Platform baseline

### 2.1 Technology standards

| Group | Standard | Version | Note |
| --- | --- | --- | --- |
| [group] | [standard] | [version] | [note] |

### 2.2 NFR targets

Added for traceability. The PRD NFR ID column links to the non-functional requirements in the PRD.

| NFR | Target | Measurement | Scope | PRD NFR ID |
| --- | --- | --- | --- | --- |
| [nfr] | [target] | [measurement] | [scope] | [NFR1] |

### 2.3 Security baseline

| Aspect | Standard solution | Description |
| --- | --- | --- |
| [aspect] | [solution] | [description] |

### 2.4 Observability baseline

| Item | Required standard |
| --- | --- |
| [item] | [standard] |

### 2.5 CI/CD and deployment baseline

| Item | Required standard |
| --- | --- |
| [item] | [standard] |

### 2.6 Backup and DR baseline

| Item | Required standard |
| --- | --- |
| [item] | [standard] |

## III. Architecture landscape

### 3.1 Domain landscape (system context)

| Domain or system | Type | Boundary and responsibility | Reference |
| --- | --- | --- | --- |
| [domain] | [type] | [boundary] | [reference] |

### 3.2 Domain responsibilities

| Actor or domain | Responsibility | PRD requirement | Source |
| --- | --- | --- | --- |
| [actor] | [responsibility] | [R1] | [file] "[quote]" |

### 3.3 Integration

| Integration | Connected system | Form | Protocol | Purpose |
| --- | --- | --- | --- | --- |
| [integration] | [system] | [form] | [protocol] | [purpose] |

### 3.4 Cross-domain event rules

| Rule | Description |
| --- | --- |
| [rule] | [description] |

## IV. Deployment topology

### 4.1 Multi-cloud and market strategy

| Market | Primary cloud | Primary region | Backup region |
| --- | --- | --- | --- |
| [market] | [cloud] | [region] | [region] |

### 4.2 Network architecture principles

| Principle | Description |
| --- | --- |
| [principle] | [description] |

### 4.3 HA and DR strategy

[strategy]

### 4.4 Market deployment extensions

| Market | Document |
| --- | --- |
| [market] | [document] |

## V. Cross-domain flow

### 5.1 List of cross-domain flows

Original: Danh sách Luồng Xuyên Domain

| Flow ID | Flow name | Description | Domains | Protocol |
| --- | --- | --- | --- | --- |
| [F-01] | [name] | [description] | [domains] | [protocol] |

### 5.2 Domain-level interaction diagram

Original: Sơ đồ Tương tác Cấp Domain

[diagram]

### 5.3 Responsibility breakdown

Original: Bảng Phân rã Trách nhiệm

| Flow ID | Domain | Role | Main event or API | Reference |
| --- | --- | --- | --- | --- |
| [F-01] | [domain] | [role] | [event] | [reference] |

## VI. Constraints

| Constraint | Description | Impact |
| --- | --- | --- |
| [constraint] | [description] | [impact] |

## VII. Assumptions

| Assumption | Description | Impact if wrong |
| --- | --- | --- |
| [assumption] | [description] | [impact] |

## VIII. Dependencies

| Dependency | Type | Status | Impact |
| --- | --- | --- | --- |
| [dependency] | [type] | [status] | [impact] |

## IX. Architecture decision records

From the CIP SAD: Architecture Decision Records (ADR)

| ADR | Decision | Status |
| --- | --- | --- |
| [ADR-001] | [decision] | [status] |

## X. Open decisions and risks

From the CIP SAD: Quyết định mở & Rủi ro

| Item | Owner | Status |
| --- | --- | --- |
| [item] | [role] | [status] |
