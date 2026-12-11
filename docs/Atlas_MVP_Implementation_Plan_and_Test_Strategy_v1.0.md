# Atlas --- MVP Implementation Plan and Test Strategy

**Project:** Atlas --- Always know what to learn next.\
**Project Owner:** Abhinand G\
**Document:** MVP Implementation Plan and Test Strategy\
**Version:** 1.0\
**Status:** Approved\
**Date:** 10 December 2026

------------------------------------------------------------------------

## 1. Purpose

This document translates the approved Atlas product requirements and
design decisions into a practical implementation roadmap and test
strategy.

The objective is to build a functional, maintainable personal project
that demonstrates sound software engineering without introducing
unnecessary enterprise-level complexity.

Development will use incremental vertical slices: each feature will be
implemented across the frontend, backend, database and tests before
moving to the next substantial feature.

## 2. Guiding Principles

-   Preserve the approved product principle: **Human-controlled learning
    with AI-assisted guidance.**
-   Prioritize learning continuity and the core learning workflow.
-   Build only what provides clear MVP value.
-   Prefer simple, maintainable solutions over premature abstraction.
-   Keep the application useful without AI.
-   Introduce libraries and infrastructure only when justified.
-   Test important user workflows and business rules rather than
    optimizing for an arbitrary coverage percentage.
-   Treat the approved PRD, SRS, architecture, database, API and UI/UX
    documents as the project baseline.

## 3. MVP Scope and Priorities

### 3.1 Core learning system --- Priority 1

-   Learning Paths.
-   Topics, including nested Topics.
-   Resources associated with relevant Topics.
-   Learning Sessions and recorded learning context.
-   Learning Tasks.
-   Topic and Learning Path progress.
-   Learning continuity and resumption.

### 3.2 Core experience --- Priority 2

-   Dashboard.
-   Onboarding.
-   Recent learning context.
-   Last Learned Topic.
-   Previous-Day Snapshot.
-   Basic statistics.

### 3.3 Projects

-   Project creation and management.
-   Associations between Projects and relevant Topics.
-   Projects remain independent from Learning Paths.

### 3.4 AI Mentor --- Priority 3

-   Contextual learning recaps.
-   On-demand explanations.
-   Next-step recommendations.
-   Relevant resource suggestions.

AI remains advisory. It must not autonomously modify or reorganize the
learner's authoritative learning data.

### 3.5 Motivation --- Priority 4

-   Basic streak tracking.
-   Lightweight XP or equivalent.
-   A small set of achievements or milestones.
-   Progress celebrations where they improve the experience.

If scope must be reduced, simplify gamification before compromising the
core learning and continuity experience.

### 3.6 Deferred

The following remain outside the MVP:

-   Advanced knowledge graphs and the Interactive Learning Map.
-   Automated Learning Path generation or Topic restructuring.
-   Advanced mastery systems and automated mastery assessment.
-   Advanced spaced repetition and adaptive testing.
-   Multi-agent AI.
-   Social or collaborative learning.
-   Public profiles.
-   Native mobile applications and browser extensions.
-   Offline-first functionality.
-   Extensive third-party integrations.
-   Marketplace or creator functionality.
-   Complex analytics infrastructure.

## 4. Implementation Roadmap

Development proceeds in the following practical sequence. The roadmap is
dependency-aware; independent work may overlap where useful.

### Milestone 1 --- Project foundation

-   Create the monorepo.
-   Initialize the React, TypeScript and Vite frontend.
-   Initialize the Python and FastAPI backend.
-   Configure PostgreSQL for local development using Docker Compose.
-   Establish database migration workflow.
-   Configure environment variables and `.env.example` files.
-   Configure frontend-to-backend communication.
-   Add a basic health-check endpoint and verify connectivity.

**Exit outcome:** Frontend, backend and database run locally and can
communicate.

### Milestone 2 --- Authentication and onboarding

-   Implement registration and login.
-   Implement server-side sessions using secure HTTP-only cookies.
-   Add protected frontend routes.
-   Implement logout and expired-session handling.
-   Add Quick Setup and Guided Introduction at an appropriate MVP level.
-   Provide clear first-use and empty states.

**Exit outcome:** A learner can register, authenticate and enter their
private Atlas workspace.

### Milestone 3 --- Learning Paths and Topics

-   Create, view and update Learning Paths.
-   Create, view and update Topics.
-   Associate Topics with Learning Paths.
-   Support nested Topics.
-   Display Topic hierarchies and relevant learning context.
-   Enforce the approved ownership and relationship rules.

**Exit outcome:** A learner can organize their learning in Atlas.

### Milestone 4 --- Resource management

-   Add, view and update Resources.
-   Associate Resources with one or more relevant Topics.
-   Browse Resources in Topic context.
-   Remove Topic--Resource associations.
-   Implement Resource deletion consistently with the approved lifecycle
    and historical-reference rules.

**Exit outcome:** Resources are managed in context rather than as an
isolated collection.

### Milestone 5 --- Learning Sessions and continuity

