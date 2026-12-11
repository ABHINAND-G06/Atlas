# Atlas API Design Document

**Project:** Atlas  
**Tagline:** Always know what to learn next.  
**Document:** API Design Document  
**Version:** 1.0  
**Status:** Approved Baseline  
**Project Owner:** Abhinand G  
**Document Purpose:** Defines the approved API architecture, module boundaries, conventions, endpoint inventory, cross-cutting contracts, security, reliability, and evolution rules for Atlas.

---

## Document Control

| Attribute | Value |
|---|---|
| Source product document | Atlas PRD v1.0 |
| Source requirements document | Atlas SRS v1.0 |
| Architecture | Approved modular monolith |
| Database design | Approved Database Design baseline |
| API style | REST over HTTP, JSON representations |
| Base path | `/api/v1/` |
| Approval | Project Owner approved all five review batches (Sections 1–16) |

### Approval Register

| Batch | Sections | Status |
|---|---:|---|
| 1 | 4–6 | Approved |
| 2 | 7 | Approved |
| 3 | 8–9 | Approved |
| 4 | 10–13 | Approved |
| 5 | 14–16 | Approved |

---

# 1. API Design Principles

Atlas APIs shall follow these principles:

1. **Domain-oriented design:** Endpoints represent Atlas domain capabilities and business operations, not direct exposure of database tables.
2. **Human-controlled learning:** The learner remains authoritative over learning organization and decisions.
3. **AI as assistant:** AI may explain, recap, recommend, and suggest; it shall not silently modify authoritative learner data.
4. **Ownership-aware access:** Private learner data shall be authorized using the authenticated learner context and service-layer ownership checks.
5. **Explicit state transitions:** Meaningful transitions such as completing a Session or Task use explicit operations.
6. **Learning continuity:** APIs preserve and expose learning context needed to resume learning.
7. **Consistent contracts:** Naming, timestamps, errors, pagination, and status codes follow predictable conventions.
8. **Layered validation:** API validation, application/business validation, and database constraints each enforce their responsibilities.
9. **Reliability:** Related authoritative changes are atomic; selected retry-sensitive operations are idempotent.
10. **Pragmatic performance and extensibility:** Optimize measured bottlenecks and avoid premature complexity.

# 2. API Architecture and Module Boundaries

## 2.1 Architecture

Atlas exposes one unified REST API from one backend application implemented as a **modular monolith**. The API is logically divided into domain-oriented route groups. These are modules within one deployable application, not independently deployed microservices.

## 2.2 Logical modules

- Identity & Access
- Onboarding
- Topics
- Learning Paths
- Resources
- Learning Sessions
- Tasks
- Projects
- Progress
- Gamification
- AI Mentor
- Dashboard & Continuity

## 2.3 Module responsibilities

Each module owns its business rules and application logic. Other modules interact through defined application services or interfaces rather than freely modifying another module's data. Cross-module workflows are coordinated through the application/service layer and use transactions where required.

Dashboard & Continuity is read-oriented orchestration; it does not own the underlying learning records. AI Mentor obtains authorized context through controlled interfaces and does not bypass normal authorization or modification workflows.

## 2.4 Route groups

The approved route-group convention uses `/api/v1/` and domain names such as `/auth`, `/users`, `/topics`, `/learning-paths`, `/resources`, `/sessions`, `/tasks`, `/projects`, `/progress`, `/gamification`, `/ai`, and `/dashboard`.

# 3. API Style and Conventions

- REST-style resources and explicit business-operation endpoints.
- JSON request and response representations.
- Lowercase plural resource paths; use hyphens between words.
- Stable resource identifiers; avoid unnecessarily deep nesting.
- `snake_case` field names.
- ISO 8601 timestamps with timezone information.
- `GET` retrieves; `POST` creates or invokes a defined operation; `PUT` is reserved for full replacement where needed; `PATCH` performs partial updates; `DELETE` performs lifecycle-aware deletion or association removal.
- Authenticated learner identity is derived from the authentication context, not trusted from arbitrary client-supplied user IDs.
- Major API version appears in the URL: `/api/v1/`.
- Compatible additions remain within the current major version; breaking changes require a new major version or a managed migration strategy.
- OpenAPI documentation shall describe stable endpoint contracts.

Example explicit operations:

