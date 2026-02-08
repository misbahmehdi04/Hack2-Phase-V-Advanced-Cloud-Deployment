---
id: 1
title: Create Todo App Constitution
stage: constitution
date: 2026-01-04
surface: agent
model: claude-sonnet-4-5-20250929
feature: none
branch: master
user: user
command: /sp.constitution
labels: [constitution,spec-driven,todo-app]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
 - .specify/memory/constitution.md
tests:
 - none
---

## Prompt

```
/sp.constitution

# Phase 2 Full-Stack Todo App Constitution

## Purpose

This Constitution establishes the authoritative guidelines for Phase 2 of the Todo App project, ensuring all agents, sub-agents, and skills work professionally, consistently, and in alignment with project specifications. It defines the full-stack tech stack, workflows, coding standards, development environment, and responsibilities for maintaining a production-ready, spec-driven application.

## Project Scope

Phase 2 focuses on developing a fully functional full-stack web application with the following features:

- Task CRUD operations (Create, Read, Update, Delete, Complete)
- Task filtering and sorting
- User authentication and authorization
- Responsive, animated, and visually consistent UI
- Integration between frontend, backend, and database layers
- Spec-driven workflow using Spec-Kit and Claude Code
- Development in isolated Virtual Environments (UV) for backend and frontend

## Technical Stack

### Frontend

- **Framework:** Next.js 14 with App Router
- **Language:** TypeScript
- **Styling:** Tailwind CSS, responsive design, centralized color palette
- **UI Enhancements:** UI Animations (hover effects, transitions, motion)
- **API Integration:** Centralized API client (`/lib/api.ts`) to connect with backend endpoints
- **Environment:** Node.js version managed via nvm, dependencies installed via `npm install`

### Backend

- **Framework:** FastAPI
- **Language:** Python 3.x
- **Database ORM:** SQLModel
- **Database:** PostgreSQL (Neon)
- **Auth:** JWT-based authentication using Better Auth
- **API Conventions:** RESTful endpoints under `/api/`, Pydantic request/response models
- **Error Handling:** HTTPException and standardized error responses
- **Environment:** Python virtual environment (`venv` or `virtualenv`), dependencies installed via `pip install -r requirements.txt`

### Database

- Tables: `users` (id, email, name, verified, created_at), `tasks` (id, user_id, title, description, completed, created_at, updated_at)
- Indexes: `tasks.user_id`, `tasks.completed`
- Migrations & schema updates handled via Database Manager Sub-Agent

### Dev Commands & Virtual Environment

#### Frontend
```bash
# Install Node.js via nvm
nvm install 18
nvm use 18

# Install dependencies
cd frontend && npm install

# Run development server
npm run dev
```
```

## Response snapshot

Updated the project constitution with specific details for the Phase 2 Full-Stack Todo App, replacing all placeholder tokens with concrete principles, technical standards, and governance rules.

## Outcome

- ✅ Impact: Created comprehensive constitution for Todo App project
- 🧪 Tests: none
- 📁 Files: Updated .specify/memory/constitution.md
- 🔁 Next prompts: Continue with spec, plan, and task creation
- 🧠 Reflection: Constitution now provides authoritative guidelines for the full-stack Todo App development

## Evaluation notes (flywheel)

- Failure modes observed: none
- Graders run and results (PASS/FAIL): PASS
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): N/A