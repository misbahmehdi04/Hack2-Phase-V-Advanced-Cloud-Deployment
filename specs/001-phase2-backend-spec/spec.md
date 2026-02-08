# Phase 2 Backend Specification: Todo App API

**Feature Branch**: `001-phase2-backend-spec`
**Created**: 2026-01-05
**Status**: Draft
**Input**: User description: "Phase-2 backend spec"

---

## Overview
The Phase 2 backend delivers a RESTful API for the Todo App, enabling authenticated users to manage personal task lists. Built on FastAPI + SQLModel + PostgreSQL (Neon) with Better Auth JWT-based authentication, the backend provides secure signup/login flows, ownership-aware task CRUD, and predictable responses designed for the Next.js 14 frontend. All backend code resides under `/backend` following the mandated structure.

**Key Outcomes**
- Users sign up/log in securely with JWT tokens and hashed passwords.
- Authenticated users can create, read, update, delete, and query their own tasks with filters and sorting.
- API responses are typed, consistent, and testable; errors follow a centralized JSON format.
- Frontend consumes stable REST endpoints with CORS enabled; no backend code leaks outside `/backend`.

---

## User Scenarios & Testing (mandatory)

### User Story 1 – Account Onboarding (Priority: P1)
A new user wants to create an account and immediately log in so they can start managing tasks.

**Why this priority**: Without signup/login, no other backend functionality is accessible.

**Independent Test**: Can be fully tested via POST /api/auth/signup and POST /api/auth/login with valid credentials.

**Acceptance Scenarios**
1. **Given** a unique email and strong password, **when** the user calls POST /api/auth/signup, **then** the API returns 201 with user id, email, and JWT token.
2. **Given** a registered email/password, **when** the user calls POST /api/auth/login, **then** the API returns 200 with a fresh JWT token valid for 24 hours.

---

### User Story 2 – Task Creation & Ownership (Priority: P1)
An authenticated user wants to record a task with title, details, priority, and due date so they can track work items.

**Why this priority**: Task creation is the core business value after authentication.

**Independent Test**: POST /api/tasks with a valid Bearer token creates a task assigned to the caller.

**Acceptance Scenarios**
1. **Given** a valid JWT token and required fields, **when** POST /api/tasks is invoked, **then** response is 201 with the new task containing owner id and timestamps.
2. **Given** missing or invalid fields, **when** POST /api/tasks runs, **then** response is 400 with validation detail and no task persisted.

---

### User Story 3 – Task Browsing & Filtering (Priority: P2)
A user with many tasks wants to filter and sort them (status, priority, due date, title/created date) so they can focus on relevant work.

**Why this priority**: Filtering/sorting transforms raw task lists into actionable views.

**Independent Test**: GET /api/tasks with combinations of query parameters returns only the user’s tasks honoring filters, sorting, and pagination.

**Acceptance Scenarios**
1. **Given** tasks in multiple statuses, **when** GET /api/tasks?status=todo is called, **then** only TODO tasks for that user are returned with total count metadata.
2. **Given** limit/offset parameters, **when** GET /api/tasks?limit=10&offset=20, **then** the API returns the requested page along with has_next metadata.

---

### User Story 4 – Task Completion & Updates (Priority: P2)
A user wants to update existing tasks (title, description, priority, due date, status) so they can keep information accurate and mark completion.

**Why this priority**: Task lists must remain current; partial updates prevent re-creating tasks.

**Independent Test**: PATCH /api/tasks/{id} with partial payload updates only submitted fields and returns the new state.

**Acceptance Scenarios**
1. **Given** a user owns a task, **when** they PATCH /api/tasks/{id} with status=done, **then** the API returns 200 and updated_at reflects the change.
2. **Given** another user attempts the same, **when** PATCH /api/tasks/{id} is called, **then** response is 403 Forbidden.

---

### User Story 5 – Task Deletion (Priority: P3)
A user wants to delete obsolete tasks so their list remains tidy.

**Why this priority**: Deletion is useful but not critical to initial functionality; hence P3.

**Independent Test**: DELETE /api/tasks/{id} removes owned tasks and returns 204.

**Acceptance Scenarios**
1. **Given** a user owns a task, **when** DELETE /api/tasks/{id}, **then** response is 204 and subsequent GET returns 404.
2. **Given** a user attempts to delete another user’s task, **when** DELETE /api/tasks/{id}, **then** response is 403 Forbidden.

---

