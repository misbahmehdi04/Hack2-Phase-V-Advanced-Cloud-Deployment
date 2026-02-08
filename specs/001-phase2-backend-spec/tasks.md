# Phase-2 Backend Tasks

## Feature: Todo App Backend API

Based on the approved specification and implementation plan for the Phase-2 Todo App backend using FastAPI, SQLModel, PostgreSQL (Neon), and Better Auth.

## Dependencies

- User Story 2 (Task Creation) depends on User Story 1 (Account Onboarding) - authentication must be implemented first
- User Story 3 (Task Browsing) depends on User Story 2 (Task Creation) - tasks must exist to browse
- User Story 4 (Task Updates) depends on User Story 2 (Task Creation) - tasks must exist to update
- User Story 5 (Task Deletion) depends on User Story 2 (Task Creation) - tasks must exist to delete

## Parallel Execution Examples

- [P] While authentication is being implemented, database models can be created in parallel
- [P] While auth routes are being built, JWT utilities can be developed in parallel
- [P] While task CRUD endpoints are being implemented, schema validation can be developed in parallel
- [P] While frontend integration is being configured, testing can be performed in parallel

## Implementation Strategy

- MVP scope: Complete User Story 1 (Account Onboarding) to have a functional authentication system
- Incremental delivery: Complete each user story as a complete, independently testable increment
- Focus on core functionality first, then add advanced features like filtering and sorting

────────────────────────────────
## Phase 1: Setup
────────────────────────────────

### Goal
Initialize the project structure and set up the development environment with all necessary dependencies.

### Independent Test Criteria
Application starts successfully without errors when running `uvicorn backend.main:app --reload`.

### Tasks

- [x] T001 Create `/backend` directory at project root
- [x] T002 Create subdirectories: `backend/routes/`, `backend/auth/`, `backend/schemas/`, `backend/utils/`
- [x] T003 Initialize Python packages with `__init__.py` files in all directories
- [x] T004 [P] Create requirements.txt with dependencies: fastapi, uvicorn[standard], sqlmodel, psycopg2-binary, python-jose[cryptography], passlib[bcrypt], python-multipart, python-dotenv
- [x] T005 Create virtual environment: `python -m venv venv`
- [x] T006 [P] Install dependencies with `pip install -r requirements.txt`
- [x] T007 Create basic `backend/main.py` with FastAPI app initialization
- [x] T008 Add CORS middleware configuration to `backend/main.py`
- [x] T009 Test basic application startup with uvicorn

────────────────────────────────
## Phase 2: Foundational
────────────────────────────────

### Goal
Set up the database layer and core models that will support all user stories.

### Independent Test Criteria
Database connection can be established and tables can be created successfully.

### Tasks

- [x] T010 Create `backend/db.py` with database engine and session setup
- [x] T011 Implement database connection using SQLModel in `backend/db.py`
- [x] T012 Add function to create database tables in `backend/db.py`
- [x] T013 Add session dependency function in `backend/db.py`
- [x] T014 Create `backend/models.py` with User model: id (UUID, primary key), email (str, unique, indexed), password_hash (str), name (Optional[str]), created_at (datetime), updated_at (datetime)
- [x] T015 Create Task model in `backend/models.py`: id (UUID, primary key), title (str), description (Optional[str]), status (str, default "todo", indexed), priority (str, default "medium", indexed), due_date (Optional[datetime], indexed), created_at (datetime, indexed), updated_at (datetime), user_id (UUID, foreign key to User, cascade delete)
- [x] T016 Define relationships between User and Task models in `backend/models.py`
- [x] T017 Add proper indexes as specified in the spec to both models
- [x] T018 Implement function to create all tables in `backend/db.py`
- [x] T019 Add database initialization to application startup in `backend/main.py`
- [x] T020 Test database connection with sample operations

────────────────────────────────
## Phase 3: User Story 1 - Account Onboarding (P1)
────────────────────────────────

### Goal
Implement user registration and login functionality so users can create accounts and authenticate.

