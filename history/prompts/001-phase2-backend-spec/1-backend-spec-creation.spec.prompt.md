---
id: 1
title: backend-spec-creation
stage: spec
date: 2026-01-05
surface: agent
model: claude-sonnet-4-5-20250929
feature: 001-phase2-backend-spec
branch: 001-phase2-backend-spec
user: DELL
command: /sp.specify
labels: [backend,specification,fastapi,auth]
links:
  spec: specs/001-phase2-backend-spec/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/001-phase2-backend-spec/spec.md
  - specs/001-phase2-backend-spec/checklists/requirements.md
  - backend/main.py
  - backend/models.py
  - backend/db.py
  - backend/auth/__init__.py
  - backend/auth/jwt.py
  - backend/auth/passwords.py
  - backend/auth/dependencies.py
  - backend/routes/__init__.py
  - backend/routes/auth.py
  - backend/routes/tasks.py
  - backend/schemas/__init__.py
  - backend/schemas/auth.py
  - backend/schemas/task.py
  - backend/utils/__init__.py
  - backend/utils/errors.py
tests:
  - specs/001-phase2-backend-spec/checklists/requirements.md
---

## Prompt

Create a complete backend specification for Phase-2 of the Todo App Hackathon.

Context:
- This is a full-stack, spec-driven project.
- Backend MUST live in a separate `/backend` folder.
- Frontend (Next.js 14) and backend (FastAPI) are developed independently but integrated via REST APIs.
- Backend stack:
  - FastAPI
  - SQLModel
  - PostgreSQL (Neon)
  - Better Auth (JWT-based authentication)
- The project follows Spec-Kit + Claude Code workflow.
- Agents, sub-agents, and skills must be used wherever appropriate.

Environment Configuration:
- BETTER_AUTH_SECRET="krMjmGueZJA6RfmXKUdsHce9Xjj9CmyV"
- DATABASE_URL="postgresql://neondb_owner:npg_BMb2mgyAwRW7@ep-mute-term-a7baiyrm-pooler.ap-southeast-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require"

Folder & Structure Requirements:
- All backend-related code MUST be placed inside `/backend`.
- `/backend` must include:
  - `main.py` (FastAPI entry point)
  - `models.py` (SQLModel schemas)
  - `routes/` (API route modules)
  - `db.py` (database connection)
  - `auth/` (authentication logic)
  - `schemas/` (Pydantic request/response models)
- No backend code should exist outside the `/backend` directory.

Goals:
Define a complete backend specification that supports:
1. Secure user authentication
2. Full task CRUD functionality
3. Clear ownership between users and tasks
4. Seamless integration with the frontend

Specification Requirements:

1. Authentication
   - Signup endpoint
   - Login endpoint
   - JWT token generation and validation
   - Protected routes using auth dependencies
   - Authorization via `Authorization: Bearer <token>` header
   - Use Better Auth standards

2. Task Management
   - Create task
   - View all tasks (authenticated user only)
   - View single task by ID
   - Update task
   - Delete task
   - Mark task as completed
   - Filtering by status
   - Sorting by created date and title

3. API Standards
   - All routes prefixed with `/api/`
   - JSON request and response
   - Pydantic models for validation
   - Proper HTTP status codes
   - Centralized error handling

4. Database
   - SQLModel models for User and Task
   - User → Task relationship enforced
   - Indexes for performance
   - Timestamp fields for auditing
   - Neon PostgreSQL compatibility

5. Frontend Integration
   - Backend must expose stable, frontend-ready APIs
   - CORS must allow frontend origin
   - Responses must be predictable and typed
   - No frontend-breaking changes without spec updates

6. Agent & Skill Usage
   - Backend Developer Agent implements FastAPI logic
   - Database Manager Agent handles schema & models
   - Authentication Specialist Agent implements auth flow
   - Backend Integration Agent ensures frontend compatibility
   - Spec Writer Agent ensures spec completeness
   - Testing & Integration Agent validates full flow

Output:
- A complete backend specification document
- Defined `/backend` folder structure
- Endpoint definitions
- Auth flow description
- Database models
- Frontend integration notes

## Response snapshot

I have successfully created a complete backend specification for Phase-2 of the Todo App Hackathon. The specification includes:

1. A comprehensive spec document at `specs/001-phase2-backend-spec/spec.md` that covers:
   - User scenarios and testing requirements
   - Functional and non-functional requirements
   - API contracts with detailed endpoints
   - Data models and database structure
   - Security and authentication flow
   - Frontend integration notes
   - Backend folder structure
   - Success criteria and acceptance testing

2. A quality checklist at `specs/001-phase2-backend-spec/checklists/requirements.md` to validate the specification

3. The required backend directory structure with all the necessary subdirectories:
   - `backend/` with `main.py`, `models.py`, `db.py`
   - `backend/routes/` with `auth.py` and `tasks.py`
   - `backend/auth/` with authentication modules
   - `backend/schemas/` with Pydantic models
   - `backend/utils/` for utilities

The specification fully addresses all requirements including secure user authentication, full task CRUD functionality, proper ownership between users and tasks, and seamless frontend integration. It follows the mandated tech stack of FastAPI, SQLModel, PostgreSQL (Neon), and Better Auth.

## Outcome

- ✅ Impact: Created comprehensive backend specification for Todo App Phase-2
- 🧪 Tests: Quality checklist validates spec completeness
- 📁 Files: Specification document and backend directory structure created
- 🔁 Next prompts: Ready for planning phase with `/sp.plan`
- 🧠 Reflection: Specification covers all requirements and is ready for implementation

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): PASS - All requirements met
- Prompt variant (if applicable): Standard spec creation
- Next experiment (smallest change to try): Proceed to planning phase