### Edge Cases
- Signup with duplicate email → respond 409 Conflict.
- Login with correct email but wrong password → 401 Unauthorized without revealing which field failed.
- Access with expired or tampered JWT → 401 Unauthorized, detail "Token invalid or expired".
- Filtering with invalid enum values → 400 Bad Request citing field error.
- due_date_from later than due_date_to → 400 Bad Request.
- Pagination limit > 100 → clamp to 100 and return warning detail? (assumption: clamp silently).
- Task ID malformed (not UUID) → 400 Bad Request.
- User deleted but token still valid → 401 Unauthorized (current_user dependency ensures user exists).

---

## Requirements (mandatory)

### Functional Requirements
- **FR-001**: API MUST provide POST /api/auth/signup allowing new users to register with email/password, hashing the password and returning JWT.
- **FR-002**: API MUST provide POST /api/auth/login issuing JWT tokens when valid credentials are supplied; invalid credentials return 401 without leaking specifics.
- **FR-003**: JWT tokens MUST be verified on every protected route using Authorization: Bearer <token>; invalid/expired tokens return 401.
- **FR-004**: API MUST support POST /api/tasks that creates a task owned by the authenticated user, defaulting status="todo" and priority="medium" if omitted.
- **FR-005**: API MUST provide GET /api/tasks with pagination, filtering by status/priority/due date, and sorting by created_at, due_date, or priority.
- **FR-006**: API MUST provide GET /api/tasks/{id}, PATCH /api/tasks/{id}, and DELETE /api/tasks/{id} restricted to the task owner; other users receive 403.
- **FR-007**: API MUST expose PATCH /api/tasks/{id}/complete (or generic PATCH) enabling status transitions to "done" while recording timestamps.
- **FR-008**: All responses MUST be JSON with consistent shapes; errors follow centralized handler returning detail + status.
- **FR-009**: CORS MUST allow the configured frontend origin while blocking others; preflight requests succeed.
- **FR-010**: The backend MUST live entirely under `/backend` with mandated sub-structure (main.py, models.py, routes/, db.py, auth/, schemas/).

### Non-Functional Requirements
- **NFR-001**: Endpoints should respond within 200 ms for typical workloads (≤1k tasks per user) at p95.
- **NFR-002**: Database connections must reuse pooled sessions and recover gracefully from Neon transient errors.
- **NFR-003**: Password hashing must use bcrypt (Better Auth) and never log sensitive inputs.
- **NFR-004**: Logs must exclude JWTs, passwords, or secrets.
- **NFR-005**: System must support at least 100 concurrent authenticated requests without data races.

### Key Entities
- **User**: Represents an account with unique email, password_hash, created_at, updated_at. Owns many tasks.
- **Task**: Represents a user-owned todo item with title, description, status (todo/done), priority (low/medium/high), due_date, timestamps, and immutable user_id foreign key.

---

## API Contracts

### Authentication
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | /api/auth/signup | None | Register user, hash password, issue JWT |
| POST | /api/auth/login | None | Validate credentials, issue JWT |
| GET  | /api/auth/me | Bearer | Return current user profile (optional but recommended) |

**Signup Request**
```
{
  "email": "user@example.com",
  "password": "Minimum8Chars"
}
```
**Signup Success (201)**
```
{
  "id": "uuid",
  "email": "user@example.com",
  "token": "<jwt>",
  "created_at": "2026-01-05T12:00:00Z"
}
```

**Login Success (200)**
```
{
  "id": "uuid",
  "email": "user@example.com",
  "token": "<jwt>",
  "token_expires_in": 86400
}
```

### Tasks
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | /api/tasks | Bearer | Create task owned by requester |
| GET | /api/tasks | Bearer | List requester’s tasks with filters/pagination |
| GET | /api/tasks/{task_id} | Bearer | Fetch single task if owned by requester |
| PATCH | /api/tasks/{task_id} | Bearer | Update owned task fields |
| DELETE | /api/tasks/{task_id} | Bearer | Delete owned task |

**List Query Parameters**
- `status`: todo|done
- `priority`: low|medium|high
- `due_date_from`, `due_date_to`: ISO dates
- `sort_by`: created_at|due_date|priority (default created_at)
- `sort_order`: asc|desc (default desc)
- `limit`: default 20, max 100
- `offset`: default 0

**List Response**
```
{
  "data": [ { ...task... } ],
  "total": 42,
  "limit": 20,
  "offset": 0,
  "has_next": true
}
```

