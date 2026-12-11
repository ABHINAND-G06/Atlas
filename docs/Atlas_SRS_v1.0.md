# Atlas Software Requirements Specification (SRS) v1.0

> **Status:** Approved Draft\
> **Project:** Atlas --- Always know what to learn next.

> **Note:** This document is a consolidated SRS generated from the
> approved PRD and the design decisions made during the review sessions.
> It contains the agreed structure, functional domains, business rules,
> and non-functional requirements. It is intended to be the canonical
> SRS v1.0 for subsequent Architecture, Database, API, UI/UX, Testing,
> Deployment, and Maintenance documents.

## Table of Contents

1.  Introduction
2.  Overall Description
3.  Specific Requirements
4.  Requirements Traceability
5.  Analysis Models
6.  Appendices

------------------------------------------------------------------------

# 1. Introduction

## 1.1 Purpose

This Software Requirements Specification (SRS) defines the functional
and non-functional requirements for Atlas. It translates the approved
Product Requirements Document (PRD) into precise, testable system
requirements while remaining implementation independent.

## 1.2 Scope

Atlas is an AI-powered Learning Manager and Personal Learning System
that enables learners to organize Topics and Learning Paths, manage
contextual Resources, conduct Learning Sessions, track Progress,
preserve Learning Continuity, manage Projects, and receive AI-assisted
guidance.

## 1.3 Definitions and Abbreviations

-   FR -- Functional Requirement
-   BR -- Business Rule
-   NFR -- Non-Functional Requirement
-   AI -- Artificial Intelligence
-   MVP -- Minimum Viable Product

## 1.4 Document Conventions

-   Requirements use SHALL unless otherwise noted.
-   IDs follow the format FR-XXX-001, BR-XXX-001, NFR-XXX-001.
-   UI, database, API and architecture decisions are intentionally
    excluded.

## 1.5 References

-   Atlas PRD v1.0 (Approved)

------------------------------------------------------------------------

# 2. Overall Description

## 2.1 Product Perspective

Atlas is a standalone AI-powered Learning Manager centered on
human-controlled learning with AI-assisted guidance.

### System Context

Atlas connects learners with Topics, Resources, Sessions, Tasks,
Projects, Progress, Learning Continuity, Dashboard, Gamification and an
AI Mentor.

### System Boundaries

Atlas manages learning organization and context but does not own or
control external learning content or external AI services.

## 2.2 Product Features

-   Account & Authentication
-   Onboarding
-   Learning Paths
-   Topics
-   Resources
-   Learning Sessions
-   Learning Tasks
-   Progress Tracking
-   Learning Continuity
-   Projects
-   AI Mentor
-   Dashboard & Statistics
-   Gamification

## 2.3 User Characteristics

Primary user: Learner. Supports beginners and experienced learners
through Guided Introduction and Quick Setup.

## 2.4 System Actors

-   Learner
-   AI Mentor
-   Authentication Service
-   External Learning Resource Services
-   External AI Services

## 2.5 Constraints & Assumptions

-   Human-controlled learning
-   AI remains advisory
-   Simplicity over unnecessary complexity
-   Learning continuity is a core priority
-   Resources remain contextual
-   Technical implementation decisions deferred

------------------------------------------------------------------------

# 3. Specific Requirements

## 3.1 Functional Requirements

### 3.1.1 Account & Authentication

Supports registration, authentication, protected access, authenticated
sessions and learner-specific data access.

### 3.1.2 Onboarding

Supports: - First-time detection - Guided Introduction - Quick Setup -
Initial learning setup - Skip/Resume onboarding - Completion tracking

### 3.1.3 Learning Paths

Supports creation, viewing, updating, deletion, Topic association,
progress viewing and continuation.

### 3.1.4 Topics

Supports creation, viewing, updating, nested hierarchy, hierarchy
modification, resource access, activity access, progress viewing,
continuation, relationship preservation and independence.

### 3.1.5 Resources

Supports adding, viewing, updating, deleting, Topic association,
removing associations, contextual preservation and independence.

### 3.1.6 Learning Sessions

Supports session start, Topic association, viewing, updating,
completion, learning context recording, activity recording and
continuation.

### 3.1.7 Learning Tasks

Supports creation, viewing, updating, deletion, Topic association,
completion and task status.

### 3.1.8 Progress Tracking

Tracks Topic progress, Learning Path progress, completed activities,
statistics and dashboard integration.

### 3.1.9 Learning Continuity

Provides: - Previous-Day Snapshot - Last Learned Topic - Resume
Learning - Learning History - Continuation Recommendation - AI
continuity support

### 3.1.10 Projects

Projects are independent from Learning Paths and support Topic
associations.

### 3.1.11 AI Mentor

Provides contextual assistance, recaps, explanations, recommendations,
organization assistance and revision suggestions while remaining
advisory.

### 3.1.12 Gamification

Supports streaks, XP, achievements, milestones and celebrations derived
from learner activity.

### 3.1.13 Dashboard & Statistics

Aggregates learner progress, continuity, projects, AI access, statistics
and gamification.

## 3.2 Business Rules

-   Learner controls organization.
-   Topics may exist independently.
-   Resources must remain contextual.
-   AI cannot autonomously reorganize learner data.
-   Learning Sessions preserve continuity.
-   Progress derives from recorded activity.
-   Gamification derives from progress.
-   Referential integrity must be maintained.

## 3.3 Non-Functional Requirements

Performance, Security, Reliability, Availability, Usability,
Maintainability, Scalability and Privacy requirements apply throughout
the system.

## 3.4 External Interface Requirements

Defines interfaces with authentication providers, AI services and
external learning resources while remaining implementation independent.

## 3.5 Data Requirements

Atlas maintains Learners, Learning Paths, Topics, Resources, Learning
Sessions, Tasks, Projects, Progress, Continuity, AI Context and
Statistics.

------------------------------------------------------------------------

# 4. Requirements Traceability

PRD → SRS → Architecture → Database → API → Implementation → Testing

------------------------------------------------------------------------

# 5. Analysis Models

-   Context Diagram
-   Use Case Diagram
-   Activity Diagrams
-   Sequence Diagrams
-   State Diagrams
-   Conceptual ER Diagram

------------------------------------------------------------------------

# 6. Appendices

-   Glossary
-   Change Log
-   Decision Log
-   Deferred Features
-   Revision History
