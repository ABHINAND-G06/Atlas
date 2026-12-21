# Atlas Manual

This manual describes the Atlas source code. It tells you what each file does.
It also lists each class and function.

This manual uses ASD-STE100 Simplified Technical English rules:

- Use short sentences. Put one idea in each sentence.
- Use the active voice.
- Use the same word for the same thing.
- Use "Topic", "Resource", "Learning Session", "Learning Task", "Learning
  Path", "Project", "Achievement" and "Mentor" as defined terms.
- Use "must" for a necessary condition. Use "can" for a possible action.

Read [README.md](README.md) first for the project summary. Read
[docs/Atlas_Setup_and_Runbook.md](docs/Atlas_Setup_and_Runbook.md) before you
start the system.

## 1. System purpose

Atlas is an AI-assisted learning manager for one learner. A learner owns all
learning records. The records are private to that learner.

Atlas keeps these records:

- **Topic**: a unit of learning. A Topic can have a parent Topic.
- **Resource**: a book, article, video, course, note or other material. A
  Resource must have at least one Topic.
- **Learning Session**: one period of study on one Topic.
- **Learning Task**: one concrete action on one Topic.
- **Learning Path**: a named group of Topics. Progress is derived from the
  Topics.
- **Project**: practical work that uses knowledge from one or more Topics.
- **Topic progress**: a stored value from 0 to 100.
- **Achievement**: a milestone definition and its earned state.

The AI Mentor gives advice. It cannot write learning data. It cannot change
progress, XP or a streak.

## 2. Architecture

Atlas has two applications:

1. The **backend** is a FastAPI modular monolith in `backend/app/`.
2. The **web client** is a React single-page application in `frontend/src/`.

The backend has four layers:

| Layer | Directory | Job |
| --- | --- | --- |
| HTTP | `backend/app/api/` | Authenticate, validate, and route requests |
| Schema | `backend/app/schemas/` | Define request and response bodies |
| Service | `backend/app/services/` | Hold business rules and transactions |
| Data | `backend/app/db/` | Define ORM models and database sessions |

Cross-cutting code is in `backend/app/core/`. Domain values are in
`backend/app/domain/constants.py`.

The web client has these layers:

| Layer | Directory | Job |
| --- | --- | --- |
| Entry | `frontend/src/main.tsx`, `App.tsx` | Start React, Query Client and routes |
| Page | `frontend/src/pages/` | Show one workflow or record view |
| Component | `frontend/src/components/` | Show reusable interface parts |
| Context | `frontend/src/contexts/` | Hold the signed-in learner |
| Library | `frontend/src/lib/` | Call the API, format values, define types |

### Request flow

1. The browser sends a request to `/api/v1/<route>`.
2. `RequestContextMiddleware` attaches a request identifier and sets safe
   headers.
3. The router dependency reads the session cookie. It loads the learner.
4. For an unsafe method, `require_csrf` compares the CSRF cookie with the
   `X-CSRF-Token` header.
5. The router validates the body with a Pydantic schema.
6. The service checks ownership. It applies the rule in one transaction.
7. The router returns the response model or the standard error body.

The standard error body has this shape:

```json
{"error": {"code": "code", "message": "message", "details": null, "request_id": "id"}}
```

## 3. Global rules

Use these rules when you change the code.

### 3.1 Authentication and cookies

- The backend stores a random session token in an HttpOnly cookie named
  `atlas_session`. The database stores only the SHA-256 digest.
- The backend sets a readable cookie named `atlas_csrf`. The browser must send
  its value in the `X-CSRF-Token` header on every unsafe request.
- Passwords use scrypt with a random salt. The encoded string is portable.
- A password reset token is single-use and expires.
- A login or reset request is rate-limited by client address.
- The API must not reveal whether an email address exists during a reset
  request.

### 3.2 Ownership and isolation

- Every learner-owned table has a `user_id` or a relation to a parent record
  that has one.
- `backend/app/services/ownership.py` holds the shared ownership checks.
- A request for a record owned by another learner returns `404`.
- A request that mixes owned records with a foreign identifier fails. The
  service does not ignore the foreign identifier.

### 3.3 Lifecycle and deletion

- Resource and Task deletion uses soft archive with `archived_at`.
- An archived Resource or Task is read-only. It stays in history.
- A Topic has no delete endpoint.
- Deleting a Learning Path removes its Topic links only. The Topics remain.
- Deleting a Project removes its Topic links only. The Topics remain.
- A Learning Path and a Project can use the same Topic at the same time.
- A Topic cycle is not valid. A Topic cannot use its own descendant as parent.

### 3.4 Idempotency and retry

- Session completion and request-sensitive creation accept the
  `X-Idempotency-Key` header.
- The `idempotency_keys` table stores the request hash and the first result.
- The same key with the same body returns the stored result. The header
  `Idempotent-Replay: true` marks the response.
- The same key with a different body returns `409`.
- A duplicate Task completion returns the completed Task without a second XP
  award.
- XP uses a unique source record. A retry cannot add XP two times.

### 3.5 Progress and time

- Topic progress uses 70 percent Task completion and 30 percent Session
  engagement.
- Session engagement reaches its full value at three completed Sessions.
- A Topic with no Tasks uses Session engagement alone.
- Learning Path progress is the equal-weight mean of its Topic progress
  values. An empty Learning Path has `null` progress.
- A Project does not change progress.
- UTC is the storage format. The learner timezone controls a calendar day,
  the previous-day view and streak dates.
- A streak needs a meaningful activity event. A page view is not an activity.

### 3.6 AI Mentor

- The Mentor reads only the learner's own records.
- The Mentor response has `source`, `degraded` and `context_summary` fields.
- With no `AI_API_KEY`, the service returns a deterministic local fallback.
- On a provider timeout or error, the service returns the fallback and marks
  `degraded` as true.
- The AI routes are read-only by design. They do not call a write service.

## 4. Backend source reference

Each table below lists the symbols in one file. A private name starts with an
underscore. The table includes the short purpose from the source docstring.

### backend/app/__init__.py

Purpose: Atlas backend application package.

### backend/app/api/__init__.py

Purpose: HTTP API package for Atlas.

### backend/app/api/deps.py

Purpose: Request dependencies for authentication, CSRF and cookies.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `read_session_token` | function | Return the session cookie value from the request. |
| `get_current_user` | function | Return the authenticated learner or raise 401. |
| `get_auth_session` | function | Return the current authentication session from request state. |
| `require_csrf` | function | Enforce the double-submit CSRF token for unsafe requests. |
| `ensure_csrf_cookie` | function | Return the CSRF token and add its cookie when missing. |
| `set_session_cookie` | function | Add the secure session cookie to a response. |
| `clear_auth_cookies` | function | Remove the session and CSRF cookies. |
| `idempotency_replay_response` | function | Return the stored result of an idempotent operation. |

### backend/app/api/v1/__init__.py

Purpose: Version 1 API routers for Atlas.

### backend/app/api/v1/ai.py

Purpose: Advisory AI Mentor endpoints.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `_allow` | function | Apply the per-learner AI request limit. |
| `greeting` | function | Return a contextual, non-blocking greeting. |
| `recap` | function | Return a recap of recent completed learning. |
| `explanations` | function | Return an explanation for an explicit learner question. |
| `next_steps` | function | Return advisory next-step guidance. |
| `resource_recommendations` | function | Return advisory Resource recommendations. |
| `revision` | function | Return advisory revision guidance. |
| `relationships` | function | Return suggested Topic relationships. No relationship is saved. |
| `organization_suggestions` | function | Return organization suggestions that need learner confirmation. |

### backend/app/api/v1/auth.py

Purpose: Authentication and session endpoints.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `_client_ip` | function | Return the direct client address for rate limiting. |
| `csrf_token` | function | Return a CSRF token and set its cookie when missing. |
| `register` | function | Register one learner and open a server-side session. |
| `login` | function | Authenticate one learner and rotate the server-side session. |
| `logout` | function | Revoke the current session and clear authentication cookies. |
| `me` | function | Return the authenticated learner profile. |
| `request_password_reset` | function | Create a password reset token without revealing account existence. |
| `confirm_password_reset` | function | Set a new password for a valid single-use reset token. |
| `session_status` | function | Confirm that the current session is valid. |

### backend/app/api/v1/dashboard.py

Purpose: Dashboard and Learning Continuity endpoints.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `get_dashboard` | function | Return all Dashboard data in one response. |
| `get_summary` | function | Return compact counts, streak and local date. |
| `get_recent_activity` | function | Return recent learner activity in newest-first order. |
| `get_statistics` | function | Return a 14-day activity series and all-time statistics. |
| `get_previous_day` | function | Return the Previous-Day Snapshot in the learner's timezone. |
| `get_last_learned_topic` | function | Return the latest meaningful learning context. |
| `resume` | function | Return authorized context for continuing learning. |
| `learning_history` | function | Return completed Learning Sessions for the continuity view. |
| `learning_history_detail` | function | Return one historical Session and its Topic progress. |
| `continuation` | function | Return advisory continuation options without changing data. |
| `_streak_out` | function | Return the learner's streak in API form. |

