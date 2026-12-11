# Atlas — Database Design Document (DDD)

**Project:** Atlas  
**Tagline:** Always know what to learn next.  
**Document:** Database Design Document  
**Version:** 1.0  
**Status:** Approved / Baseline  
**Primary Database:** PostgreSQL  
**Architecture:** Modular Monolith

---

# 1. Database Design Principles

The Atlas database is designed to support the product principle:

> **Human-controlled learning with AI-assisted guidance.**

The database must preserve learner ownership, learning continuity, contextual relationships, and historical learning information while remaining simple enough for the MVP.

Key principles:

- Maintain clear ownership of learner data.
- Keep Topics as the central organizing entity.
- Preserve relationships between Topics, Resources, Learning Sessions, Tasks, Progress, Learning Paths, and Projects.
- Preserve historical learning context.
- Enforce structural integrity in the database where practical.
- Keep complex business rules in the application/service layer.
- Prefer normalization and consistency over premature optimization.
- Use query-driven indexing.
- Avoid unnecessary database or infrastructure complexity.
- Design for future extensibility without implementing deferred features prematurely.

---

# 2. Domain Model

Atlas's core learning domain is centered around the Topic.

The primary domain entities are:

- User
- Topic
- Learning Path
- Resource
- Learning Session
- Task
- Project
- Progress
- XP Record
- Streak
- Achievement
- User Achievement

Topics organize learning resources and activities. Learning Sessions preserve learning context and continuity. Learning Paths organize Topics into structured learning sequences. Projects are independent practical entities that can reference multiple Topics.

The AI Mentor operates as an assisting subsystem and does not become the owner of learner data.

---

# 3. Entity Design

## 3.1 User

Represents the learner and owns personal learning data.

Typical attributes:

- `user_id`
- account/authentication-related information
- `created_at`
- `updated_at`

A user's learning data must remain isolated from other users.

## 3.2 Topic

Represents a unit of learning and is the central organizational entity.

Attributes include:

- `topic_id`
- `user_id`
- `parent_topic_id`
- `name`
- `description`
- `status`
- `created_at`
- `updated_at`

Topics may be nested.

Topic overlap is permitted when the learning context is legitimately different.

## 3.3 Learning Path

Represents an organized sequence or collection of Topics.

Attributes include:

- `learning_path_id`
- `user_id`
- `name`
- `description`
- `status`
- timestamps

Learning Path progress is derived from associated Topic progress rather than maintained as a second independent progress source.

## 3.4 Resource

Represents a learning resource such as documentation, article, video, book, or other learning material.

Attributes include:

- `resource_id`
- `user_id`
- `title`
- `description`
- `resource_type`
- `location`
- timestamps

A persisted Resource must belong to at least one Topic.

## 3.5 Learning Session

Represents a concrete learning activity/session and preserves continuity.

Attributes include:

- `session_id`
- `user_id`
- `topic_id`
- `started_at`
- `ended_at`
- `status`
- notes/context
- timestamps

Sessions preserve where the learner was and what happened during learning.

## 3.6 Task

Represents an actionable learning task.

Attributes include:

- `task_id`
- `user_id`
- `topic_id`
- `title`
- `description`
- `status`
- `priority`
- `due_at`
- timestamps

## 3.7 Project

Represents practical work that may combine knowledge from multiple Topics.

Attributes include:

- `project_id`
- `user_id`
- `name`
- `description`
- `status`
- timestamps

Projects are independent from Learning Paths.

## 3.8 Progress

Represents persisted progress at Topic level.

Attributes include:

- `progress_id`
- `user_id`
- `topic_id`
- progress-related fields
- timestamps

A unique constraint exists for `(user_id, topic_id)`.

Learning Path progress is derived from associated Topics.

## 3.9 XP Record

Represents an individual XP-awarding event.

Attributes include:

- `xp_record_id`
- `user_id`
- `amount`
- `source`
- `created_at`

XP records preserve history.

## 3.10 Streak

Represents the learner's streak state.

One active streak record exists per user.

## 3.11 Achievement

Represents an achievement definition.

## 3.12 User Achievement

Associates a user with an earned achievement and records when it was earned.

Non-repeatable achievements must not be awarded more than once.

---