### Independent Test Criteria
- POST /api/auth/signup returns 201 with user id, email, and JWT token when given unique email and strong password
- POST /api/auth/login returns 200 with JWT token when given registered email/password

### Tasks

- [x] T021 [P] [US1] Create `backend/auth/jwt.py` with JWT token creation and verification functions
- [x] T022 [P] [US1] Implement `create_access_token` function with 24-hour expiration in `backend/auth/jwt.py`
- [x] T023 [P] [US1] Implement `verify_token` function to validate JWT tokens in `backend/auth/jwt.py`
- [x] T024 [P] [US1] Create `backend/auth/passwords.py` with password hashing functions
- [x] T025 [P] [US1] Implement `hash_password` using bcrypt in `backend/auth/passwords.py`
- [x] T026 [P] [US1] Implement `verify_password` to check password against hash in `backend/auth/passwords.py`
- [x] T027 [P] [US1] Create `backend/auth/dependencies.py` with authentication dependency
- [x] T028 [P] [US1] Implement `get_current_user` dependency function in `backend/auth/dependencies.py`
- [x] T029 [US1] Create `backend/schemas/auth.py` with Pydantic models: UserCreate, UserLogin, UserResponse
- [x] T030 [US1] Create `backend/routes/auth.py` with authentication endpoints
- [x] T031 [US1] Implement POST /api/auth/signup endpoint in `backend/routes/auth.py`
- [x] T032 [US1] Implement POST /api/auth/login endpoint in `backend/routes/auth.py`
- [x] T033 [US1] Add input validation to auth endpoints
- [x] T034 [US1] Handle duplicate email registration (return 409 Conflict)
- [x] T035 [US1] Handle invalid credentials (return 401 Unauthorized)
- [x] T036 [US1] Test auth signup functionality with valid credentials
- [x] T037 [US1] Test auth login functionality with valid credentials
- [x] T038 [US1] Test duplicate email handling
- [x] T039 [US1] Test invalid credentials handling

────────────────────────────────
## Phase 4: User Story 2 - Task Creation & Ownership (P1)
────────────────────────────────

### Goal
Allow authenticated users to create tasks with title, details, priority, and due date, with proper ownership enforcement.

### Independent Test Criteria
- POST /api/tasks returns 201 with new task containing owner id and timestamps when given valid JWT token and required fields
- POST /api/tasks returns 400 with validation detail when given missing or invalid fields

### Tasks

- [x] T040 [P] [US2] Create `backend/schemas/task.py` with Pydantic models: TaskBase, TaskCreate, TaskUpdate, TaskResponse
- [x] T041 [US2] Create `backend/routes/tasks.py` with task management endpoints
- [x] T042 [US2] Implement POST /api/tasks (create task) endpoint in `backend/routes/tasks.py`
- [x] T043 [US2] Enforce user ownership for task creation in `backend/routes/tasks.py`
- [x] T044 [US2] Validate required fields for task creation
- [x] T045 [US2] Set default values for status="todo" and priority="medium" if omitted
- [x] T046 [US2] Associate created task with authenticated user
- [x] T047 [US2] Return created task with unique ID and timestamps
- [x] T048 [US2] Test task creation with valid JWT token and required fields
- [x] T049 [US2] Test task creation with missing required fields (should return 400)
- [x] T050 [US2] Test task creation without authentication (should return 401)

────────────────────────────────
## Phase 5: User Story 3 - Task Browsing & Filtering (P2)
────────────────────────────────

### Goal
Allow users to view their tasks with filtering by status/priority and pagination.

### Independent Test Criteria
- GET /api/tasks?status=todo returns only TODO tasks for that user with total count metadata
- GET /api/tasks?limit=10&offset=20 returns the requested page along with has_next metadata

### Tasks