### backend/app/api/v1/gamification.py

Purpose: Experience Point, streak and Achievement endpoints.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `get_summary` | function | Return XP, level, streak and Achievement state. |
| `xp_history` | function | Return one page of Experience Point history. |
| `achievements` | function | Return all Achievement definitions and earned state. |
| `streak` | function | Return the learner's streak state. |

### backend/app/api/v1/health.py

Purpose: Health-check endpoints.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `health` | function | Return API and database health. |

### backend/app/api/v1/learning_paths.py

Purpose: Learning Path endpoints.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `list_paths` | function | Return a filtered page of Learning Paths. |
| `create_path` | function | Create a Learning Path with Topic associations. |
| `get_path` | function | Return one Learning Path with Topics and derived progress. |
| `update_path` | function | Update one Learning Path. |
| `delete_path` | function | Delete a Learning Path. Its Topics remain. |
| `path_topics` | function | Return Topics associated with one Learning Path. |
| `add_topic` | function | Add one Topic to a Learning Path. |
| `replace_topics` | function | Replace all Topic associations for a Learning Path. |
| `remove_topic` | function | Remove one Topic association from a Learning Path. |

### backend/app/api/v1/onboarding.py

Purpose: Onboarding endpoints for first-use setup.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `get_state` | function | Return onboarding progress and suggestions. |
| `update_state` | function | Save partial onboarding progress. |
| `complete` | function | Complete onboarding and create optional starter learning data. |
| `skip` | function | Skip onboarding without creating starter data. |

### backend/app/api/v1/progress.py

Purpose: Progress read endpoints for Topics and Learning Paths.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `progress_overview` | function | Return progress for all active Topics. |
| `topic_progress` | function | Return authoritative progress for one owned Topic. |
| `learning_path_progress` | function | Return derived progress for one owned Learning Path. |

### backend/app/api/v1/projects.py

Purpose: Project endpoints.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `list_projects` | function | Return a filtered page of Projects. |
| `create_project` | function | Create one Project with optional Topic associations. |
| `get_project` | function | Return one Project. |
| `update_project` | function | Update one Project or replace its Topic associations. |
| `delete_project` | function | Delete one Project. Its Topics remain. |
| `add_topic` | function | Add one Topic association to a Project. |
| `replace_topics` | function | Replace all Topic associations for a Project. |
| `remove_topic` | function | Remove one Topic association from a Project. |

### backend/app/api/v1/resources.py

Purpose: Resource management endpoints.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `list_resources` | function | Return a filtered page of Resources. |
| `create_resource` | function | Create a Resource with at least one Topic association. |
| `get_resource` | function | Return one Resource with Topic references. |
| `update_resource` | function | Update one Resource or replace its Topic associations. |
| `archive_resource` | function | Archive one Resource and preserve Session history. |
| `resource_topics` | function | Return Topic references for one Resource. |
| `add_topic` | function | Add one Topic association to a Resource. |
| `replace_topics` | function | Replace all Topic associations for a Resource. |
| `remove_topic` | function | Remove one Topic association while keeping at least one Topic. |

### backend/app/api/v1/sessions.py

Purpose: Learning Session endpoints.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `list_sessions` | function | Return a filtered page of Learning Sessions. |
| `start_session` | function | Start one Learning Session. |
| `get_session` | function | Return one Learning Session with full context. |
| `update_session` | function | Update Session notes or summary. |
| `complete_session` | function | Complete one Learning Session and record its context. |

### backend/app/api/v1/tasks.py

Purpose: Learning Task endpoints.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `list_tasks` | function | Return a filtered page of Learning Tasks. |
| `create_task` | function | Create one Learning Task. |
| `get_task` | function | Return one Learning Task. |
| `update_task` | function | Update one Learning Task. |
| `archive_task` | function | Archive one Learning Task. |
| `complete_task` | function | Complete one Learning Task and award XP once. |

### backend/app/api/v1/topics.py

Purpose: Topic organization endpoints.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `list_topics` | function | Return a filtered page of Topics. |
| `tree` | function | Return the nested Topic hierarchy. |
| `create_topic` | function | Create one Topic. |
| `get_topic` | function | Return one Topic with context. |
| `update_topic` | function | Update one Topic or move it in the hierarchy. |
| `children` | function | Return direct child Topics. |
| `topic_resources` | function | Return Resources associated with one Topic. |
| `topic_sessions` | function | Return Learning Sessions associated with one Topic. |
| `topic_tasks` | function | Return Learning Tasks associated with one Topic. |

### backend/app/api/v1/users.py

Purpose: Learner profile endpoints.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `get_profile` | function | Return the authenticated learner profile. |
| `update_profile` | function | Update the learner's display name, timezone or goal. |

### backend/app/core/__init__.py

Purpose: Cross-cutting concerns for Atlas: configuration, security and errors.

### backend/app/core/config.py

Purpose: Application settings for Atlas.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `Settings` | class | Hold all runtime configuration for the Atlas backend. |
| `Settings.validate_environment` | method | Accept only known environment names. |
| `Settings.validate_database_url` | method | Reject an empty database URL and normalize legacy prefixes. |
| `Settings.is_production` | method | Return True when the application runs in production. |
| `Settings.secure_cookies` | method | Return whether session cookies require HTTPS. |
| `Settings.allowed_origins` | method | Return the explicit list of allowed browser origins. |
| `Settings.ai_enabled` | method | Return True when an external AI provider is configured. |
| `get_settings` | function | Return the cached settings object for the current process. |
| `reset_settings_cache` | function | Clear the settings cache. Tests use this helper. |

### backend/app/core/errors.py

Purpose: Consistent error responses for the Atlas API.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `AppError` | class | Represent an expected application error with a safe response. |
| `AppError.__init__` | method | Store the error code, HTTP status, message and optional details. |
| `error_payload` | function | Build the canonical error body for one request. |
| `register_exception_handlers` | function | Add all exception handlers to the FastAPI application. |

### backend/app/core/logging.py

Purpose: Logging configuration for the Atlas backend.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `configure_logging` | function | Configure process-wide logging one time. |

### backend/app/core/middleware.py

Purpose: HTTP middleware for request identity, origin checks and safe headers.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `RequestContextMiddleware` | class | Attach a request identifier and enforce basic HTTP protections. |
| `RequestContextMiddleware.dispatch` | method | Process one HTTP request and return one HTTP response. |

### backend/app/core/rate_limit.py

Purpose: Small in-process rate limiter for sensitive Atlas operations.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `FixedWindowLimiter` | class | Limit operations per key inside a fixed time window. |
| `FixedWindowLimiter.__init__` | method | Create an empty limiter with a thread lock. |
| `FixedWindowLimiter.check` | method | Raise a 429 error when the key exceeds the limit. |
| `FixedWindowLimiter._prune` | method | Remove empty or expired buckets. The caller holds the lock. |
| `FixedWindowLimiter.reset` | method | Clear all recorded events. Tests use this helper. |

### backend/app/core/security.py

Purpose: Password, token and cookie security helpers for Atlas.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `hash_password` | function | Hash one password with a random salt and return a portable string. |
| `verify_password` | function | Return True when the password matches the stored hash. |
| `generate_session_token` | function | Return a new opaque session token. |
| `generate_csrf_token` | function | Return a new CSRF token for the double-submit cookie pattern. |
| `token_digest` | function | Return a stable SHA-256 digest for storage lookup. |
| `constant_time_equal` | function | Compare two strings without leaking timing information. |

### backend/app/db/__init__.py

Purpose: Database package for Atlas models and sessions.

### backend/app/db/base.py

Purpose: Declarative base and shared database types for Atlas.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `Base` | class | Base class for all Atlas ORM models. |
| `utc_now` | function | Return the current time as a timezone-aware UTC value. |
| `UTCDateTime` | class | Store timezone-aware UTC values on every supported database. |
| `UTCDateTime.process_bind_param` | method | Normalize one value to UTC before storage. |
| `UTCDateTime.process_result_value` | method | Attach UTC to stored values and return them in UTC. |

### backend/app/db/models.py