-   Start and complete Learning Sessions.
-   Associate Sessions with relevant Topics.
-   Record useful learning context and activity.
-   View learning history.
-   Retrieve the Last Learned Topic using the approved
    qualifying-activity rules.
-   Support resumption by retrieving prior context and starting a new
    Session where appropriate.

**Exit outcome:** Atlas preserves learning context and helps learners
continue where they left off.

**Implementation note:** Continuity is a core product differentiator.
Its data requirements and event semantics must be respected from the
beginning of Session implementation, not added as a superficial
dashboard feature later.

### Milestone 6 --- Tasks and progress

-   Create, view and update Learning Tasks.
-   Associate Tasks with Topics.
-   Complete Tasks.
-   Calculate Topic progress according to the approved requirements and
    design.
-   Derive Learning Path progress from associated Topic progress.
-   Connect qualifying activity to progress and, where applicable,
    gamification.

**Exit outcome:** Learners can record work and see meaningful progress.

### Milestone 7 --- Dashboard and learning overview

-   Display the Last Learned Topic.
-   Display the Previous-Day Snapshot.
-   Display recent learning activity.
-   Display relevant Tasks and progress summaries.
-   Provide continuation actions.
-   Show basic statistics without creating a statistics-heavy interface.

**Exit outcome:** The dashboard gives learners a clear view of where
they are and what they can continue.

### Milestone 8 --- Projects

-   Create, view and update Projects.
-   Associate multiple relevant Topics with a Project.
-   Keep Projects independent from Learning Paths.

**Exit outcome:** Learners can connect practical work with the knowledge
it uses.

### Milestone 9 --- AI Mentor

-   Implement contextual learning recaps.
-   Implement on-demand explanations.
-   Implement next-step recommendations.
-   Implement relevant Resource suggestions.
-   Use only authorized, relevant learner context.
-   Keep AI responses advisory and user-controlled.
-   Handle external AI-service errors and unavailable states gracefully.

**Exit outcome:** AI provides useful assistance without becoming the
primary interface or taking control of learner data.

### Milestone 10 --- Gamification, polish and release readiness

-   Implement basic streaks and lightweight XP if they add value.
-   Add a small number of meaningful milestones or achievements.
-   Improve responsive behavior and accessibility.
-   Resolve significant usability issues.
-   Run critical regression and security checks.
-   Prepare production configuration and deployment.

**Exit outcome:** A polished, deployable Atlas MVP.

## 5. Development Methodology

### 5.1 Vertical-slice development

Build one usable feature at a time across the application stack. For
example, a Topic feature includes:

1.  Frontend UI and interactions.
2.  API integration.
3.  Backend endpoint and application logic.
4.  Database persistence and constraints.
5.  Tests for important behavior and business rules.

Avoid completing the entire frontend, then the entire backend, before
integration.

### 5.2 Feature development cycle

For each feature:

1.  Review the relevant approved requirements and design decisions.
2.  Identify dependencies and acceptance criteria.
3.  Implement backend behavior and persistence.
4.  Integrate the frontend.
5.  Test the complete workflow.
6.  Review the implementation and address defects.
7.  Commit the working change.
8.  Move to the next feature slice.

### 5.3 Completion checkpoint

A feature should be considered complete when its intended workflow works
end to end, its important rules are enforced, errors and empty states
are handled, relevant tests pass and the change is committed.

## 6. Testing Strategy

The testing strategy is focused on confidence in critical behavior and
user workflows.

### 6.1 Testing levels and tools

  -----------------------------------------------------------------------
  Level                   Purpose                 Proposed tools
  ----------------------- ----------------------- -----------------------
  Frontend unit tests     Test isolated frontend  Vitest
                          logic                   

  Frontend component      Test components and     React Testing Library
  tests                   user interactions       

  Backend tests           Test backend logic and  Pytest
                          endpoints               

  Integration tests       Verify interactions     Pytest and test
                          between application     database
                          layers and PostgreSQL   

  End-to-end tests        Verify complete user    Playwright
                          workflows in the        
                          browser                 

  Manual UX testing       Evaluate usability,     Browser/device testing
                          responsiveness and      
                          clarity                 

  Security checks         Verify access control   Automated and manual
                          and important security  checks
                          behavior                
  -----------------------------------------------------------------------

### 6.2 Critical workflows

**Workflow A --- Learning organization**

Register → Create Learning Path → Create Topics → Nest Topics → Add
Resources.

**Workflow B --- Learning continuity**

Start Session → Record Learning Context → Complete Session → Return
later → View Last Learned Topic → Resume using prior context.

**Workflow C --- Progress tracking**

Create Task → Complete Task → Verify Topic progress → Verify derived
Learning Path progress.

**Workflow D --- Data isolation**

Create two learner accounts → Verify that neither learner can read or
modify the other's private data.

**Workflow E --- AI assistance**

Request a learning recap or recommendation → Verify that the response
uses only appropriate learner context → Verify that AI does not modify
authoritative learning data.