- [x] T051 [P] [US3] Implement GET /api/tasks (list tasks) endpoint in `backend/routes/tasks.py`
- [x] T052 [US3] Return only tasks owned by authenticated user in GET /api/tasks
- [x] T053 [US3] Implement filtering by status parameter in GET /api/tasks
- [x] T054 [US3] Implement filtering by priority parameter in GET /api/tasks
- [x] T055 [US3] Implement pagination with limit/offset in GET /api/tasks
- [x] T056 [US3] Implement sorting by created_at (default desc) in GET /api/tasks
- [x] T057 [US3] Add due_date_from and due_date_to filtering parameters to GET /api/tasks
- [x] T058 [US3] Return proper pagination metadata (total, limit, offset, has_next) in GET /api/tasks
- [x] T059 [US3] Test filtering by status parameter
- [x] T060 [US3] Test pagination with limit/offset parameters
- [x] T061 [US3] Test sorting functionality
- [x] T062 [US3] Test due date range filtering

────────────────────────────────
## Phase 6: User Story 4 - Task Completion & Updates (P2)
────────────────────────────────

### Goal
Allow users to update existing tasks including marking them as complete.

### Independent Test Criteria
- PATCH /api/tasks/{id} with status=done returns 200 and updated_at reflects the change when user owns the task
- PATCH /api/tasks/{id} returns 403 Forbidden when another user attempts to update

### Tasks

- [x] T063 [P] [US4] Implement GET /api/tasks/{task_id} (get single task) endpoint in `backend/routes/tasks.py`
- [x] T064 [US4] Implement PATCH /api/tasks/{task_id} (update task) endpoint in `backend/routes/tasks.py`
- [x] T065 [US4] Enforce user ownership for task retrieval in GET /api/tasks/{task_id}
- [x] T066 [US4] Enforce user ownership for task updates in PATCH /api/tasks/{task_id}
- [x] T067 [US4] Implement partial update functionality in PATCH /api/tasks/{task_id}
- [x] T068 [US4] Update updated_at timestamp when task is modified
- [x] T069 [US4] Test successful task update by task owner
- [x] T070 [US4] Test unauthorized access to another user's task (should return 403)
- [x] T071 [US4] Test partial update with subset of fields
- [x] T072 [US4] Test status update to mark task as completed

────────────────────────────────
## Phase 7: User Story 5 - Task Deletion (P3)
────────────────────────────────

### Goal
Allow users to delete their obsolete tasks.

### Independent Test Criteria
- DELETE /api/tasks/{id} returns 204 and subsequent GET returns 404 when user owns the task
- DELETE /api/tasks/{id} returns 403 Forbidden when user attempts to delete another user's task

### Tasks

- [x] T073 [P] [US5] Implement DELETE /api/tasks/{task_id} (delete task) endpoint in `backend/routes/tasks.py`
- [x] T074 [US5] Enforce user ownership for task deletion in DELETE /api/tasks/{task_id}
- [x] T075 [US5] Return 204 status on successful deletion
- [x] T076 [US5] Implement cascade delete for tasks when user is deleted
- [x] T077 [US5] Test successful task deletion by task owner
- [x] T078 [US5] Test unauthorized deletion of another user's task (should return 403)
- [x] T079 [US5] Test that deleted task is no longer accessible (should return 404)

────────────────────────────────
## Phase 8: Error Handling & Stability
────────────────────────────────

### Goal
Implement centralized error handling and normalize API responses for stability.

### Independent Test Criteria
All error conditions return consistent JSON format with proper HTTP status codes.

### Tasks

- [x] T080 [P] Create `backend/utils/errors.py` with custom exception classes
- [x] T081 [P] Implement TaskNotFoundError in `backend/utils/errors.py`
- [x] T082 [P] Implement UnauthorizedError in `backend/utils/errors.py`
- [x] T083 [P] Implement UserNotFoundError in `backend/utils/errors.py`
- [x] T084 [P] Implement DuplicateEmailError in `backend/utils/errors.py`
- [x] T085 Create consistent error response format following the spec
- [x] T086 Ensure all endpoints return JSON with proper structure
- [x] T087 Handle validation errors with Pydantic
- [x] T088 Add proper HTTP status codes for all responses
- [x] T089 Add basic logging for debugging while ensuring sensitive data is not logged
- [x] T090 Add comprehensive input validation for all endpoints
- [x] T091 Validate all query parameters across all endpoints
- [x] T092 Validate all path parameters across all endpoints
- [x] T093 Test error handling scenarios for all edge cases