Purpose: Relational models for Atlas.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `User` | class | Represent one Atlas learner account. |
| `AuthSession` | class | Represent one server-side authentication session. |
| `PasswordResetToken` | class | Represent one single-use password recovery token. |
| `Topic` | class | Represent a unit of learning and its place in a Topic hierarchy. |
| `LearningPath` | class | Represent a named learning objective that groups Topics. |
| `LearningPathTopic` | class | Associate a Learning Path with a Topic. |
| `Resource` | class | Represent one learning Resource owned by a learner. |
| `TopicResource` | class | Associate a Resource with a Topic. |
| `LearningSession` | class | Represent one recorded learning period and its context. |
| `SessionResource` | class | Associate a Learning Session with a used Resource. |
| `SessionTask` | class | Associate a Learning Session with a completed Learning Task. |
| `Task` | class | Represent one concrete learning action. |
| `Project` | class | Represent practical work that combines knowledge from Topics. |
| `ProjectTopic` | class | Associate a Project with a Topic. |
| `TopicProgress` | class | Store persisted progress for one Topic and one learner. |
| `XpRecord` | class | Store one Experience Point award event. |
| `Streak` | class | Store the current and longest learning streak for one learner. |
| `Achievement` | class | Store the definition of one Achievement. |
| `UserAchievement` | class | Associate a learner with an earned Achievement. |
| `IdempotencyKey` | class | Store the result of a retry-sensitive operation. |

### backend/app/db/session.py

Purpose: Database engine and session management for Atlas.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `build_engine` | function | Create a SQLAlchemy engine for the supplied database URL. |
| `get_db` | function | Yield one database session and close it after the request. |
| `session_scope` | function | Provide a transaction scope for service code and scripts. |

### backend/app/domain/__init__.py

Purpose: Shared domain vocabulary for Atlas.

### backend/app/domain/constants.py

Purpose: Controlled vocabulary and business constants for Atlas.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `TopicStatus` | class | Lifecycle states for a Topic. |
| `LearningPathStatus` | class | Lifecycle states for a Learning Path. |
| `ResourceStatus` | class | Lifecycle states for a Resource. |
| `ResourceType` | class | Supported kinds of learning Resource. |
| `SessionStatus` | class | Lifecycle states for a Learning Session. |
| `TaskStatus` | class | Lifecycle states for a Learning Task. |
| `TaskPriority` | class | Priority levels for a Learning Task. |
| `ProjectStatus` | class | Lifecycle states for a Project. |
| `ExperienceLevel` | class | Learner experience levels used during onboarding. |
| `XpSource` | class | Stable sources of Experience Points. |
| `AchievementMetric` | class | Measurable conditions that can award an Achievement. |
| `ActivityType` | class | Kinds of activity shown in continuity views. |

### backend/app/main.py

Purpose: Atlas FastAPI application factory.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `_prepare_database` | function | Create missing local tables and seed Achievement definitions. |
| `lifespan` | function | Prepare configured resources before requests are served. |
| `create_app` | function | Build and configure one Atlas API application. |
| `root` | function | Return a short service identity and documentation links. |

### backend/app/schemas/__init__.py

Purpose: Request and response schemas for the Atlas API.

### backend/app/schemas/ai.py

Purpose: AI Mentor request and response schemas.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `AiRequestBase` | class | Hold optional learning context for an AI request. |
| `AiRequestBase.clean_question` | method | Trim the question and treat an empty value as missing. |
| `GreetingRequest` | class | Accept optional context for a contextual greeting. |
| `RecapRequest` | class | Accept optional context for a learning recap. |
| `ExplanationRequest` | class | Require a question for an on-demand explanation. |
| `NextStepsRequest` | class | Accept optional focus for next-step recommendations. |
| `ResourceRecommendationRequest` | class | Accept optional goal for Resource recommendations. |
| `RevisionRequest` | class | Accept optional context for revision suggestions. |
| `RelationshipsRequest` | class | Accept optional Topic identifiers for relationship suggestions. |
| `OrganizationSuggestionsRequest` | class | Accept optional context for organization suggestions. |
| `AiResponseOut` | class | Return advisory AI Mentor guidance. |

### backend/app/schemas/auth.py

Purpose: Authentication and learner profile schemas.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `validate_timezone_name` | function | Return a valid IANA timezone name or raise a clear error. |
| `RegisterRequest` | class | Accept the input for a new learner account. |
| `RegisterRequest.clean_display_name` | method | Trim the display name and reject a blank value. |
| `RegisterRequest.check_timezone` | method | Check the timezone name. |
| `RegisterRequest.check_password_strength` | method | Require a letter and a number for a basic password policy. |
| `LoginRequest` | class | Accept the input for a login request. |
| `UserOut` | class | Return the authenticated learner profile. |
| `ProfileUpdateRequest` | class | Accept a partial update of the learner profile. |
| `ProfileUpdateRequest.clean_display_name` | method | Trim the display name when supplied. |
| `ProfileUpdateRequest.check_timezone` | method | Check the timezone name when supplied. |
| `PasswordResetRequest` | class | Accept the email address for a password reset request. |
| `PasswordResetConfirm` | class | Accept a reset token and the new password. |
| `PasswordResetConfirm.check_password_strength` | method | Require a letter and a number for a basic password policy. |
| `PasswordResetRequestOut` | class | Return a neutral password reset acknowledgement. |
| `CsrfOut` | class | Return the double-submit CSRF token. |
| `MessageOut` | class | Return a short status message. |

### backend/app/schemas/common.py

Purpose: Shared schema types for the Atlas API.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `OrmModel` | class | Base model that can read values from ORM objects. |
| `PaginationMeta` | class | Describe one page of a paginated collection. |
| `Paginated` | class | Return a page of records and its pagination metadata. |
| `IdRef` | class | Identify one record by its identifier. |
| `Timestamped` | class | Add common timestamps to a response model. |

### backend/app/schemas/dashboard.py

Purpose: Dashboard and learning continuity schemas.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `LastLearnedTopicOut` | class | Return the latest meaningful learning context for a Topic. |
| `PreviousDayOut` | class | Return the Previous-Day Snapshot for the learner's timezone. |
| `DashboardSummaryOut` | class | Return the compact counts shown on the Dashboard. |
| `ActivityOut` | class | Return one recent learning activity entry. |
| `DailyActivityOut` | class | Return one day of learning activity. |
| `TopTopicOut` | class | Return one Topic in the statistics ranking. |
| `DashboardStatisticsOut` | class | Return statistics for charts and summaries. |
| `DashboardOut` | class | Return all data that the Dashboard needs in one response. |
| `ResumeRequest` | class | Accept a Topic or Session for context retrieval. |
| `ResumeOut` | class | Return authorized context to continue learning. |
| `ContinuationItemOut` | class | Return one advisory continuation option. |
| `ContinuationOut` | class | Return advisory next-step options without changing data. |
| `LearningHistoryOut` | class | Return one page of Learning Session history. |
| `LearningHistoryDetailOut` | class | Return the full context of one historical Session. |
| `DashboardSummaryResponse` | class | Return the Dashboard summary. |
| `RecentActivityResponse` | class | Return recent learning activity. |
| `StatisticsResponse` | class | Return Dashboard statistics. |
| `PreviousDayResponse` | class | Return the Previous-Day Snapshot. |
| `LastLearnedTopicResponse` | class | Return the Last Learned Topic result. |
| `DailyGoalUpdate` | class | Accept a new daily learning goal. |
| `ContinuationQuery` | class | Accept optional filters for continuation guidance. |
| `ContinuationQuery.check_limit` | method | Return the validated query. |

### backend/app/schemas/gamification.py

Purpose: Gamification schemas for the Atlas API.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `XpRecordOut` | class | Return one Experience Point record. |
| `AchievementOut` | class | Return one Achievement definition and its earned state. |
| `StreakOut` | class | Return the learner's streak state. |
| `GamificationSummaryOut` | class | Return the learner's motivation summary. |

### backend/app/schemas/learning_path.py

Purpose: Learning Path schemas for the Atlas API.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `LearningPathCreate` | class | Accept the input for a new Learning Path. |
| `LearningPathCreate.clean_name` | method | Trim the name and reject a blank value. |
| `LearningPathUpdate` | class | Accept a partial update of a Learning Path. |
| `LearningPathUpdate.clean_name` | method | Trim the name when supplied. |
| `LearningPathOut` | class | Return one Learning Path and its derived progress. |
| `LearningPathDetail` | class | Return a Learning Path and its associated Topics. |
| `PathTopicRef` | class | Identify a Topic inside a Learning Path. |
| `TopicAssociationRequest` | class | Accept one Topic identifier for an association change. |
| `TopicAssociationReplace` | class | Accept a full replacement list of Topic identifiers. |
| `LearningPathList` | class | Return a list of Learning Paths. |

### backend/app/schemas/onboarding.py

Purpose: Onboarding schemas for Atlas.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `OnboardingOut` | class | Describe the onboarding state of the learner. |
| `OnboardingUpdate` | class | Accept a partial onboarding update. |
| `OnboardingUpdate.check_timezone` | method | Check the timezone name when supplied. |
| `StarterTopic` | class | Define one starter Topic for quick setup. |
| `StarterTopic.clean_name` | method | Trim the Topic name and reject a blank value. |
| `OnboardingCompleteRequest` | class | Accept the final choices of the onboarding flow. |
| `OnboardingCompleteRequest.check_timezone` | method | Check the timezone name when supplied. |
| `OnboardingCompleteRequest.clean_path_name` | method | Trim the Learning Path name when supplied. |
| `OnboardingCompleteOut` | class | Return the created onboarding records. |