- `POST /api/v1/sessions/{session_id}/complete`
- `POST /api/v1/tasks/{task_id}/complete`

## 3.1 Status-code conventions

Common status codes include `200`, `201`, `202`, `204`, `400`, `401`, `403`, `404`, `409`, `422`, `429`, and `500`. A `404` may be returned instead of `403` to conceal the existence of an inaccessible private record; apply this consistently.

# 4. Authentication and Authorization

## 4.1 Authentication model

- Atlas-managed email/password authentication.
- Server-side sessions using secure cookies.
- Password recovery is included.
- Mandatory email verification at registration is deferred initially.

## 4.2 Password recovery

Password reset uses short-lived, single-use reset tokens. The user must demonstrate control of the recovery email before the password is changed.

## 4.3 Authorization

- Protected endpoints require a valid authenticated session.
- Authorization is enforced server-side.
- Ownership checks apply to every operation involving private learner data and associations.
- Client-supplied `user_id` values are not authoritative.
- AI context is restricted to data the authenticated learner is authorized to access.

Cookie expiration, CSRF token details, password hashing algorithm/library, exact rate limits, and session-provider choices are implementation-level decisions within this approved model.

# 5. Request and Response Standards

- JSON is the standard request/response format.
- Fields use `snake_case`.
- Timestamps use ISO 8601 with timezone information.
- Missing and `null` values shall have explicit meanings in each contract; they are not interchangeable by default.
- Success responses shall be predictable for each endpoint and documented in OpenAPI.
- Errors use a consistent structure containing a stable machine-readable error code, a safe human-readable message, optional field-level details, and a request identifier.
- The design uses a consistent custom error contract; strict adoption of a particular error standard is not mandated by this baseline.

# 6. Validation and Error Handling

Validation responsibilities are layered:

1. **API layer:** JSON shape, required fields, types, formats, allowed query parameters, and basic bounds.
2. **Application/business layer:** ownership, domain invariants, allowed state transitions, association rules, and business conflicts.
3. **Database layer:** foreign keys, uniqueness, not-null constraints, and transactional integrity.

Common meanings:

- `400`: malformed request syntax or invalid request structure.
- `422`: semantically invalid input or failed domain validation.
- `409`: conflicting state, uniqueness, or incompatible operation.
- `401`: missing or invalid authentication.
- `403`: authenticated but not authorized, where existence is safe to disclose.
- `404`: resource not found or deliberately concealed because it is inaccessible.

Errors and logs shall not expose passwords, hashes, session/reset tokens, provider credentials, stack traces, or unnecessary sensitive content. Request IDs support diagnostics.

# 7. Core Resource APIs

The following is the approved endpoint inventory at the design level. Exact request/response schemas, field-level validation, and complete OpenAPI definitions are a subsequent contract-specification task.

## 7.1 Topics

Supported capabilities:

- Create, list, retrieve, and update Topics.
- Retrieve child Topics.
- Retrieve Topic Resources and Topic Sessions.
- Support nested Topic organization.

There is **no Topic delete/archive endpoint in the MVP**. Topic organization remains human-controlled.

## 7.2 Learning Paths

Supported capabilities:

- Create, list, retrieve, and update Learning Paths.
- Delete a Learning Path.
- List, add, remove, and replace Topic associations.

Deleting a Learning Path removes its associations but does not delete the Topics. Learning Path progress is derived from its associated Topics and is not separately persisted.

## 7.3 Resources

Supported capabilities:

- Create, list, retrieve, and update Resources.
- Delete a Resource using lifecycle-aware behavior.
- List, add, remove, and replace Topic associations.

Resource creation/association must preserve the rule that an active Resource is linked to at least one Topic. Resource and Topic association changes are atomic. If historical Sessions reference a Resource, deletion must preserve Session–Resource history; use lifecycle-aware soft deletion/archive rather than cascading deletion into Sessions or Topics. Archived Resources are excluded from normal active listings.

## 7.4 Learning Sessions

Supported capabilities:

- Create, list, retrieve, and update permitted notes/context.
- Complete a Session through an explicit completion operation.

Session completion and core progress updates are atomic. Completion preserves the learning context required for continuity. A Session is not silently reactivated by a resume operation; a new Session is created through the Sessions API when the learner continues.

## 7.5 Tasks

Supported capabilities:

- Create, list, retrieve, and update Tasks.
- Complete a Task through an explicit operation.
- Delete according to the final lifecycle rule confirmed against the Database Design Document before implementation.

Task completion and associated progress/XP effects are coordinated atomically where the award is part of the operation. A Task reopen endpoint is not included in the approved baseline absent an explicit requirement.

## 7.6 Projects

Supported capabilities:

- Create, list, retrieve, and update Projects.
- Manage Project–Topic associations (list, add, remove, replace).
- Delete according to the final lifecycle rule confirmed against the Database Design Document before implementation.

Projects are independent of Learning Paths and may reference multiple Topics.

## 7.7 Progress

Progress APIs are primarily read-oriented and expose progress overview, Topic progress, and Learning Path progress.

- Topic-level progress is authoritative/persisted.
- Learning Path progress is derived on request.
- For a non-empty Learning Path, progress is the equal-weight arithmetic mean of the progress values of its associated Topics, normalized to 0–100%.
- An empty Learning Path has undefined/not-applicable progress, not 0%.
- This API design does not define how Topic progress is earned; that behavior must follow the approved requirements and database/business rules.

## 7.8 Gamification

Supported capabilities include reading XP summary/history, achievements, and statistics. There is no arbitrary XP assignment endpoint. XP is awarded only through qualifying domain events and must be idempotent so retries cannot duplicate awards.

# 8. AI Mentor APIs

AI capabilities use purpose-specific endpoints backed by a shared internal AI service. General-purpose persistent AI conversation history is deferred.

Approved endpoint inventory:

- `POST /api/v1/ai/greeting`
- `POST /api/v1/ai/recap`
- `POST /api/v1/ai/explanations`
- `POST /api/v1/ai/recommendations/next-steps`
- `POST /api/v1/ai/recommendations/resources`
- `POST /api/v1/ai/recommendations/revision`
- `POST /api/v1/ai/relationships`
- `POST /api/v1/ai/organization/suggestions`

Rules:

- Greeting is contextual and non-blocking.
- Recaps use authorized Topic/Session context and distinguish recorded facts from AI interpretation.
- Explanations are generated when explicitly requested.
- Next-step and revision outputs are advisory.
- External resource suggestions are distinguished from saved Atlas Resources; no automatic saving.
- Topic relationship outputs are suggestions, not authoritative graph edges.
- Organization suggestions are generated on request and require learner confirmation before any change.
- AI receives only the minimum authorized context necessary.
- Provider failure must not make core Atlas learning functionality unavailable.
- AI shall not autonomously modify authoritative learner data.

# 9. Dashboard and Learning Continuity APIs

Approved endpoint inventory:

- `GET /api/v1/dashboard`
- `GET /api/v1/dashboard/summary`
- `GET /api/v1/dashboard/recent-activity`
- `GET /api/v1/dashboard/statistics`
- `GET /api/v1/dashboard/previous-day`
- `GET /api/v1/dashboard/last-learned-topic`
- `POST /api/v1/dashboard/resume`
- `GET /api/v1/dashboard/learning-history`
- `GET /api/v1/dashboard/learning-history/{session_id}`
- `GET /api/v1/dashboard/continuation`

Rules:

- Dashboard is read-oriented aggregation and does not own underlying domain data.
- Dashboard works independently of AI.
- Previous-Day Snapshot represents the previous calendar day, not a rolling 24-hour period. Use the learner's saved profile timezone, with UTC fallback.
- Last Learned Topic is the latest meaningful, explicitly recorded learning activity associated with a Topic.
- A completed Session qualifies. Other explicitly recorded meaningful events may qualify. Merely opening a Topic, viewing a Resource, or starting a Session does not qualify by itself.
- Return associated Session/context where available. If no qualifying activity exists, return an empty result.
- Resume verifies ownership and retrieves context; it does not reactivate an old Session. A new Session is created through the Sessions API.
- Learning History is derived from Sessions/activity. Statistics derive from authoritative records.
- Continuation guidance is advisory and does not automatically change learner data.

# 10. Transactions and Idempotency

## 10.1 Transaction boundaries

Related authoritative changes must be atomic. Approved examples:

- Resource creation/association with Topics.
- Session completion and core progress update.
- Task completion and related progress/XP update where the award is part of the operation.
- Learning Path creation with its Topic associations when performed as one operation.
- Learning Path deletion and association removal; Topics remain.