────────────────────────────────
## Phase 9: Frontend Integration
────────────────────────────────

### Goal
Ensure the backend is properly configured for frontend integration with CORS and proper response formats.

### Independent Test Criteria
Frontend can successfully make API calls with proper CORS headers and receive expected JSON responses.

### Tasks

- [x] T094 Configure CORS middleware to allow frontend origin in `backend/main.py`
- [x] T095 Set FRONTEND_URL environment variable for CORS configuration
- [x] T096 Test CORS preflight requests for all endpoints
- [x] T097 Verify OPTIONS requests work properly
- [x] T098 Ensure response shapes match frontend needs across all endpoints
- [x] T099 Verify Authorization header usage works correctly
- [x] T100 Test API responses with frontend requirements
- [x] T101 Test authentication flow from frontend perspective
- [x] T102 Document API endpoints for frontend team
- [x] T103 Test API calls from frontend perspective with mock frontend

────────────────────────────────
## Phase 10: Testing & Validation
────────────────────────────────

### Goal
Validate all functionality through comprehensive testing and ensure success criteria are met.

### Independent Test Criteria
All acceptance scenarios pass automated integration tests and performance requirements are met.

### Tasks

- [x] T104 Write unit tests for authentication functions
- [x] T105 Write unit tests for JWT utilities
- [x] T106 Write unit tests for password hashing
- [x] T107 Write unit tests for database models
- [x] T108 Test auth flow end-to-end (signup and login)
- [x] T109 Test all CRUD operations for tasks
- [x] T110 Validate filtering and sorting functionality
- [x] T111 Test user ownership enforcement across all endpoints
- [x] T112 Test error handling scenarios for all endpoints
- [x] T113 Validate POST /api/auth/signup returns 201 + token; duplicate email → 409
- [x] T114 Validate POST /api/auth/login returns 200 + token; wrong password → 401
- [x] T115 Validate POST /api/tasks returns 201; missing title → 400
- [x] T116 Validate GET /api/tasks with filters returns filtered data + pagination metadata
- [x] T117 Validate GET /api/tasks/{id} owned vs not owned returns 200 vs 403
- [x] T118 Validate PATCH /api/tasks/{id} with partial payload returns 200 w/updated fields
- [x] T119 Validate DELETE /api/tasks/{id} returns 204 and follow-up 404
- [x] T120 Test expired token handling (should return 401)
- [x] T121 Test invalid UUID handling (should return 400)
- [x] T122 Test CORS Preflight - OPTIONS request responds with allowed origin/methods
- [x] T123 Test response times under typical load to ensure 95% complete within 300ms for signup
- [x] T124 Test authenticated task list requests to ensure they return within 200ms p95 (≤1k tasks)
- [x] T125 Verify 0% of unauthorized cross-user access attempts return data (all blocked with 403/401)
- [x] T126 Verify 100% of API responses conform to documented JSON shapes
- [x] T127 Confirm secrets (BETTER_AUTH_SECRET, DATABASE_URL) never appear in logs

────────────────────────────────
## Phase 11: Polish & Cross-Cutting Concerns
────────────────────────────────

### Goal
Finalize the implementation with any remaining polish and cross-cutting concerns.

### Independent Test Criteria
All functionality works as expected and the backend is ready for submission.

### Tasks

- [x] T128 Review and clean up code for consistency and readability
- [x] T129 Add any missing documentation or docstrings
- [x] T130 Perform final integration testing of all components together
- [x] T131 Verify all environment variables are properly configured
- [x] T132 Ensure all backend code resides under `/backend` directory as required
- [x] T133 Run complete test suite to verify all functionality
- [x] T134 Verify performance requirements are met
- [x] T135 Final validation that all success criteria are satisfied
- [x] T136 Prepare backend for submission and deployment