### backend/app/schemas/progress.py

Purpose: Progress schemas for the Atlas API.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `TopicProgressOut` | class | Return persisted progress for one Topic. |
| `PathTopicProgress` | class | Return one Topic's progress inside a Learning Path. |
| `LearningPathProgressOut` | class | Return derived progress for one Learning Path. |
| `ProgressOverviewOut` | class | Return all Topic progress records for the learner. |

### backend/app/schemas/project.py

Purpose: Project schemas for the Atlas API.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `ProjectCreate` | class | Accept the input for a new Project. |
| `ProjectCreate.clean_name` | method | Trim the name and reject a blank value. |
| `ProjectUpdate` | class | Accept a partial update of a Project. |
| `ProjectUpdate.clean_name` | method | Trim the name when supplied. |
| `ProjectOut` | class | Return one Project with its Topic associations. |
| `ProjectList` | class | Return a list of Projects. |

### backend/app/schemas/resource.py

Purpose: Resource schemas for the Atlas API.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `ResourceCreate` | class | Accept the input for a new Resource. |
| `ResourceCreate.clean_title` | method | Trim the title and reject a blank value. |
| `ResourceCreate.clean_location` | method | Trim the location and treat an empty value as missing. |
| `ResourceUpdate` | class | Accept a partial update of a Resource. |
| `ResourceUpdate.clean_title` | method | Trim the title when supplied. |
| `ResourceUpdate.clean_location` | method | Trim the location and treat an empty value as missing. |
| `ResourceOut` | class | Return one Resource with its Topic associations. |
| `ResourceDetail` | class | Return a Resource and full Topic references. |
| `ResourceAssociationReplace` | class | Accept a full replacement list of Topic identifiers. |
| `ResourceList` | class | Return a list of Resources. |

### backend/app/schemas/session.py

Purpose: Learning Session schemas for the Atlas API.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `SessionResourceRef` | class | Identify a Resource used during a Learning Session. |
| `SessionTaskRef` | class | Identify a Learning Task linked to a Learning Session. |
| `SessionCreate` | class | Accept the input for a new Learning Session. |
| `SessionUpdate` | class | Accept a partial update of Session notes or summary. |
| `SessionComplete` | class | Accept the context to record when a Session completes. |
| `SessionOut` | class | Return one Learning Session with derived duration. |
| `SessionDetail` | class | Return a Session with its full learning context. |
| `SessionList` | class | Return a list of Learning Sessions. |

### backend/app/schemas/task.py

Purpose: Learning Task schemas for the Atlas API.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `TaskCreate` | class | Accept the input for a new Learning Task. |
| `TaskCreate.clean_title` | method | Trim the title and reject a blank value. |
| `TaskUpdate` | class | Accept a partial update of a Learning Task. |
| `TaskUpdate.clean_title` | method | Trim the title when supplied. |
| `TaskOut` | class | Return one Learning Task with its Topic name. |
| `TaskList` | class | Return a list of Learning Tasks. |

### backend/app/schemas/topic.py

Purpose: Topic schemas for the Atlas API.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `TopicRef` | class | Identify a Topic with its display name. |
| `TopicCreate` | class | Accept the input for a new Topic. |
| `TopicCreate.clean_name` | method | Trim the Topic name and reject a blank value. |
| `TopicUpdate` | class | Accept a partial update of a Topic. |
| `TopicUpdate.clean_name` | method | Trim the Topic name when supplied. |
| `TopicOut` | class | Return one Topic with useful learning context. |
| `TopicTreeOut` | class | Return a Topic and its child Topics. |
| `TopicList` | class | Return a list of Topics. |

### backend/app/services/__init__.py

Purpose: Application services for the Atlas domain modules.

### backend/app/services/ai_service.py

Purpose: AI Mentor services.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `_recent_sessions` | function | Return recent completed Sessions for AI context. |
| `_topic_resources` | function | Return active Resources for one Topic or the learner. |
| `_open_tasks` | function | Return open Tasks for AI context. |
| `_collect_context` | function | Build the minimum authorized context for one AI request. |
| `_call_provider` | function | Call an OpenAI-compatible chat completion endpoint. |
| `_format_recent` | function | Return a short textual recap from context rows. |
| `_fallback` | function | Return deterministic mentor guidance without an AI provider. |
| `_organization_issues` | function | Return deterministic organization observations for one learner. |
| `_relationships_context` | function | Build a Topic relationship context from supplied identifiers. |
| `_generate` | function | Generate an AI response or a safe fallback response. |
| `greeting` | function | Return a contextual, non-blocking greeting. |
| `recap` | function | Return a learning recap from authorized Session context. |
| `explanation` | function | Return an explanation for an explicit question. |
| `next_steps` | function | Return advisory next-step recommendations. |
| `resource_recommendations` | function | Suggest relevant saved Resources or external directions. |
| `revision` | function | Return revision suggestions after a meaningful period. |
| `relationships` | function | Return advisory Topic relationship suggestions. |
| `organization` | function | Return advisory organization suggestions. No data changes occur. |
| `recent_revision_candidates` | function | Return Topic names without recent completed Sessions. |
| `local_activity_days` | function | Return recent local activity dates for continuity prompts. |

### backend/app/services/auth_service.py

Purpose: Authentication, profile and password recovery services.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `normalize_email` | function | Return a canonical email address for lookup and storage. |
| `email_exists` | function | Return True when the normalized email is already registered. |
| `register_user` | function | Create one learner account and its initial streak record. |
| `authenticate` | function | Return the learner for valid credentials or raise 401. |
| `create_auth_session` | function | Create one server-side session and return its raw token. |
| `resolve_session` | function | Return the user and session for a valid raw token. |
| `revoke_session` | function | Revoke one authentication session. The operation is idempotent. |
| `revoke_all_sessions` | function | Revoke every authentication session for one learner. |
| `update_profile` | function | Apply a partial profile update and return the saved learner. |
| `user_out` | function | Convert a User model to its API representation. |
| `request_password_reset` | function | Create a password reset token without revealing account existence. |
| `reset_password` | function | Set a new password for a valid single-use reset token. |

### backend/app/services/dashboard_service.py

Purpose: Dashboard aggregation and learning continuity services.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `greeting_for` | function | Return a time-aware greeting with the learner's first name. |
| `_count` | function | Return one scalar count as a non-negative integer. |
| `_topic_name` | function | Return a Topic name or None. |
| `_session_minutes` | function | Return total completed Session minutes inside a UTC range. |
| `last_learned_topic` | function | Return the latest meaningful learning context. |
| `previous_day` | function | Return the Previous-Day Snapshot in the learner's timezone. |
| `summary` | function | Return compact counts for the Dashboard summary. |
| `recent_activity` | function | Return a merged, newest-first list of recent learning activity. |
| `statistics` | function | Return 14-day activity series and all-time learning statistics. |
| `dashboard` | function | Return the complete Dashboard response. |
| `_continuation_note` | function | Build a short factual resume note. |
| `resume` | function | Return authorized context for continuing learning. |
| `continuation` | function | Return advisory next-step options without changing learner data. |
| `learning_history` | function | Return Learning Session history for the continuity view. |
| `history_detail` | function | Return one historical Session and its Topic progress. |
| `recent_activity_response` | function | Return the recent-activity response model. |
| `statistics_response` | function | Return the statistics response model. |
| `resource_ids_for_topic` | function | Return active Resource identifiers for one Topic. |
| `default_achievement_sort` | function | Return a stable sort key for Achievement display. |

### backend/app/services/gamification_service.py

Purpose: Experience Points, streaks and Achievements for Atlas.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `seed_achievements` | function | Create missing Achievement definitions. The operation is idempotent. |
| `award_xp` | function | Award Experience Points once for one source record. |
| `record_streak_activity` | function | Update the learner's streak for one meaningful activity event. |
| `_achievement_value` | function | Return the current metric value used to evaluate Achievements. |
| `check_achievements` | function | Award all newly earned Achievements and their XP rewards. |
| `xp_total` | function | Return the learner's total Experience Points. |
| `get_streak` | function | Return the streak record for the learner. |
| `streak_out` | function | Convert a streak record to API form. |
| `achievement_list` | function | Return all Achievement definitions and the learner's earned state. |
| `summary` | function | Return the learner's XP, streak and Achievement summary. |
| `xp_history` | function | Return one page of Experience Point history. |
| `streak_ending_on` | function | Return the consecutive-day streak that ends on the supplied day. |
| `activity_days_between` | function | Return local activity dates with completed Sessions or Tasks. |
| `normalize_activity` | function | Return an activity datetime in UTC. Kept for service symmetry. |