# 4. Relationships & Cardinality

Core relationships include:

- User → Topics: one-to-many
- Topic → child Topics: one-to-many
- Learning Path ↔ Topic: many-to-many
- Topic ↔ Resource: many-to-many
- User → Learning Sessions: one-to-many
- Topic → Learning Sessions: one-to-many
- Session ↔ Resource: many-to-many
- Session ↔ Task: many-to-many
- Topic → Tasks: one-to-many
- Project ↔ Topic: many-to-many
- User → Progress: one-to-many
- Topic → Progress: one-to-many from the Topic perspective across users
- User → XP Records: one-to-many
- User → Streak: one-to-one
- User ↔ Achievement: many-to-many through User Achievement

Learning Path deletion removes its Topic associations but does not delete the Topics.

Projects remain independent from Learning Paths.

---

# 5. Conceptual ER Model

The conceptual model is centered on Topics:

```text
                         ┌─────────────┐
                         │    User     │
                         └──────┬──────┘
                                │
              ┌─────────────────┼─────────────────┐
              │                 │                 │
              ▼                 ▼                 ▼
          ┌────────┐       ┌───────────┐     ┌──────────┐
          │ Topics │       │ Learning  │     │ Projects │
          │        │       │   Paths   │     │          │
          └───┬────┘       └─────┬─────┘     └────┬─────┘
              │                  │                 │
              │                  └──────► Topics ◄─┘
              │
      ┌───────┼────────┬──────────────┐
      │       │        │              │
      ▼       ▼        ▼              ▼
 Resources Sessions   Tasks        Progress
              │
              ├────► Resources
              └────► Tasks

User ───► XP Records
User ───► Streak
User ───► User Achievements ◄── Achievements
```

The diagram is conceptual; physical foreign keys and junction tables implement these relationships.

---

# 6. Logical Database Schema

The logical schema consists of the following principal tables.

## User

`users`

- `user_id` PK
- account/authentication fields
- `created_at`
- `updated_at`

## Topics

`topics`

- `topic_id` PK
- `user_id` FK
- `parent_topic_id` FK → `topics.topic_id`
- `name`
- `description`
- `status`
- timestamps

## Learning Paths

`learning_paths`

- `learning_path_id` PK
- `user_id` FK
- `name`
- `description`
- `status`
- timestamps

`learning_path_topics`

- `learning_path_id` FK
- `topic_id` FK
- composite PK/unique association

## Resources

`resources`

- `resource_id` PK
- `user_id` FK
- `title`
- `description`
- `resource_type`
- `location`
- timestamps

`topic_resources`

- `topic_id` FK
- `resource_id` FK
- composite PK/unique association

## Learning Sessions

`learning_sessions`

- `session_id` PK
- `user_id` FK
- `topic_id` FK
- `started_at`
- `ended_at`
- `status`
- notes/context
- timestamps

`session_resources`

- `session_id` FK
- `resource_id` FK

`session_tasks`

- `session_id` FK
- `task_id` FK

## Tasks

`tasks`

- `task_id` PK
- `user_id` FK
- `topic_id` FK
- `title`
- `description`
- `status`
- `priority`
- `due_at`
- timestamps

## Projects

`projects`

- `project_id` PK
- `user_id` FK
- `name`
- `description`
- `status`
- timestamps

`project_topics`

- `project_id` FK
- `topic_id` FK

## Progress

`progress`

- `progress_id` PK
- `user_id` FK
- `topic_id` FK
- progress fields
- timestamps
- unique `(user_id, topic_id)`

## Gamification

`xp_records`

- `xp_record_id` PK
- `user_id` FK
- `amount`
- `source`
- `created_at`

`streaks`

- `streak_id` PK
- `user_id` FK UNIQUE
- streak fields

`achievements`

- `achievement_id` PK
- achievement definition fields

`user_achievements`

- `user_id` FK
- `achievement_id` FK
- `earned_at`
- composite uniqueness for non-repeatable achievements

---

# 7. Normalization Review

The logical model satisfies the principles of:

## First Normal Form (1NF)

Attributes are atomic and repeating groups are represented using separate association tables.

## Second Normal Form (2NF)

Non-key attributes depend on the complete key. Junction tables contain relationship-specific information rather than duplicated entity attributes.

