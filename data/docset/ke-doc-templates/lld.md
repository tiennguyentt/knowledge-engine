# LLD: [Component]

Format source: "LLD - LOW-LEVEL DESIGN TEMPLATE v1.0". Section order follows that template.

## Document header

| Field (English) | Original label | Value |
| --- | --- | --- |
| Document version | Phiên bản tài liệu | [vX.Y] |
| Document status | Trạng thái | DRAFT / IN REVIEW / APPROVED. Product statuses: Draft, Ready for review, Approved, Rejected |
| Service or component | Service/Component Name | [name from HLD] |
| Target language or framework | Target Language/Framework | [language] |
| Author | Tác giả | [role] |
| Reviewer | Người review | [role] |
| Created | Ngày tạo | [YYYY-MM-DD] |
| Last updated | Cập nhật lần cuối | [YYYY-MM-DD] |
| Classification | Phân loại | [classification] |
| Parent document | Parent document | [hld.md] |

## Change history

| Date | Version | Change | Author |
| --- | --- | --- | --- |
| [YYYY-MM-DD] | [vX.Y] | [change] | [role] |

## Decisions

| ID | Decision | Options considered | Chosen option | Why | Who decides | Source quote | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [D1] | [decision] | [options] | [chosen] | [why] | [role] | [file] "[quote]" | proposed / approved |

## I. Source code structure

### 1.1 Tree structure

[tree]

### 1.2 Class and interface diagram

[diagram]

## II. Method signatures and algorithms

### 2.1 Component

Original: Component: [Tên Layer/Class]

#### 2.1.1 Method

| Method | Signature | Scope | Input parameters | Return values | HLD component |
| --- | --- | --- | --- | --- | --- |
| [method] | [signature] | [scope] | [inputs] | [returns] | [component] |

#### 2.1.2 Flowchart or pseudo-code

[steps]

## III. Data architecture

### 3.1 Data dictionary

| Field name | Data type | Constraints | Default | HLD component |
| --- | --- | --- | --- | --- |
| [field] | [type] | [constraints] | [default] | [component] |

### 3.2 Database DDL script and indexes

[ddl]

## IV. Cache and performance implementation

### 4.1 Cache key patterns and TTL configuration

| Key pattern | TTL | HLD component |
| --- | --- | --- |
| [pattern] | [ttl] | [component] |

### 4.2 Cache implementation snippet

[snippet]

## V. Security and validation implementation

### 5.1 Authentication and authorization code pattern

| Aspect | Description | HLD component |
| --- | --- | --- |
| [aspect] | [description] | [component] |

### 5.2 Validation implementation details

[details]

## VI. Integration, jobs and infrastructure code

### 6.1 Third-party client configuration

| Aspect | Description | HLD component |
| --- | --- | --- |
| [aspect] | [description] | [component] |

### 6.2 Scheduled job code structure

[structure]

### 6.3 Infrastructure as code

[manifest]

## VII. Exception handling and observability

### 7.1 Exception handling and stack trace

| Aspect | Description | HLD component |
| --- | --- | --- |
| [aspect] | [description] | [component] |

### 7.2 Log statements and metrics code placement

[placement]

## VIII. States

Added for traceability. The source LLD template has no state section. States come from the stored status values.

| State | Meaning | HLD component | Source |
| --- | --- | --- | --- |
| [state] | [meaning] | [component] | [file] "[quote]" |

## IX. Errors

Added for traceability. Error cases map to an HLD component.

| Error | Handling | HLD component | Source |
| --- | --- | --- | --- |
| [error] | [handling] | [component] | [file] "[quote]" |