### backend/app/services/idempotency_service.py

Purpose: Idempotency support for retry-sensitive operations.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `IdempotencyContext` | class | Hold the state of one idempotent operation. |
| `IdempotencyContext.is_replay` | method | Return True when the stored result must be returned. |
| `request_hash` | function | Return a stable SHA-256 hash for one logical request body. |
| `begin` | function | Start or replay one idempotent operation. |
| `finish` | function | Store the completed result for one idempotent operation. |
| `abort` | function | Remove the marker after a known failure so a retry can proceed. |
| `build_key` | function | Return a deterministic key. Tests and internal callers use it. |

### backend/app/services/learning_path_service.py

Purpose: Learning Path organization services.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `_path_name_exists` | function | Return True when the learner already has a Learning Path with the name. |
| `_topic_ids` | function | Return the associated Topic identifiers for one Learning Path. |
| `_serialize_path` | function | Convert one Learning Path to API form with derived progress. |
| `create_learning_path` | function | Create a Learning Path and its Topic associations atomically. |
| `list_learning_paths` | function | Return one filtered page of Learning Paths. |
| `get_learning_path` | function | Return one Learning Path with its Topics and derived progress. |
| `update_learning_path` | function | Apply a partial update to one Learning Path. |
| `delete_learning_path` | function | Delete a Learning Path and its associations. Topics remain. |
| `add_topic` | function | Add one Topic to a Learning Path. A repeat call has no side effect. |
| `remove_topic` | function | Remove one Topic association. A repeat call has no side effect. |
| `replace_topics` | function | Replace all Topic associations in one transaction. |
| `active_paths` | function | Return the most relevant active Learning Paths for the Dashboard. |

### backend/app/services/onboarding_service.py

Purpose: Onboarding state and quick-setup services.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `get_onboarding` | function | Return the onboarding state for one learner. |
| `update_onboarding` | function | Apply a partial onboarding update. |
| `complete_onboarding` | function | Complete onboarding and optionally create starter learning data. |
| `skip_onboarding` | function | Mark onboarding complete without creating starter data. |

### backend/app/services/ownership.py

Purpose: Ownership checks for private learner records.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `owned_topic` | function | Return a Topic owned by the learner or raise 404. |
| `owned_path` | function | Return a Learning Path owned by the learner or raise 404. |
| `owned_resource` | function | Return a Resource owned by the learner or raise 404. |
| `owned_session` | function | Return a Learning Session owned by the learner or raise 404. |
| `owned_task` | function | Return a Learning Task owned by the learner or raise 404. |
| `owned_project` | function | Return a Project owned by the learner or raise 404. |
| `owned_topics` | function | Return owned Topics in request order. |

### backend/app/services/pagination.py

Purpose: Pagination helpers for list endpoints.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `clean_page` | function | Return a safe page number, page size and offset. |
| `build_page_meta` | function | Build pagination metadata for one result page. |

### backend/app/services/progress_service.py

Purpose: Progress calculation for Topics and derived Learning Path progress.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `calculate_percent` | function | Return a transparent Topic progress percentage. |
| `recompute_topic_progress` | function | Recalculate and persist progress for one Topic. |
| `get_topic_progress` | function | Return progress for one Topic, creating a zero record when needed. |
| `get_topic_progress_out` | function | Return progress for one Topic in API form. |
| `progress_map` | function | Return Topic progress percentages in one query. |
| `path_progress_percent` | function | Return derived progress for one Learning Path. |
| `learning_path_progress` | function | Return full derived progress for one Learning Path. |
| `progress_overview` | function | Return all active Topic progress records for the learner. |

### backend/app/services/project_service.py

Purpose: Project management services.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `_topics_for_projects` | function | Return Topic references grouped by Project identifier. |
| `_project_out` | function | Convert a Project to API form. |
| `_name_exists` | function | Return True when the learner already has a Project with the name. |
| `create_project` | function | Create one Project and its Topic associations atomically. |
| `list_projects` | function | Return one filtered page of Projects. |
| `get_project` | function | Return one Project with its Topic references. |
| `update_project` | function | Apply a partial update to one Project. |
| `delete_project` | function | Delete one Project and its associations. Topics remain. |
| `add_topic` | function | Add one Topic to a Project. A repeat call has no side effect. |
| `remove_topic` | function | Remove one Topic association from a Project. |
| `replace_topics` | function | Replace all Topic associations for a Project. |
| `active_projects` | function | Return active Projects for the Dashboard. |

### backend/app/services/resource_service.py

Purpose: Resource management and contextual association services.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `_topic_ids_for_resources` | function | Return Topic identifiers grouped by Resource identifier. |
| `_serialize_resource` | function | Convert a Resource to API form. |
| `_resource_topic_ids` | function | Return Topic identifiers for one Resource. |
| `create_resource` | function | Create a Resource and its required Topic associations atomically. |
| `list_resources` | function | Return one filtered page of Resources. |
| `get_resource` | function | Return one Resource with its Topic references. |
| `update_resource` | function | Apply a partial update to one Resource. |
| `archive_resource` | function | Archive one Resource without deleting historical references. |
| `list_topics_for_resource` | function | Return Topic references for one Resource. |
| `add_topic` | function | Add one Topic association. A repeat call has no side effect. |
| `remove_topic` | function | Remove one Topic association while keeping at least one Topic. |
| `replace_topics` | function | Replace all Topic associations for a Resource. |

### backend/app/services/session_service.py

Purpose: Learning Session and continuity services.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `_topic_map` | function | Return Topics by identifier. |
| `_related_counts` | function | Return Resource and Task counts for many Sessions. |
| `_serialize_session` | function | Convert a Session to API form. |
| `get_session_detail` | function | Return one Session with its Topic, Resources and Tasks. |
| `start_session` | function | Start one Learning Session for an owned Topic. |
| `list_sessions` | function | Return one filtered page of Learning Sessions. |
| `update_session` | function | Update notes or summary for one Session. |
| `complete_session` | function | Complete one Session and record its learning context. |
| `latest_completed_session` | function | Return the latest completed Session, optionally for one Topic. |
| `recent_completed_sessions` | function | Return recent completed Sessions for dashboard and AI context. |
| `sessions_for_topic` | function | Return recent Sessions for one Topic. |

### backend/app/services/task_service.py

Purpose: Learning Task management and completion services.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `_task_out` | function | Convert a Task to API form. |
| `_topic_names` | function | Return Topic names for many identifiers. |
| `create_task` | function | Create one Learning Task for an owned Topic. |
| `get_task` | function | Return one Learning Task. |
| `list_tasks` | function | Return one filtered page of Learning Tasks. |
| `update_task` | function | Apply a partial update to one Learning Task. |
| `complete_task` | function | Complete one Learning Task and update related progress once. |
| `archive_task` | function | Archive one Learning Task. The operation is idempotent. |
| `pending_tasks` | function | Return pending and in-progress Tasks ordered for action. |
| `tasks_for_topic` | function | Return Tasks for one Topic. |
| `overdue_count` | function | Return the number of overdue incomplete Tasks. |
| `count_tasks` | function | Return a count of non-archived Tasks. |
| `latest_completed_task` | function | Return the latest completed Task, optionally for one Topic. |
| `normalize_due` | function | Return a due datetime in UTC. |

### backend/app/services/time_utils.py

Purpose: Timezone and duration helpers for learning continuity.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `ensure_utc` | function | Return a timezone-aware UTC datetime or None. |
| `get_zone` | function | Return a ZoneInfo for the name, with UTC as the safe fallback. |
| `local_now` | function | Return the current time in the learner's timezone. |
| `local_today` | function | Return the current calendar date in the learner's timezone. |
| `day_bounds` | function | Return the UTC start and end for one local calendar day. |
| `local_date` | function | Convert a datetime to the learner's local calendar date. |
| `duration_minutes` | function | Return a non-negative whole-minute duration. |
| `parse_day` | function | Parse an ISO date string and raise a clear 422 error on failure. |
| `min_datetime` | function | Return the earliest non-null datetime. |
| `max_datetime` | function | Return the latest non-null datetime. |

### backend/app/services/topic_service.py

Purpose: Topic hierarchy and organization services.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `_counts_for_topics` | function | Return child, Resource, Session and Task counts for many Topics. |
| `_last_learned_map` | function | Return the latest completed Session time for many Topics. |
| `serialize_topics` | function | Convert Topics to API form with counts and progress. |
| `_sibling_name_exists` | function | Return True when a sibling Topic already uses the name. |
| `_assert_no_cycle` | function | Reject a parent change that creates a cycle. |
| `create_topic` | function | Create one Topic and return its API representation. |
| `list_topics` | function | Return one filtered page of Topics. |
| `get_topic_detail` | function | Return one Topic with context. |
| `list_children` | function | Return the direct child Topics of one Topic. |
| `topic_tree` | function | Return the full Topic hierarchy as nested objects. |
| `update_topic` | function | Apply a partial update to one Topic. |
| `root_topic_ids` | function | Return all Topic identifiers for one learner. |
| `latest_activity_for_topic` | function | Return the latest completed Session end time for one Topic. |
| `ensure_topic_updated_at` | function | Normalize a Topic timestamp. Reserved for future callers. |