### 6.3 Important test cases

Prioritize tests for:

-   Authentication and protected access.
-   Ownership checks for private records.
-   Topic hierarchy and valid associations.
-   Resource-to-Topic relationship rules.
-   Session creation, completion and context preservation.
-   Last Learned Topic qualification.
-   Previous-Day Snapshot date and timezone behavior.
-   Task completion and progress updates.
-   Learning Path progress derivation.
-   Idempotent operations where specified by the API design.
-   AI authorization, failure handling and advisory behavior.

Do not target 100% coverage as an MVP requirement. Test critical
business rules and workflows thoroughly.

## 7. Definition of Done

A feature is complete when:

-   Its intended functionality works.
-   Frontend and backend are integrated.
-   Database persistence and relationships work correctly.
-   Business rules and authorization are enforced.
-   Loading, error and empty states are handled appropriately.
-   Important automated tests pass.
-   No significant regression has been introduced.
-   The code is committed to version control.

## 8. MVP Release Acceptance Criteria

The MVP is ready for release when:

1.  A learner can register, log in and manage their own data.
2.  Learning Paths and nested Topics can be organized.
3.  Resources remain connected to relevant Topics.
4.  Learning Sessions preserve useful learning context.
5.  Tasks and progress tracking work reliably.
6.  Last Learned Topic and Previous-Day Snapshot provide meaningful
    continuity.
7.  Projects can be managed independently and associated with Topics.
8.  The AI Mentor provides useful contextual guidance while remaining
    advisory.
9.  Onboarding and the responsive interface are understandable and
    usable.
10. Critical workflows pass testing and the application is deployable.

## 9. Approved Technology Baseline

### Frontend

-   Responsive web application.
-   React and TypeScript.
-   Vite.
-   Tailwind CSS.
-   shadcn/ui.
-   Lucide React.
-   Recharts.
-   React Router.
-   React local state (`useState` / `useReducer`).
-   TanStack Query for server state.
-   Zustand only if shared client state complexity justifies it.
-   React Hook Form and Zod.
-   Native Fetch API with a centralized API client.
-   Server-side session authentication.
-   Vitest and React Testing Library.
-   Playwright for important end-to-end workflows.
-   ESLint and Prettier.

### Backend and data

-   Python.
-   FastAPI.
-   PostgreSQL.
-   Modular monolith architecture.
-   REST API using the `/api/v1/` prefix.
-   Backend test suite using Pytest.
-   Database migrations and seed data.
-   Exact ORM, migration-library and deployment-provider selections can
    be made during implementation setup where not already established by
    the approved design documents.

### Development environment

-   Monorepo containing frontend, backend, database-related assets and
    documentation.
-   Separate local frontend and backend processes.
-   PostgreSQL run locally through Docker Compose.
-   Git and GitHub.
-   Environment-specific configuration and committed `.env.example`
    templates.
-   Lightweight automated quality checks; CI can be introduced without
    building a complex pipeline.

## 10. Decisions and Status

  -----------------------------------------------------------------------
  ID                      Decision                Status
  ----------------------- ----------------------- -----------------------
  FA-001--FA-008          Frontend architecture   Approved
                          and integration         
                          decisions               

  FA-009                  Frontend testing        Finalized
                          strategy                

  FA-010                  Code quality and        Finalized
                          development standards   

  DEV-001--DEV-008        Development environment Approved
                          and integration         
                          planning                

  IMP-001                 Incremental             Approved
                          vertical-slice          
                          development             

  IMP-002                 MVP implementation      Approved
                          roadmap and feature     
                          priorities              

  IMP-003                 Lightweight,            Approved
                          risk-focused testing    
                          strategy                

  IMP-004                 Definition of Done and  Approved
                          MVP acceptance criteria 

  BE-001                  Python + FastAPI        Approved
                          backend framework       
  -----------------------------------------------------------------------

## 11. Immediate Next Step

Begin implementation with **Milestone 1 --- Project Foundation**:

1.  Create the monorepo structure.
2.  Initialize the React + TypeScript + Vite frontend.
3.  Initialize the Python + FastAPI backend.
4.  Configure PostgreSQL using Docker Compose.
5.  Establish database migrations and environment configuration.
6.  Add a backend health-check endpoint.
7.  Verify frontend-to-backend connectivity.

Authentication is the next feature milestone after the foundation is
running.

## 12. Scope Control

The approved PRD and subsequent approved design documents remain the
source of truth. This implementation plan organizes delivery; it does
not silently replace product requirements or previously approved
architectural, database, API or UI/UX decisions.

If implementation reveals a conflict, missing requirement or unjustified
complexity:

-   Identify the issue.
-   Explain its impact.
-   Compare practical options.
-   Recommend the simplest solution that preserves product value and
    approved constraints.
-   Obtain approval for changes that alter established decisions.
-   Update the relevant document and version when a baseline change is
    approved.

------------------------------------------------------------------------

**Document status: Approved --- ready to guide MVP implementation.**