AI recommendations and secondary enrichment/analytics do not need to be part of the core domain transaction.

## 10.2 Idempotency

Idempotency is required for selected retry-sensitive operations, including:

- Task completion.
- Session completion.
- XP awards.
- Retry-sensitive creation operations such as Resource creation.
- Other operations explicitly identified as retry-sensitive.

The idempotency key is scoped to the authenticated learner and operation. The server associates it with a request fingerprint. Repeating the same key and same logical request returns the prior result; reusing the key with a different payload produces a conflict. The idempotency record and side effect must be coordinated transactionally. Exact retention duration is an implementation detail.

Concurrency is protected through database constraints, transactional state transitions, and uniqueness/state constraints. Distributed transaction infrastructure is not required for the MVP.

# 11. Pagination, Filtering, and Sorting

- Page-based pagination is used for the MVP.
- `page` defaults to `1`.
- `page_size` defaults to `20` and has a maximum of `100`.
- Total item count and total pages are always included.
- Filters are resource-specific and allowlisted.
- Sorting fields are allowlisted; sort direction is `asc` or `desc`.
- Stable secondary sorting (for example, by unique ID) is used where needed to avoid inconsistent page boundaries.
- Counts must use the same ownership restrictions and filters as the returned records.
- Count and data queries should be implemented efficiently and supported by appropriate indexes.

Example response metadata:

```json
{
  "data": [],
  "pagination": {
    "page": 1,
    "page_size": 20,
    "total_items": 125,
    "total_pages": 7
  }
}
```

Examples of possible allowlisted filters include Topic `parent_id`; Learning Path `status`; Resource `topic_id`, `type`, or `status`; Session `topic_id`, `status`, `date_from`, or `date_to`; Task `topic_id`, `status`, or `due_date`; and Project `status` or `topic_id`. The final allowed fields are defined per endpoint contract.

# 12. API Security

- Protected endpoints require valid server-side sessions.
- Session identifiers must be securely generated and managed.
- Cookies use `HttpOnly`, `Secure`, and an appropriate `SameSite` setting; expiration and invalidation are enforced.
- Rotate sessions after authentication and relevant privilege changes.
- Enforce ownership checks for every private learner record and association.
- Use layered CSRF protection: SameSite cookies, CSRF tokens where required for cookie-authenticated state-changing requests, and Origin/Referer validation as additional defense. SameSite alone is insufficient.
- Validate input; use parameterized queries or safe ORM operations.
- Allowlist dynamic filters and sort fields.
- Never expose stack traces, secrets, passwords, hashes, or tokens in responses/logs.
- Sanitize user-generated content before rendering.
- AI receives only authorized/minimum necessary context; provider credentials remain server-side; raw prompts or sensitive provider responses are not exposed in errors.
- Apply strict rate limits to login and password recovery, AI usage limits, resource-creation abuse protection, and reasonable general authenticated limits. Exact values are implementation details.
- Use HTTPS in deployed environments, explicit CORS origins, no wildcard origins with credentials, security headers, and server-side secret configuration.

# 13. Versioning and API Evolution

- The major version is included in the URL (`/api/v1/`).
- Compatible additions generally remain within the same major version, including optional fields and new endpoints.
- Enum additions require care where clients may assume a closed set of values.
- Breaking changes include removing an endpoint, renaming a field, changing field meaning, incompatible response restructuring, making an optional field mandatory, or incompatible authentication changes.
- Breaking changes require a new major version or an explicitly managed migration strategy.
- Deprecation requires identifying consumers, announcing the change, providing a replacement, allowing a migration period, and removing the old contract only in a breaking release.
- OpenAPI documents endpoints, methods, parameters, schemas, authentication, errors, pagination, idempotency, and deprecated operations.
- Multiple simultaneously supported API versions are not required initially.

# 14. SRS and Database Design Traceability

## 14.1 Traceability chain

API capabilities trace to PRD product capabilities, SRS functional requirements/business rules, architecture modules, and database entities/relationships. The API Design Document does not replace those source documents.

## 14.2 Domain traceability matrix

