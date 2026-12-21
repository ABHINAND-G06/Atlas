# Atlas Test Plan

This plan defines how to verify the Atlas MVP. It covers backend behavior,
frontend quality gates and manual acceptance.

## 1. Objectives

- Prove the approved API contract and domain rules.
- Prove that one learner cannot read or change another learner's data.
- Prove that retries do not duplicate progress, XP or records.
- Prove that the web client builds, lints and handles its main journeys.
- Record the steps that a user must complete, such as PostgreSQL and API keys.

## 2. Scope

In scope:

- Authentication, CSRF, session cookies, password reset and rate limits.
- Topics, Resources, Sessions, Tasks, Projects, Learning Paths and Progress.
- Dashboard continuity, timezone boundaries, XP, streaks and Achievements.
- AI Mentor advice, provider failure and local fallback.
- Frontend type safety, lint rules, production build and manual UI flows.

Out of scope:

- Load and stress limits beyond the fixed-window rate limiter.
- Multi-region deployment and disaster recovery.
- Native mobile applications.
- A hosted AI model quality benchmark.

## 3. Test environment

| Item | Value |
| --- | --- |
| Backend | Python 3.14 virtual environment at `backend/.venv` |
| Database under test | SQLite temporary database |
| Target database | PostgreSQL 17 through `compose.yaml` |
| Web client | Node.js 26, Vite development server |
| API base | `http://localhost:8000/api/v1` |
| Web base | `http://localhost:5173` |

The automated suite uses SQLite because Docker is not available on every
developer machine. Run the same suite against PostgreSQL before a release.
Set `DATABASE_URL` to a disposable PostgreSQL database for that run.

## 4. Automated backend tests

Run the suite from the repository root:

```powershell
backend\.venv\Scripts\python.exe -m pytest -q
```

Current result: `17 passed`.

| Test file | Coverage |
| --- | --- |
| `tests/test_auth_and_profile.py` | Protected routes, CSRF, register, login, logout, profile, single-use reset, error shape |
| `tests/test_workflows.py` | Workflow A organization, Workflow B continuity, Workflow C progress and paths |
| `tests/test_isolation_and_rules.py` | Workflow D isolation, idempotent Session completion, retry conflict, Task completion, Resource archive |
| `tests/test_timezone_and_continuity.py` | Local calendar day, previous-day view, last learned qualification |
| `tests/test_ai.py` | Workflow E advisory behavior, provider success and failure, foreign context rejection |

### Required backend cases

1. A request without a session returns `401` in the standard error shape.
2. A write request without the CSRF header returns `403`.
3. A duplicate email returns a stable validation error.
4. A password reset token works one time.
5. A learner cannot read or change another learner's Topic, Path, Resource,
   Session, Task or Project.
6. A repeated Session completion with the same idempotency key returns the
   first response and does not add XP twice.
7. The same idempotency key with a different body returns `409`.
8. Task completion is effectively idempotent without a key.
9. Archived Resources keep their Topic links and learning history.
10. Topic progress uses 70 percent Task completion and 30 percent Session
    engagement. A Topic without Tasks uses Session engagement alone.
11. An empty Learning Path reports `progress_percent: null`.
12. The previous-day view uses the learner timezone, not UTC.
13. The AI Mentor cannot write data and rejects a foreign Topic.
14. A missing AI key or provider failure returns a deterministic fallback.

## 5. Frontend quality gates

Run these commands in `frontend/`:

```powershell
npm run lint
npm run build
```

The build runs `tsc -b` in strict mode and then `vite build`.

Pass criteria:

- ESLint reports no errors and no warnings.
- The TypeScript build reports no errors.
- Vite writes `dist/`.
- The chunk-size warning is acceptable for the MVP.

## 6. Manual acceptance journeys

Use a fresh learner account for each journey. Use a browser with developer
tools open.

### Journey 1: Create an account and finish onboarding

1. Open `http://localhost:5173/login`.
2. Register a new email and a strong password.
3. Set a display name, timezone, daily goal and experience level.
4. Add one starter Topic and one Learning Path.
5. Confirm that the Dashboard opens.

Pass criteria: the session survives a page reload. The onboarding state
shows as complete. A second visit to `/onboarding` still works.

### Journey 2: Organize learning

1. Create a parent Topic and a child Topic.
2. Try to make the parent a child of its own descendant.
3. Create a Resource and link it to the child Topic.
4. Create a Task and set a due date.
5. Create a Project and link both Topics.

Pass criteria: the cycle attempt is rejected. The tree shows the correct
order. Each link appears on the detail page.

### Journey 3: Learn and continue

1. Start a Session on a Topic from the Dashboard.
2. Complete the Session. Add one Resource and one Task during completion.
3. Complete the Task.
4. Open the Dashboard again.

Pass criteria: Topic progress increases. XP appears once. The streak shows
one active day. The next-visit panel names the Topic and a concrete next step.

### Journey 4: Delete and archive

1. Archive a Resource.
2. Delete a Learning Path and a Project.
3. Open the Topic history.

Pass criteria: the Resource leaves the active list but keeps its history.
Deleting a Path or Project keeps every Topic, Resource, Session and Task.

### Journey 5: AI Mentor

1. Open `/mentor` with an empty `AI_API_KEY`.
2. Ask for a next step, a recap and an explanation.
3. Set a valid `AI_API_KEY`, restart the API and ask again.
4. Stop the AI provider or use a bad key.

Pass criteria: the local fallback is labeled. A provider failure is labeled
as degraded. No Mentor answer changes a record, XP value or progress value.

### Journey 6: Responsive and keyboard use

1. Set the browser width to 390 pixels.
2. Open each main page.
3. Use only the Tab key and Enter key to open a dialog and submit a form.
4. Enable reduced motion in the operating system.

Pass criteria: no horizontal scroll. Focus is visible. Dialogs trap focus
and close with Escape. Motion is reduced.

## 7. User-completed setup checks

These steps need a person with local administrator access.

- Install Docker Desktop and start the Docker engine.
- Run `docker compose up -d db`.
- Set `POSTGRES_PASSWORD` in `.env`. Use the same value in `DATABASE_URL`.
- Run `python -m alembic upgrade head` from `backend/`.
- Optional: create an AI provider key and set `AI_API_KEY`.
- Optional: set `COOKIE_SECURE=true` and HTTPS for a production host.

If Docker is not available, set
`DATABASE_URL=sqlite+pysqlite:///./atlas_dev.db` and continue. This fallback
is for local development only.

## 8. Regression rule

For each defect:

1. Add a failing automated test.
2. Fix the defect.
3. Run the full backend suite.
4. Run frontend lint and build.
5. Record the result in the change request.

Do not close a data-integrity defect without a test that proves isolation,
idempotency or history preservation.

## 9. Exit criteria

The MVP is ready when:

- All automated backend tests pass.
- Frontend lint and build pass with no errors.
- All manual journeys pass on SQLite and on PostgreSQL.
- The setup runbook works on a clean machine.
- No critical or high severity defect remains open.
