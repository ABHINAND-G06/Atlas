# Atlas

Atlas is an AI-assisted learning manager. It keeps your Topics, Resources,
Learning Sessions, Learning Tasks, Projects and Learning Paths in one calm
workspace. It remembers where you stopped and helps you decide the next step.
The AI Mentor is advisory only. It never changes your saved learning data.

## What Atlas does

- Organizes learning in a Topic tree with optional parent Topics.
- Keeps Resources, Sessions and Tasks attached to Topics.
- Groups Topics into Learning Paths and Projects.
- Calculates Topic progress from completed Tasks and Sessions.
- Records XP, daily streaks and Achievements.
- Shows a Dashboard with continuity, recent activity and statistics.
- Offers an optional AI Mentor with a local fallback.

## Stack

| Layer | Technology |
| --- | --- |
| API | FastAPI, SQLAlchemy 2, Alembic, Pydantic 2 |
| Data | PostgreSQL 17 in production, SQLite for tests |
| Web | React 19, TypeScript, Vite, Tailwind CSS 4 |
| Client state | TanStack Query, React Router, React Hook Form, Zod |
| Tests | pytest, Vitest tooling, ESLint, TypeScript build |

## Repository map

```text
backend/app/        FastAPI application, services, schema and ORM models
backend/migrations/ Alembic environment and baseline migration
frontend/src/       React application, pages, components and API client
tests/              Backend test suite
docs/               Approved product, design and delivery documents
manual.md           Source and operation manual
```

## Quick start

These steps use the project virtual environment. Do not install Python
packages globally.

1. Create the backend virtual environment.

   ```powershell
   cd D:\HTML\Atlas\backend
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env` at the repository root. Set
   `POSTGRES_PASSWORD` and `DATABASE_URL`.
3. Start PostgreSQL with Docker, or use the SQLite fallback.

   ```powershell
   cd D:\HTML\Atlas
   docker compose up -d db
   ```

4. Apply the database migration.

   ```powershell
   cd backend
   .\.venv\Scripts\python.exe -m alembic upgrade head
   ```

5. Start the API.

   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
   ```

6. Start the web client in a second terminal.

   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

7. Open `http://localhost:5173`. The API documentation is at
   `http://localhost:8000/docs`.

You must complete some steps yourself:

- Install and start Docker Desktop, or install PostgreSQL 17.
- Set a database password and the matching `DATABASE_URL`.
- Set `AI_API_KEY` only if you want a hosted AI model. Atlas works without it.

See [docs/Atlas_Setup_and_Runbook.md](docs/Atlas_Setup_and_Runbook.md) for
the full procedure and troubleshooting.

## Verify the project

```powershell
# Backend tests, from the repository root
backend\.venv\Scripts\python.exe -m pytest -q

# Frontend checks
cd frontend
npm run lint
npm run build
```

## Documentation

- [docs/Atlas_PRD_v1.0.md](docs/Atlas_PRD_v1.0.md) - product requirements
- [docs/Atlas_DDD_v1.0.md](docs/Atlas_DDD_v1.0.md) - domain and data design
- [docs/Atlas_API_Design_v1.0.md](docs/Atlas_API_Design_v1.0.md) - API contract
- [docs/Atlas_UI_UX_Specification_v1.0.md](docs/Atlas_UI_UX_Specification_v1.0.md) - interface direction
- [docs/Atlas_Test_Plan.md](docs/Atlas_Test_Plan.md) - test plan
- [manual.md](manual.md) - file, class and function manual

## Status

The MVP is complete and uncommitted. PostgreSQL is the target database.
SQLite is the local fallback and the test database.