**Error Format**
```
{
  "detail": "Task not found",
  "status": 404
}
```

---

## Data Models & Database

### SQLModel Definitions (conceptual)
- `User` table with columns: id UUID PK, email unique, password_hash, created_at, updated_at.
- `Task` table with columns: id UUID PK, user_id FK to User (ON DELETE CASCADE), title, description, status enum, priority enum, due_date, created_at, updated_at.

### Indexes
- `idx_user_email` on User.email
- `idx_task_user_id`, `idx_task_status`, `idx_task_priority`, `idx_task_due_date`, `idx_task_created_at` for Task

### Relationships & Integrity
- User:Task = 1:N enforced via FK.
- Cascade delete ensures a user’s tasks are removed if account deleted.
- Transactions wrap write operations; rollback on failure.

### Timestamps & Auditing
- created_at, updated_at default to UTC now (database default) and auto-update on modification.
- Hard deletes only (no soft delete) per assumption.

---

## Security & Auth Flow
1. **Signup/Login**: Users submit email/password. Password hashed with bcrypt via Better Auth helper. On success, server issues JWT signed with BETTER_AUTH_SECRET.
2. **Token Storage**: Frontend stores JWT (Phase 2 assumption: localStorage; future improvement httpOnly cookies).
3. **Protected Routes**: Frontend sends `Authorization: Bearer <token>`. Backend dependency verifies signature, expiration, and ensures user exists.
4. **Ownership Enforcement**: Route handlers fetch task by id and compare task.user_id to requester id; mismatches raise 403.
5. **Centralized Error Handling**: Custom exception handlers transform business errors into consistent JSON responses.

### Security Rules
- No plain-text passwords stored or logged.
- JWT secret never checked into repo; loaded from env.
- All timestamps UTC to avoid timezone skew.
- Rate limiting deferred; note risk.
- CORS allows only FRONTEND_URL; deny others.

---

## Frontend Integration Notes
- All routes under `/api/` prefix; Next.js fetches `https://backend.example.com/api/...`.
- Frontend must attach Authorization header for all task endpoints.
- Standard JSON responses allow typed API client wrappers (e.g., lib/api.ts) to map to TypeScript types.
- Error detail strings should be surfaced in UI toast/snackbar.
- Sorting/filtering parameters align with frontend filter components (status dropdown, priority chips, date pickers).
- CORS: configure `FRONTEND_URL` to `http://localhost:3000` in dev, real domain in prod.

---

## Backend Folder Structure (required)
```
backend/
├── main.py            # FastAPI app factory, middleware, CORS, router inclusion
├── models.py          # SQLModel classes (User, Task)
├── db.py              # Engine/session creation, connection pool, migrations
├── schemas/           # Pydantic models (UserCreate, UserLogin, TaskCreate, TaskResponse, etc.)
│   ├── __init__.py
│   ├── auth.py
│   └── task.py
├── auth/
│   ├── __init__.py
│   ├── jwt.py        # create_token, verify_token
│   ├── passwords.py  # hash_password, verify_password
│   └── dependencies.py # get_current_user dependency
├── routes/
│   ├── __init__.py
│   ├── auth.py       # signup/login endpoints
│   └── tasks.py      # task CRUD endpoints
├── utils/
│   └── errors.py     # centralized exception helpers (optional)
└── __init__.py
```
No backend code may live outside `/backend`.

---

## Edge Cases & Error Handling Summary
- Duplicate email signup → 409 Conflict (detail="Email already registered").
- Invalid JWT signature → 401 Unauthorized (detail="Invalid token").
- Expired token → 401 Unauthorized (detail="Token expired, please log in again").
- Unauthorized access to another user’s task → 403 Forbidden.
- Missing Authorization header → 401 Unauthorized.
- Validation errors (e.g., title missing) → 400 with Pydantic field detail.
- Missing task → 404 Not Found.
- Database connectivity issue → 500 with generic message; logs contain stack trace.

---

## Assumptions
1. Password hashing uses bcrypt through Better Auth utilities; cost configured for security/performance balance.
2. JWT tokens expire after 24 hours; no refresh tokens in Phase 2.
3. Pagination uses limit/offset with defaults (limit 20, max 100); server silently caps higher values.
4. Hard delete for tasks; no archival or soft delete.
5. All timestamps stored/reported in UTC ISO 8601.
6. Email verification not required; signup is instantaneous.
7. FRONTEND_URL environment variable configures CORS allowed origin; defaults to http://localhost:3000.
8. Errors use HTTP status + detail string; no custom error codes beyond HTTP.
9. Rate limiting is out of scope; flagged for future work.
10. Deployment uses Neon-managed backups; no custom backup process in this phase.