## 5. Frontend source reference

The web client uses strict TypeScript. It uses React 19, React Router 7,
TanStack Query and Tailwind CSS 4.

### frontend/src/main.tsx

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `queryClient` | constant | Create the Query Client. Set retry and stale-time rules. |

### frontend/src/App.tsx

Purpose: Define browser routes, authentication gates and error views.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `AppLoading` | component | Show a small loading view while the session loads. |
| `BootError` | component | Show a startup error with a retry button. |
| `PublicOnly` | component | Send a signed-in learner away from the auth page. |
| `RequireUser` | component | Require a session. Send a guest to `/login`. |
| `RequireCompletedUser` | component | Require a session and completed onboarding. Show the app shell. |
| `ScrollToTop` | component | Move the scroll position to the top after a route change. |
| `NotFoundPage` | component | Show the not-found view with safe links. |
| `App` | component | Mount the router, the auth provider and all routes. |

### frontend/src/contexts/auth.ts

Purpose: Define the auth context and the `useAuth` hook.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `AuthValue` | interface | Describe the signed-in learner and auth actions. |
| `AuthContext` | context | Hold the auth value for descendant components. |
| `useAuth` | hook | Return the auth value. Fail when no provider exists. |

### frontend/src/contexts/AuthContext.tsx

Purpose: Load the current learner from `/auth/me` and provide it to the app.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `AuthProvider` | component | Query `/auth/me`, cache the learner and expose refresh. |

### frontend/src/lib/api.ts

Purpose: Send typed HTTP requests with cookies, CSRF and idempotency.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `ApiError` | class | Hold the HTTP status, error code, message, details and request id. |
| `ApiError.constructor` | method | Copy the error fields and set the error name. |
| `readCookie` | function | Read and decode one browser cookie value. |
| `refreshCsrf` | function | Fetch a new CSRF token and share one in-flight request. |
| `ensureCsrf` | function | Return the CSRF cookie value or fetch it when missing. |
| `request<T>` | function | Send one request. Add the CSRF header. Retry one CSRF failure. |
| `queryString` | function | Encode defined query parameters. Omit empty values. |
| `newIdempotencyKey` | function | Create a UUID key, with a fallback for old browsers. |
| `api` | object | Group all endpoint wrappers by domain. |

The `api` object has these groups:

| Group | Main methods |
| --- | --- |
| `auth` | `me`, `csrf`, `register`, `login`, `logout`, `requestReset`, `confirmReset` |
| `users` | `update` |
| `onboarding` | `get`, `update`, `complete`, `skip` |
| `topics` | `list`, `tree`, `get`, `create`, `update`, `children`, `resources`, `sessions`, `tasks`, `progress` |
| `paths` | `list`, `get`, `create`, `update`, `remove`, `addTopic`, `replaceTopics`, `removeTopic`, `progress` |
| `resources` | `list`, `get`, `create`, `update`, `remove`, `replaceTopics` |
| `sessions` | `list`, `get`, `start`, `complete` |
| `tasks` | `list`, `create`, `update`, `complete`, `remove` |
| `projects` | `list`, `get`, `create`, `update`, `remove`, `addTopic`, `replaceTopics`, `removeTopic` |
| `progress` | `overview` |
| `gamification` | `summary`, `xp`, `achievements`, `streak` |
| `dashboard` | `get`, `summary`, `activity`, `statistics`, `previousDay`, `lastLearned`, `resume`, `history`, `historyDetail`, `continuation` |
| `ai` | `ask` |

### frontend/src/lib/types.ts

Purpose: Define TypeScript types that match the API response models.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `ISODate` | type alias | Name an ISO-8601 date string. |
| `Pagination`, `Paginated<T>` | interface | Describe page metadata and a page of records. |
| `User` | interface | Describe the learner profile. |
| `OnboardingState` | interface | Describe onboarding state and suggestions. |
| `TopicRef`, `Topic`, `TopicNode` | interface | Describe a Topic link, a Topic and a tree node. |
| `LearningPath`, `LearningPathDetail` | interface | Describe a Learning Path and its Topic detail. |
| `Resource`, `ResourceDetail` | interface | Describe a Resource and its detail view. |
| `LearningTask`, `LearningSession`, `SessionDetail` | interface | Describe Tasks, Sessions and Session detail. |
| `SessionResourceRef`, `SessionTaskRef` | interface | Describe Session context links. |
| `Project` | interface | Describe a Project and linked Topics. |
| `TopicProgress`, `ProgressOverview` | interface | Describe Topic progress and all active progress. |
| `PathProgress`, `PathTopicProgress` | interface | Describe derived Learning Path progress. |
| `LastLearnedTopic`, `PreviousDay` | interface | Describe continuity results. |
| `DailyActivity`, `TopTopic`, `Statistics` | interface | Describe chart and statistics data. |
| `DashboardSummary`, `Activity`, `Dashboard` | interface | Describe Dashboard payloads. |
| `Achievement`, `Streak`, `XpRecord`, `Gamification` | interface | Describe motivation payloads. |
| `Resume`, `Continuation` | interface | Describe resume context and next-step options. |
| `AiResponse`, `AiMode` | interface, type | Describe Mentor responses and accepted modes. |
| `ApiErrorBody` | interface | Describe the standard API error body. |

### frontend/src/lib/utils.ts

Purpose: Format dates, durations and labels. Read API errors and CSS classes.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `cn` | function | Join class names and resolve Tailwind conflicts. |
| `formatDate` | function | Format a calendar date in the selected timezone. |
| `formatDateTime` | function | Format a date and time in the selected timezone. |
| `formatClock` | function | Format a time for a timer. |
| `formatLongDay` | function | Format a full day label. |
| `formatDayLabel` | function | Format a short chart axis day label. |
| `relativeTime` | function | Return a short past-time phrase. |
| `formatMinutes` | function | Return minutes as a readable duration. |
| `timezoneLabel` | function | Return a readable timezone name. |
| `localTimezone` | function | Return the browser timezone. |
| `timezoneOptions` | function | Return the supported timezone list. |
| `errorMessage` | function | Return a safe message from an unknown error. |
| `fieldError` | function | Return the first validation message for one field. |
| `initials` | function | Return one or two initials for a name. |
| `humanize` | function | Convert a snake_case value to words. |
| `pluralize` | function | Select a singular or plural word for a count. |
| `percent` | function | Clamp a percent value to 0 through 100. |
| `todayInputValue` | function | Return today as an input date value. |
| `toDateTimeInput` | function | Convert an ISO value for a datetime input. |
| `dueLabel` | function | Return a due-date label with urgency state. |
| `RESOURCE_TYPE_LABELS` | constant | Map Resource type values to labels. |
| `EXPERIENCE_LABELS` | constant | Map experience values to labels. |

### frontend/src/components/ui.tsx

Purpose: Hold small accessible interface primitives and design classes.

The file also holds `BUTTON_VARIANTS`, `BUTTON_SIZES`, `FIELD_BASE`,
`BADGE_TONES` and `MODAL_WIDTHS`. These constants map variants to classes.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `buttonClass` | function | Build the class list for a button variant and size. |
| `Button` | component | Render a button with loading, variant and size state. |
| `ButtonLink` | component | Render a router link with button classes. |
| `IconButton` | component | Render a square icon-only button with an accessible label. |
| `Input` | component | Render a styled text input. |
| `Textarea` | component | Render a styled multiline input. |
| `Select` | component | Render a styled native select. |
| `Field` | component | Render a label, hint, error and control group. |
| `Badge` | component | Render a small tone-colored label. |
| `StatusDot` | component | Render a small tone-colored dot. |
| `ProgressBar` | component | Render an accessible progress bar. |
| `Spinner` | component | Render a small wait indicator. |
| `Skeleton` | component | Render a loading placeholder. |
| `EmptyState` | component | Render an icon, title, explanation and action. |
| `Segmented` | component | Render a single-choice segmented control. |
| `Modal` | component | Render a focus-managed Radix dialog with optional footer. |
| `ConfirmDialog` | component | Render a confirmation dialog for a destructive action. |
| `InlineCheck` | component | Render a small done/not-done mark. |

### frontend/src/components/AppShell.tsx