## Third Normal Form (3NF)

Non-key attributes depend on the key and not on other non-key attributes.

No intentional denormalization is required for the MVP.

The design follows:

> Normalize first; optimize with evidence later.

---

# 8. Constraints & Integrity

The database should enforce structural integrity wherever practical.

## Primary Keys

Every core entity has a primary key.

## Foreign Keys

Relationships are represented through foreign keys.

## Required Fields

Mandatory attributes should use `NOT NULL` where appropriate.

## Unique Constraints

Examples:

- `(user_id, topic_id)` for Topic Progress
- `(learning_path_id, topic_id)` for Learning Path membership
- `(topic_id, resource_id)` for Resource membership
- `(user_id, achievement_id)` where achievements are non-repeatable

## Topic Hierarchy

The database can prevent a Topic from referencing itself.

Deeper circular ancestry requires application-level validation.

## Resource Ownership

A Resource must belong to at least one Topic.

This rule requires application/service-layer enforcement, normally within a transaction.

## Ownership Integrity

Operations must verify that referenced entities belong to the authenticated user.

## Cascade Policy

No blanket cascade deletion should be used.

Relationship cleanup may cascade where safe, while historical learning entities should be protected.

---

# 9. Indexing Strategy

Indexing follows a query-driven approach.

Indexes should support:

- primary-key lookups
- important foreign-key lookups
- association-table lookups
- recent Learning Session queries
- Topic Progress queries
- common dashboard operations

Important expected indexes include:

- primary-key indexes
- indexes on important `user_id` foreign keys
- indexes on association-table foreign keys
- unique index for `(user_id, topic_id)` on Progress
- likely `(user_id, started_at)` for recent Sessions

Composite indexes should only be added when justified by actual query patterns.

Avoid indexing every column or creating speculative indexes.

---

# 10. Data Lifecycle & Deletion Strategy

Atlas uses a hybrid lifecycle strategy.

## Organizational Entities

Entities such as Topics and Learning Paths should generally support archival/status-based lifecycle handling.

## Historical Learning Activity

Learning Sessions and other historical learning records should be preserved where appropriate.

Deleting or archiving an organizational entity must not unnecessarily destroy historical learning context.

## Learning Paths

Deleting a Learning Path removes its association with Topics but does not delete the Topics.

## Projects

Projects remain independent and should not be deleted as a consequence of Learning Path changes.

## Account Deletion

Account deletion will require an explicit privacy/deletion workflow and should not rely on uncontrolled database cascades.

---

# 11. Transaction Boundaries & Consistency

Transaction boundaries are defined around business operations.

## Operations requiring atomicity

### Resource Creation

Creating a Resource and establishing its required Topic association should succeed or fail as one business operation.

### Session Completion

Core Session completion and required progress updates should be atomic.

### Task Completion

If completion immediately awards XP or changes authoritative progress, those changes should occur within the appropriate transaction.

## Eventual Consistency

Non-critical secondary processing may be asynchronous, including:

- AI context enrichment
- analytics
- other non-authoritative processing

## Idempotency

Operations that may be retried must avoid duplicate effects.

XP awarding is particularly important because retrying an operation must not unintentionally award XP multiple times.

## AI Mentor

The AI Mentor must not autonomously modify authoritative learner data.

The modular monolith may use cross-module transactions for a single business operation, but modules should not freely modify each other's tables.

---

# 12. Data Security & Privacy

## Learner Data Isolation

Every user-owned record must be associated with the correct user and protected by authorization checks.

## Least Privilege

Database/application access should follow least-privilege principles.

## Defense in Depth

Security should be enforced at multiple layers rather than relying on one mechanism.

## AI Context

The AI Mentor should receive only relevant context required for its task.

The AI context layer should not become an uncontrolled duplicate database.

## Encryption

Data should be protected:

- in transit
- at rest where appropriate

Secrets must not be stored in source code.

## Audit Complexity

Extensive audit infrastructure is not required for the MVP unless a concrete requirement emerges.

## Account Deletion

Account deletion should follow an explicit privacy-aware workflow.

---

# 13. Database Technology Selection

## Decision

**PostgreSQL is selected as the primary relational database for Atlas.**