| API module | SRS functional domain | PRD capability |
|---|---|---|
| Identity & Access | Account & Authentication | Account access |
| Onboarding | Onboarding | Quick Setup and Guided Introduction |
| Topics | Topics | Learning Organization |
| Learning Paths | Learning Paths | Learning Organization |
| Resources | Resources | Resource Management |
| Learning Sessions | Learning Sessions | Learning and Continuity |
| Tasks | Learning Tasks | Learning Activities |
| Progress | Progress Tracking | Progress Tracking |
| Projects | Projects | Practical Application |
| Gamification | Gamification | Motivation and Consistency |
| AI Mentor | AI Mentor | Contextual AI Assistance |
| Dashboard & Continuity | Learning Continuity; Dashboard & Statistics | Learning Continuity and Statistics |

## 14.3 Conceptual data traceability

The API modules map conceptually to Learner/authentication session, Topic and Topic hierarchy, Learning Path and Topic association, Resource and Resource–Topic association, Learning Session and its context/associations, Learning Task, Topic Progress, Project and Project–Topic association, XP/achievement records, and read-oriented dashboard aggregation. These conceptual mappings do not prescribe physical table or column names.

## 14.4 Requirement identifier gap

The SRS defines identifier formats such as `FR-XXX-001`, `BR-XXX-001`, and `NFR-XXX-001`, but the reviewed SRS v1.0 does not assign individual identifiers to its requirements. Therefore this baseline does not invent IDs. It maps by functional domain and requirement section. A controlled SRS revision should add stable IDs before detailed test-case traceability is finalized.

# 15. Final Design Review and Action Register

The approved design was reviewed for architecture consistency, functional coverage, security, transaction boundaries, idempotency, pagination, lifecycle behavior, AI authority, continuity, performance considerations, and MVP scope.

The review found no issue requiring a change to the approved product direction or modular-monolith architecture. The following actions remain tracked:

| ID | Issue | Priority | Action |
|---|---|---|---|
| API-AR-001 | SRS lacks individual FR/BR/NFR identifiers | Medium | Add stable requirement IDs in a controlled SRS revision |
| API-AR-002 | PRD header/footer approval metadata inconsistency | Low | Correct document metadata; project approval remains recorded in project workflow |
| API-AR-003 | Onboarding endpoint contracts not finalized | Medium | Define in detailed API specification |
| API-AR-004 | Authentication endpoint contracts not fully specified | Medium | Define request/response contracts |
| API-AR-005 | Endpoint-level schemas and validation details incomplete | Planned next specification task | Complete detailed contract and OpenAPI work |
| API-AR-006 | Task and Project deletion lifecycle requires final DDD verification | Medium | Verify against the authoritative DDD before implementation |
| API-AR-007 | Exact qualifying learning activity event types | Medium | Finalize with learning activity and analytics rules |

The DDD's detailed physical schema was not revalidated as part of the final API review. In particular, API-AR-006 must be resolved against that source before implementing Task or Project deletion behavior.

# 16. API Design Baseline and Approval

## 16.1 Approved baseline summary

| Attribute | Approved baseline |
|---|---|
| Architecture | Modular monolith; one unified REST API |
| API style | REST, JSON over HTTP |
| Base path | `/api/v1/` |
| Naming | Lowercase plural paths; hyphenated path words; `snake_case` fields |
| Timestamps | ISO 8601 with timezone |
| Authentication | Atlas-managed email/password; server-side sessions and secure cookies |
| Authorization | Server-side ownership checks |
| Pagination | Page-based; default 20; maximum 100; total counts always included |
| Transactions | Atomic related authoritative changes |
| Idempotency | Selected retry-sensitive operations |
| AI | Advisory, authorized-context-only, no autonomous authoritative modifications |
| Dashboard | Read-oriented and independent of AI |
| Versioning | Major version in URL |
| API documentation | OpenAPI for detailed endpoint contracts |

## 16.2 Scope boundary

This document establishes the approved API design baseline. It does not replace the Database Design Document, UI/UX specification, detailed OpenAPI schemas, test strategy, implementation, deployment, or maintenance documentation. Exact framework/library choices, cookie/session durations, password hashing implementation, rate-limit values, idempotency retention duration, and physical database details remain implementation-level decisions unless separately approved.

## 16.3 Approval

**Status: APPROVED**  
**Approval basis:** Project Owner explicitly approved Batch 5, completing approval of all five API Design review batches (Sections 1–16).  
**Baseline version:** 1.0

---

## End of Document