Purpose: Render the application sidebar, mobile header and page headings.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `NAV_GROUPS` | constant | Define the navigation groups and routes. |
| `AtlasMark` | component | Render the Atlas line mark. |
| `NavItems` | component | Render the navigation links and active state. |
| `SidebarFooter` | component | Render the learner identity and sign-out action. |
| `Sidebar` | component | Render the desktop sidebar and mobile sheet content. |
| `AppShell` | component | Render the responsive shell around an outlet. |
| `PageHeader` | component | Render the page title, description and actions. |
| `SectionHeading` | component | Render a small section title with an optional aside. |

### frontend/src/components/PathFormModal.tsx

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `PathFormModal` | component | Create or edit a Learning Path and its Topic links. |

### frontend/src/components/ProjectFormModal.tsx

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `ProjectFormModal` | component | Create or edit a Project and its Topic links. |

### frontend/src/components/TopicSelect.tsx

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `TopicMultiSelect` | component | Search and toggle a list of Topics. |
| `toggle` | function | Add or remove one Topic identifier from the selection. |

### frontend/src/pages/AuthPage.tsx

Purpose: Show the sign-in, registration and password reset forms.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `loginSchema`, `registerSchema` | schema | Validate login and registration fields with Zod. |
| `BrandStory` | component | Show the left-side product message. |
| `LoginForm` | component | Submit credentials and start a session. |
| `RegisterForm` | component | Create an account and start a session. |
| `ResetForm` | component | Request and confirm a password reset. |
| `AuthPage` | component | Render the auth layout and switch between modes. |

### frontend/src/pages/OnboardingPage.tsx

Purpose: Guide first-use setup for pace, experience and starter Topics.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `GOAL_OPTIONS`, `EXPERIENCE_OPTIONS`, `STEP_TITLES` | constant | Define onboarding choices and step titles. |
| `StepRail` | component | Show progress across the onboarding steps. |
| `addTopic` | handler | Validate and append one starter Topic. |
| `next` | handler | Validate the current step and advance or complete. |
| `OnboardingPage` | component | Render the onboarding flow and save each step. |

### frontend/src/pages/DashboardPage.tsx

Purpose: Show continuity, today view, statistics, activity, paths and tasks.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `activityIcon` | function | Select the icon for one activity type. |
| `DashboardSkeleton` | component | Show loading placeholders for the Dashboard. |
| `ContinuePanel` | component | Show the resume or continuation action. |
| `TodayPanel` | component | Show today's goal, streak and counts. |
| `StatStrip` | component | Show compact topic, path and task counts. |
| `PathsPanel` | component | Show active Learning Paths with progress. |
| `TaskRow` | component | Show one pending Task with a completion action. |
| `TasksPanel` | component | Show the pending Task list. |
| `ActivityPanel` | component | Show recent activity entries. |
| `ActivityChart` | component | Show the 14-day activity chart. |
| `Achievements` | component | Show recent Achievement progress. |
| `DashboardPage` | component | Load and compose the Dashboard. |

### frontend/src/pages/TopicsPage.tsx

Purpose: Show the Topic tree, Topic detail and Topic edit flows.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `filterTree` | function | Filter Topic nodes by name and keep matching parents. |
| `findNode` | function | Find one node by identifier. |
| `flattenTree` | function | Flatten nodes with a depth value. |
| `descendantIds` | function | Return identifiers of all descendants of a node. |
| `TreeRow` | component | Render one Topic row with expand and select actions. |
| `TopicTree` | component | Render the searchable Topic tree panel. |
| `render` | function | Recursively render Topic nodes. |
| `TopicFormModal` | component | Create or edit a Topic and its parent. |
| `TaskFormModal` | component | Create or edit a Task for a Topic. |
| `TopicDetail` | component | Show Topic facts, progress, Resources and Tasks. |
| `TopicsPage` | component | Read routes, render the tree and selected Topic, and manage modal state. |

### frontend/src/pages/TasksPage.tsx

Purpose: Show and manage all Learning Tasks.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `TaskFormModal` | component | Create or edit one Task with Topic and due date. |
| `TaskItem` | component | Show one Task with complete and archive actions. |
| `TasksPage` | component | Filter, list and create Tasks. |

### frontend/src/pages/ResourcesPage.tsx

Purpose: Show and manage all Resources.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `typeIcon` | function | Select the icon for one Resource type. |
| `ResourceFormModal` | component | Create or edit a Resource and its Topic links. |
| `openEdit` | function | Load Resource detail before opening the edit modal. |
| `ResourcesPage` | component | Filter, list, archive and restore Resources. |

### frontend/src/pages/SessionsPage.tsx

Purpose: Show, start and complete Learning Sessions.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `useElapsed` | hook | Return elapsed seconds for an active Session. |
| `StartSessionModal` | component | Choose a Topic and start a Session. |
| `ActiveSessionCard` | component | Show an active Session and a complete action. |
| `SessionRow` | component | Show one Session in a list. |
| `CheckRow` | component | Show one selectable Resource or Task for completion. |
| `CompletionPanel` | component | Record notes, Resources and Tasks for completion. |
| `toggle` | function | Toggle one identifier inside a selection. |
| `CompletedDetail` | component | Show the completed Session context. |
| `SessionsPage` | component | Filter, list and start Sessions. |
| `SessionCompletePage` | component | Show one Session and its completion or detail view. |

### frontend/src/pages/PathsPage.tsx

Purpose: Show and manage Learning Paths.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `PathCard` | component | Show one Path with its status and derived progress. |
| `PathsPage` | component | Filter, list, create and delete Learning Paths. |

### frontend/src/pages/PathDetailPage.tsx

Purpose: Show one Learning Path and manage its Topic links.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `AddTopicsModal` | component | Add owned Topics to the Learning Path. |
| `available` | value | Filter out Topics already linked to the Path. |
| `PathDetailPage` | component | Load and show Path detail, progress and actions. |

### frontend/src/pages/ProjectsPage.tsx

Purpose: Show and manage Projects.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `ProjectCard` | component | Show one Project and its status. |
| `ProjectsPage` | component | Filter, list and create Projects. |

### frontend/src/pages/ProjectDetailPage.tsx

Purpose: Show one Project and manage its Topic links.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `STATUS_TONES` | constant | Map Project status to Badge tones. |
| `ManageTopicsModal` | component | Replace the linked Topics for one Project. |
| `ProjectDetailPage` | component | Load and show Project detail, Topics and actions. |

### frontend/src/pages/MentorPage.tsx

Purpose: Provide the advisory AI Mentor interface.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `MODES` | constant | Define each Mentor lens and its request rule. |
| `paragraphs` | function | Split a response into paragraphs. |
| `AnswerCard` | component | Show one answer, its source, context and copy action. |
| `copy` | handler | Copy the answer text to the clipboard. |
| `submit` | handler | Validate the question and send the request. |
| `MentorPage` | component | Manage lens choice, context and this-session answers. |

### frontend/src/pages/SettingsPage.tsx

Purpose: Edit the learner profile and show progress and account safety.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `settingsSchema` | schema | Validate profile fields with Zod. |
| `EXPERIENCE_NOTES` | constant | Explain each experience choice. |
| `ProgressSummary` | component | Show level, XP, streak and next-level progress. |
| `AchievementsPanel` | component | Show Achievement definitions and earned state. |
| `XpPanel` | component | Show recent XP records. |
| `SettingsPage` | component | Save settings, show summary and sign out. |

## 6. Migrations, tests and project files

### backend/migrations/env.py

Purpose: Connect Alembic to the application settings and model metadata.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `run_migrations_offline` | function | Emit migration SQL without a live database. |
| `run_migrations_online` | function | Apply migrations through the configured engine. |

### backend/migrations/versions/0b57a2560429_initial_atlas_schema.py

Purpose: Define the baseline Atlas schema migration.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `upgrade` | function | Create all Atlas tables, keys and indexes. |
| `downgrade` | function | Remove the Atlas tables in reverse order. |

### tests/conftest.py

Purpose: Build the test application, client and data helpers.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `clean_database` | fixture | Create a clean temporary test database for one test. |
| `client` | fixture | Return a `TestClient` with overridden settings and database. |
| `db_session` | fixture | Return one direct database session for assertions. |
| `register` | helper | Register one learner and complete login. |
| `csrf_headers` | helper | Return the CSRF header for a test client. |
| `complete_onboarding` | helper | Complete onboarding for a test learner. |
| `create_topic` | helper | Create one Topic through the API. |
| `create_task` | helper | Create one Task through the API. |
| `start_session` | helper | Start one Session through the API. |
| `complete_session` | helper | Complete one Session through the API. |
| `create_resource` | helper | Create one Resource with Topic links. |
| `api_error` | helper | Return the error object from a response. |
| `cleanup_database_file` | helper | Remove the temporary database file. |
| `pytest_sessionfinish` | hook | Remove the temporary database after the test run. |

### tests/test_auth_and_profile.py