## Options Considered

1. PostgreSQL
2. MySQL
3. NoSQL database

## Rationale

PostgreSQL provides a strong fit because Atlas requires:

- relational integrity
- transactions
- many-to-many relationships
- recursive Topic hierarchy
- complex queries
- strong constraint support
- JSON support where justified
- extensibility

MySQL could also support the domain, but PostgreSQL provides a stronger overall fit.

A NoSQL database is not preferred as the core database because Atlas has a relationship-heavy domain with strong consistency requirements.

PostgreSQL features should only be used when they provide clear value.

---

# 14. Physical Database Design

The physical database is PostgreSQL-oriented.

## Identifiers

UUIDs are used for primary identifiers.

## Timestamps

`TIMESTAMPTZ` is preferred for time-aware fields.

## Common Metadata

Entities use appropriate:

- `created_at`
- `updated_at`

Historical entities additionally use domain-specific timestamps such as:

- `started_at`
- `ended_at`

## Topic Hierarchy

`topics.parent_topic_id` references `topics.topic_id`.

## Learning Paths

Learning Path membership is implemented through:

`learning_path_topics`

## Resources

Resource membership is implemented through:

`topic_resources`

A persisted Resource must have at least one Topic.

## Sessions

Learning Sessions contain:

- user ownership
- primary Topic
- lifecycle timestamps
- status
- contextual information

Session relationships are implemented using:

- `session_resources`
- `session_tasks`

## Tasks

Tasks have a primary Topic and user ownership.

## Projects

Projects are independent entities with Topic associations through:

`project_topics`

## Progress

Progress is stored at Topic level and uniquely identified per user/Topic combination.

## Gamification

XP history is retained in `xp_records`.

A user's current streak is represented through `streaks`.

Achievements are represented through `achievements` and `user_achievements`.

## Lifecycle Fields

Do not introduce a universal `is_deleted` field for every entity.

Use domain-appropriate mechanisms such as:

- status
- `archived_at`
- other lifecycle fields

where required.

## PostgreSQL Features

Useful PostgreSQL features include:

- UUID
- `TIMESTAMPTZ`
- foreign keys
- CHECK constraints
- composite unique constraints
- B-tree indexes
- recursive queries
- JSONB where justified

---

# 15. Final Database Architecture Review

The complete database design was reviewed against:

- domain completeness
- ownership boundaries
- relationships and cardinality
- integrity constraints
- normalization
- transaction consistency
- indexing
- lifecycle behavior
- security
- PostgreSQL suitability
- modular-monolith compatibility
- MVP scope
- future extensibility

## Review Results

| Area | Status |
|---|---|
| Domain Model | Approved |
| Entity Design | Approved |
| Relationships | Approved |
| Topic Hierarchy | Approved |
| Resource Model | Approved |
| Learning Sessions | Approved |
| Progress Model | Approved |
| Constraints | Approved |
| Transactions | Approved |
| Indexing | Approved |
| Lifecycle | Approved |
| Security | Approved |
| PostgreSQL Design | Approved |
| MVP Complexity | Approved |
| Modular Monolith Alignment | Approved |
| Future Extensibility | Approved |

### Blocking Issues

**None.**

### Implementation Observation

Ownership-aware authorization should become a standardized backend convention during API design.

This does not require a database redesign.

---

# 16. Database Design Baseline

The Atlas Database Design is now considered the approved baseline for implementation.

The design establishes:

- PostgreSQL as the database technology.
- Topics as the central organizing entity.
- Topic-level persisted Progress.
- Derived Learning Path progress.
- Learning Sessions as independent historical entities.
- Resources requiring Topic association.
- Projects independent from Learning Paths.
- Strong relational integrity.
- Application-level enforcement for complex business rules.
- Query-driven indexing.
- Hybrid lifecycle management.
- Strong consistency for authoritative learning state.
- AI Mentor separation from autonomous data modification.
- A normalized schema suitable for the Atlas MVP.
- Extensibility for future features without prematurely implementing them.

## Document Status

**Status: APPROVED / BASELINE**

**Next Engineering Phase: API Design**

The API phase should translate this database/domain model into business operations and application interfaces while preserving the ownership, transaction, validation, and consistency rules defined here.