---

## Success Criteria (measurable)
- **SC-001**: 95% of signup requests complete within 300 ms under typical load.
- **SC-002**: Authenticated task list requests (≤1k tasks) return within 200 ms p95.
- **SC-003**: 0% of unauthorized cross-user access attempts return data (all blocked with 403/401).
- **SC-004**: 100% of API responses conform to documented JSON shapes; contract tests pass.
- **SC-005**: All acceptance scenarios (Stories 1–5) pass automated integration tests.
- **SC-006**: Secrets (BETTER_AUTH_SECRET, DATABASE_URL) never appear in logs or repo history.

---

## Acceptance Testing Matrix
1. **Auth Signup**: POST /api/auth/signup → expect 201 + token; duplicate email → 409.
2. **Auth Login**: POST /api/auth/login → expect 200 + token; wrong password → 401.
3. **Create Task**: POST /api/tasks → expect 201; missing title → 400.
4. **List Tasks**: GET /api/tasks with filters → expect filtered data + pagination metadata.
5. **Task Detail**: GET /api/tasks/{id} owned vs not owned → 200 vs 403.
6. **Update Task**: PATCH /api/tasks/{id} with partial payload → 200 w/updated fields.
7. **Delete Task**: DELETE /api/tasks/{id} → 204 and follow-up 404.
8. **Expired Token**: use old token → 401.
9. **Invalid UUID**: supply malformed id → 400.
10. **CORS Preflight**: OPTIONS request responds with allowed origin/methods.

---

## Agent Roles & Responsibilities
- **Backend Developer Agent**: Implements FastAPI app, route handlers, middleware, CORS configuration, error handling.
- **Database Manager Agent**: Designs SQLModel models, migrations, and indexes; ensures Neon compatibility and connection pooling.
- **Authentication Specialist Agent**: Implements JWT generation/validation, password hashing, auth dependencies, token expiry checks.
- **Backend Integration Agent**: Wires routes, models, schemas, db connections; configures `.env`, runs migrations, ensures responses match spec.
- **Spec Writer Agent**: Maintains this spec, ensures OpenAPI schema matches, documents API changes.
- **Testing & Integration Agent**: Creates automated tests (unit/integration), executes scenarios, validates performance and security requirements.

---

## Deployment & Operational Notes
- `.env` contains BETTER_AUTH_SECRET, DATABASE_URL, FRONTEND_URL (example file committed, actual secrets not).
- Alembic manages schema migrations; run before app start.
- `uvicorn backend.main:app --host 0.0.0.0 --port 8000` recommended entrypoint.
- Rollback: `git revert` + `alembic downgrade` if necessary.
- Monitoring: log errors with request ids; future enhancement includes metrics dashboards.

---

## Risks & Mitigation
1. **JWT storage in localStorage** exposes tokens to XSS → highlight risk to frontend; plan migration to httpOnly cookies later.
2. **Database pool exhaustion** under load → configure pool size (min 5, max 20) and timeouts; monitor.
3. **Password hashing latency** → use async hashing or worker threads; monitor login/signup latency.
4. **Hard delete data loss** → rely on Neon backups; plan soft delete in future.
5. **CORS misconfiguration** → automated test for preflight; log mismatched origins.

---

## Open Questions / Follow-ups
1. Should we introduce refresh tokens or stick with 24h JWTs? (Assumed 24h, re-login.)
2. Do we need email verification or invitations? (Assumed no.)
3. Should we enable soft delete/audit trail for tasks? (Assumed no for Phase 2.)
4. Any compliance requirements (PII handling, logging retention) for stored user data? (Assumed standard.)

---

## Next Steps
1. Database Manager Agent sets up SQLModel models and Alembic migrations.
2. Authentication Specialist Agent builds JWT/password utilities.
3. Backend Developer Agent implements auth and task routes with validation.
4. Backend Integration Agent configures main app, CORS, dependency injection, and environment management.
5. Testing & Integration Agent writes automated tests covering all acceptance scenarios.
6. Spec Writer Agent keeps spec synced with any approved changes, then handoffs to `/sp.plan`.

---

**Document ready for planning (`/sp.plan`) once stakeholders approve.**