Purpose: Test authentication, CSRF, profile and error shape.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `test_protected_route_requires_authentication` | test | Reject a request without a session. |
| `test_csrf_cookie_and_header_are_required` | test | Reject a write without a matching CSRF header. |
| `test_register_login_logout_and_profile_update` | test | Prove the main account flow and profile save. |
| `test_password_reset_is_single_use` | test | Prove a reset token works one time. |
| `test_origin_and_validation_errors_are_stable` | test | Prove the origin check and error shape. |

### tests/test_workflows.py

Purpose: Test the main learner workflows end to end.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `test_workflow_a_learning_organization` | test | Build Topics, Resources, Tasks and a Path. |
| `test_workflow_b_learning_continuity` | test | Start and complete Sessions and check continuity. |
| `test_workflow_c_progress_tasks_sessions_and_path` | test | Check progress, Task completion and derived Path progress. |

### tests/test_isolation_and_rules.py

Purpose: Test privacy, idempotency and lifecycle rules.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `test_workflow_d_data_isolation` | test | Prove that two learners cannot see or change each other's data. |
| `test_idempotent_session_completion_and_retry_conflict` | test | Prove replay, no double XP and conflict on body change. |
| `test_task_completion_is_effectively_idempotent` | test | Prove a repeated Task completion is safe. |
| `test_resource_topic_rules_and_archive_preserve_history` | test | Prove Resource Topic rules and archive history. |

### tests/test_timezone_and_continuity.py

Purpose: Test local time boundaries and continuity rules.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `_utc` | helper | Build a UTC datetime from an ISO string. |
| `test_previous_day_uses_local_calendar_day` | test | Prove the previous day uses the learner timezone. |
| `test_dashboard_last_learned_qualification` | test | Prove only meaningful activity sets the last learned Topic. |

### tests/test_ai.py

Purpose: Test AI advice, provider handling and read-only behavior.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `_authoritative_counts` | helper | Return record counts to compare before and after AI calls. |
| `test_workflow_e_ai_advisory_and_read_only` | test | Prove that Mentor calls change no records. |
| `test_ai_provider_success_and_failure` | test | Prove provider success, failure and degraded fallback. |
| `test_ai_rejects_foreign_context` | test | Prove that a foreign Topic identifier is rejected. |

### Configuration and support files

| File | Purpose |
| --- | --- |
| `.env.example` | Document all backend, database, AI and container variables. |
| `compose.yaml` | Run PostgreSQL 17 with a health check and a named volume. |
| `pytest.ini` | Set the test path, Python path and warning filter. |
| `backend/requirements.txt` | Pin backend runtime and test dependencies. |
| `backend/alembic.ini` | Point Alembic to `backend/migrations`. |
| `frontend/package.json` | Define scripts and pin web dependencies. |
| `frontend/vite.config.ts` | Add React and Tailwind plugins. Proxy `/api` to port 8000. |
| `frontend/eslint.config.js` | Enable React Hooks and Fast Refresh lint rules. |
| `frontend/tsconfig.json`, `tsconfig.app.json`, `tsconfig.node.json` | Enable strict TypeScript for the app and tools. |
| `frontend/index.html` | Set the page language, description, theme color and title. |
| `frontend/src/index.css` | Import Tailwind and define the dark-first design tokens. |
| `frontend/public/favicon.svg` | Show the Atlas mark in the browser tab. |
| `README.md` | Give the quick start and document links. |
| `docs/Atlas_Setup_and_Runbook.md` | Give setup, operation and troubleshooting steps. |
| `docs/Atlas_Test_Plan.md` | Define automated and manual test coverage. |
| `docs/Atlas_*_v1.0.md` | Hold the approved product, domain, API, UI and plan documents. |

## 7. Data dictionary

Each table maps to one class in `backend/app/db/models.py`.

| Table | Model | Key rule |
| --- | --- | --- |
| `users` | `User` | Unique normalized email. Holds profile, goal and onboarding state. |
| `auth_sessions` | `AuthSession` | Stores the token digest, expiry and revoke time. |
| `password_reset_tokens` | `PasswordResetToken` | Stores the token digest and one-time use time. |
| `topics` | `Topic` | Owns a topic hierarchy. A parent must be an owned Topic. |
| `learning_paths` | `LearningPath` | Named group of Topics. Unique name per learner. |
| `learning_path_topics` | `LearningPathTopic` | Links a Path and a Topic. |
| `resources` | `Resource` | Holds type, location and archive time. |
| `topic_resources` | `TopicResource` | Links a Resource and a Topic. |
| `learning_sessions` | `LearningSession` | Holds Topic, times, duration, notes and status. |
| `session_resources` | `SessionResource` | Links a Session to a used Resource. |
| `session_tasks` | `SessionTask` | Links a Session to a Task. |
| `tasks` | `Task` | Holds Topic, status, priority, due time and archive time. |
| `projects` | `Project` | Holds status and Topic links. Unique name per learner. |
| `project_topics` | `ProjectTopic` | Links a Project and a Topic. |
| `topic_progress` | `TopicProgress` | Stores percent and counts for one learner and Topic. |
| `xp_records` | `XpRecord` | Stores one unique XP award for one source record. |
| `streaks` | `Streak` | Stores current, longest and last activity dates. |
| `achievements` | `Achievement` | Stores the code, metric, threshold and XP reward. |
| `user_achievements` | `UserAchievement` | Stores the earned time for one learner and Achievement. |
| `idempotency_keys` | `IdempotencyKey` | Stores the operation, key, request hash and result. |

## 8. API endpoint index

All routes use the prefix `/api/v1`. Unless noted, a route needs a valid
session.

| Area | Prefix | Main routes |
| --- | --- | --- |
| Health | `/health` | `GET /health` |
| Auth | `/auth` | `GET /csrf`, `POST /register`, `POST /login`, `POST /logout`, `GET /me`, `POST /password-reset/request`, `POST /password-reset/confirm`, `GET /session` |
| Users | `/users` | `GET /me`, `PATCH /me` |
| Onboarding | `/onboarding` | `GET`, `PATCH`, `POST /complete`, `POST /skip` |
| Topics | `/topics` | `GET`, `GET /tree`, `POST`, `GET /{id}`, `PATCH /{id}`, `GET /{id}/children`, `GET /{id}/resources`, `GET /{id}/sessions`, `GET /{id}/tasks` |
| Learning Paths | `/learning-paths` | `GET`, `POST`, `GET /{id}`, `PATCH /{id}`, `DELETE /{id}`, `GET /{id}/topics`, `POST /{id}/topics`, `PUT /{id}/topics`, `DELETE /{id}/topics/{topic_id}` |
| Resources | `/resources` | `GET`, `POST`, `GET /{id}`, `PATCH /{id}`, `DELETE /{id}`, `GET /{id}/topics`, `POST /{id}/topics`, `PUT /{id}/topics`, `DELETE /{id}/topics/{topic_id}` |
| Sessions | `/sessions` | `GET`, `POST`, `GET /{id}`, `PATCH /{id}`, `POST /{id}/complete` |
| Tasks | `/tasks` | `GET`, `POST`, `GET /{id}`, `PATCH /{id}`, `DELETE /{id}`, `POST /{id}/complete` |
| Projects | `/projects` | `GET`, `POST`, `GET /{id}`, `PATCH /{id}`, `DELETE /{id}`, `POST /{id}/topics`, `PUT /{id}/topics`, `DELETE /{id}/topics/{topic_id}` |
| Progress | `/progress` | `GET`, `GET /topics/{id}`, `GET /learning-paths/{id}` |
| Gamification | `/gamification` | `GET`, `GET /xp`, `GET /achievements`, `GET /streak` |
| Dashboard | `/dashboard` | `GET`, `GET /summary`, `GET /recent-activity`, `GET /statistics`, `GET /previous-day`, `GET /last-learned-topic`, `POST /resume`, `GET /learning-history`, `GET /learning-history/{id}`, `GET /continuation` |
| AI Mentor | `/ai` | `POST /greeting`, `POST /recap`, `POST /explanations`, `POST /recommendations/next-steps`, `POST /recommendations/resources`, `POST /recommendations/revision`, `POST /relationships`, `POST /organization/suggestions` |

## 9. Glossary

| Term | Meaning |
| --- | --- |
| Archive | Mark a Resource or Task as read-only and remove it from active lists. |
| Continuation | An advisory next-step option based on saved context. |
| CSRF token | A random value in a cookie and a matching request header. |
| Double-submit cookie | A CSRF method that compares a cookie with a header. |
| Idempotency key | A client value that identifies one logical write request. |
| Last Learned Topic | The Topic with the latest meaningful completed activity. |
| Ownership check | A lookup that limits a record to its learner. |
| Previous-Day Snapshot | A summary of the learner's local calendar day before today. |
| Replay | A repeated idempotent request that returns the stored response. |
| Streak | The count of consecutive local days with meaningful activity. |
| Topic progress | A stored percent from completed Tasks and Sessions. |
| Local fallback | A deterministic Mentor answer used without a provider. |
