# Phase-2 Backend Implementation Plan

## Overview
This document outlines the step-by-step implementation plan for the Phase-2 Todo App backend based on the approved specification. The backend will be built using FastAPI, SQLModel, PostgreSQL (Neon), and Better Auth for JWT-based authentication.

## Project Structure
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

## Environment Configuration
- BETTER_AUTH_SECRET="krMjmGueZJA6RfmXKUdsHce9Xjj9CmyV"
- DATABASE_URL="postgresql://neondb_owner:npg_BMb2mgyAwRW7@ep-mute-term-a7baiyrm-pooler.ap-southeast-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
- FRONTEND_URL="http://localhost:3000" (for development)

────────────────────────────────
## PHASE 1 — Backend Foundation Setup
────────────────────────────────

### 1.1 Create Backend Directory Structure
- [ ] Create `/backend` directory at project root
- [ ] Create subdirectories: `routes/`, `auth/`, `schemas/`, `utils/`
- [ ] Initialize Python packages with `__init__.py` files

### 1.2 Set up Python Virtual Environment
- [ ] Create virtual environment: `python -m venv venv`
- [ ] Activate virtual environment: `source venv/bin/activate` (Linux/Mac) or `venv\Scripts\activate` (Windows)
- [ ] Create requirements.txt with dependencies:
  - fastapi
  - uvicorn[standard]
  - sqlmodel
  - psycopg2-binary
  - python-jose[cryptography]
  - passlib[bcrypt]
  - python-multipart
  - python-dotenv

### 1.3 Install Dependencies
- [ ] Run `pip install -r requirements.txt`
- [ ] Verify all dependencies are installed correctly

### 1.4 Create Basic FastAPI Application
- [ ] Create basic `main.py` with FastAPI app initialization
- [ ] Add CORS middleware configuration
- [ ] Set up basic route structure
- [ ] Test basic application startup

**Agent**: Backend Developer Agent
**Skills**: Backend setup skill

────────────────────────────────
## PHASE 2 — Database & Models
────────────────────────────────

### 2.1 Create Database Connection Layer
- [ ] Create `db.py` with database engine and session setup
- [ ] Implement database connection using SQLModel
- [ ] Add function to create database tables
- [ ] Add session dependency function

### 2.2 Define SQLModel Models
- [ ] Create `models.py` with User model:
  - id: UUID (primary key)
  - email: str (unique, indexed)
  - password_hash: str
  - name: Optional[str]
  - created_at: datetime
  - updated_at: datetime
- [ ] Create Task model:
  - id: UUID (primary key)
  - title: str
  - description: Optional[str]
  - status: str (default "todo", indexed)
  - priority: str (default "medium", indexed)
  - due_date: Optional[datetime] (indexed)
  - created_at: datetime (indexed)
  - updated_at: datetime
  - user_id: UUID (foreign key to User, cascade delete)
- [ ] Define relationships between User and Task models
- [ ] Add proper indexes as specified in the spec

### 2.3 Database Initialization
- [ ] Implement function to create all tables
- [ ] Add database initialization to application startup
- [ ] Test database connection

**Agent**: Database Manager Agent
**Skills**: Database schema skill

────────────────────────────────
## PHASE 3 — Authentication Implementation
────────────────────────────────

### 3.1 JWT Utilities
- [ ] Create `auth/jwt.py` with JWT token creation and verification functions
- [ ] Implement `create_access_token` function with 24-hour expiration
- [ ] Implement `verify_token` function to validate JWT tokens
- [ ] Use BETTER_AUTH_SECRET from environment variables

### 3.2 Password Management
- [ ] Create `auth/passwords.py` with password hashing functions
- [ ] Implement `hash_password` using bcrypt
- [ ] Implement `verify_password` to check password against hash
- [ ] Test password hashing functionality

### 3.3 Authentication Dependencies
- [ ] Create `auth/dependencies.py` with authentication dependency
- [ ] Implement `get_current_user` dependency function
- [ ] Use HTTP Bearer security scheme
- [ ] Ensure proper error handling for invalid tokens

### 3.4 Authentication Routes
- [ ] Create `routes/auth.py` with authentication endpoints
- [ ] Implement POST /api/auth/signup endpoint
- [ ] Implement POST /api/auth/login endpoint
- [ ] Validate user input and return appropriate responses
- [ ] Handle duplicate email registration (return 409 Conflict)
- [ ] Handle invalid credentials (return 401 Unauthorized)

**Agent**: Authentication Specialist Agent
**Skills**: Auth implementation skill

────────────────────────────────
## PHASE 4 — Task Management APIs
────────────────────────────────

### 4.1 Define Task Schemas
- [ ] Create `schemas/task.py` with Pydantic models:
  - TaskBase: Common fields for Task
  - TaskCreate: For creating new tasks
  - TaskUpdate: For updating tasks (all fields optional)
  - TaskResponse: For API responses

### 4.2 Implement Task Routes
- [ ] Create `routes/tasks.py` with task management endpoints
- [ ] Implement POST /api/tasks (create task)
- [ ] Implement GET /api/tasks (list tasks with filters/pagination)
- [ ] Implement GET /api/tasks/{task_id} (get single task)
- [ ] Implement PATCH /api/tasks/{task_id} (update task)
- [ ] Implement DELETE /api/tasks/{task_id} (delete task)

### 4.3 Task Business Logic
- [ ] Enforce user ownership for all task operations
- [ ] Implement filtering by status and priority
- [ ] Implement pagination with limit/offset
- [ ] Implement sorting by created_at, due_date, or priority
- [ ] Validate all request parameters
- [ ] Handle edge cases (invalid UUID, unauthorized access, etc.)

### 4.4 Task Response Format
- [ ] Ensure consistent response format for all endpoints
- [ ] Include proper metadata for pagination
- [ ] Return appropriate HTTP status codes
- [ ] Test all task operations

**Agent**: Backend Developer Agent
**Skills**: API Design Skill

────────────────────────────────
## PHASE 5 — Error Handling & Stability
────────────────────────────────

### 5.1 Centralize Error Handling
- [ ] Create `utils/errors.py` with custom exception classes
- [ ] Implement TaskNotFoundError
- [ ] Implement UnauthorizedError
- [ ] Implement UserNotFoundError
- [ ] Implement DuplicateEmailError

### 5.2 Normalize API Responses
- [ ] Create consistent error response format
- [ ] Ensure all endpoints return JSON with proper structure
- [ ] Handle validation errors with Pydantic
- [ ] Add proper HTTP status codes for all responses

### 5.3 Add Logging
- [ ] Add basic logging for debugging
- [ ] Ensure sensitive data (passwords, tokens) are not logged
- [ ] Add request logging for debugging purposes
- [ ] Test error handling scenarios

### 5.4 Input Validation
- [ ] Add comprehensive input validation
- [ ] Validate all query parameters
- [ ] Validate all path parameters
- [ ] Test edge cases and invalid inputs

**Agent**: Backend Integration Agent
**Skills**: Error Handling Skill

────────────────────────────────
## PHASE 6 — Frontend Integration
────────────────────────────────

### 6.1 Enable CORS Configuration
- [ ] Configure CORS middleware to allow frontend origin
- [ ] Set FRONTEND_URL environment variable
- [ ] Test CORS preflight requests
- [ ] Verify OPTIONS requests work properly

### 6.2 API Response Compatibility
- [ ] Ensure response shapes match frontend needs
- [ ] Verify Authorization header usage
- [ ] Test API responses with frontend requirements
- [ ] Document API endpoints for frontend team

### 6.3 Frontend Integration Testing
- [ ] Test API calls from frontend perspective
- [ ] Verify all endpoints work with frontend-style requests
- [ ] Ensure JSON responses are properly structured
- [ ] Test authentication flow from frontend perspective

**Agent**: Backend Integration Agent
**Skills**: Frontend Compatibility Skill

────────────────────────────────
## PHASE 7 — Testing & Validation
────────────────────────────────

### 7.1 Unit Testing
- [ ] Write unit tests for authentication functions
- [ ] Write unit tests for JWT utilities
- [ ] Write unit tests for password hashing
- [ ] Write unit tests for database models

### 7.2 Integration Testing
- [ ] Test auth flow end-to-end (signup and login)
- [ ] Test all CRUD operations for tasks
- [ ] Validate filtering and sorting functionality
- [ ] Test user ownership enforcement
- [ ] Test error handling scenarios

### 7.3 Acceptance Testing
- [ ] Validate all acceptance scenarios from spec:
  - POST /api/auth/signup → expect 201 + token; duplicate email → 409
  - POST /api/auth/login → expect 200 + token; wrong password → 401
  - POST /api/tasks → expect 201; missing title → 400
  - GET /api/tasks with filters → expect filtered data + pagination metadata
  - GET /api/tasks/{id} owned vs not owned → 200 vs 403
  - PATCH /api/tasks/{id} with partial payload → 200 w/updated fields
  - DELETE /api/tasks/{id} → 204 and follow-up 404
  - Expired token → 401
  - Invalid UUID → 400
  - CORS Preflight → OPTIONS request responds with allowed origin/methods

### 7.4 Performance Validation
- [ ] Test response times under typical load
- [ ] Validate 95% of requests complete within required timeframes
- [ ] Test with up to 1k tasks per user
- [ ] Verify database connection pooling works correctly

**Agent**: Tester & Integrator Agent
**Skills**: QA Validation Skill

────────────────────────────────
## FINAL OUTCOME
────────────────────────────────

Upon completion of this implementation plan, the following deliverables will be achieved:

- [ ] Clean `/backend` folder with structured, well-organized code
- [ ] Secure authentication system with JWT token handling
- [ ] Fully functional task CRUD APIs with ownership enforcement
- [ ] Proper filtering, sorting, and pagination for tasks
- [ ] Successful frontend-backend integration with CORS support
- [ ] Comprehensive error handling and validation
- [ ] Complete test coverage for all functionality
- [ ] Phase-2 backend ready for submission and deployment

## Success Criteria Verification
- [ ] 95% of signup requests complete within 300 ms under typical load
- [ ] Authenticated task list requests (≤1k tasks) return within 200 ms p95
- [ ] 0% of unauthorized cross-user access attempts return data (all blocked with 403/401)
- [ ] 100% of API responses conform to documented JSON shapes
- [ ] All acceptance scenarios (Stories 1–5) pass automated integration tests
- [ ] Secrets (BETTER_AUTH_SECRET, DATABASE_URL) never appear in logs or repo history

## Next Steps
1. Begin implementation with Phase 1: Backend Foundation Setup
2. Follow the phased approach sequentially
3. Conduct regular validation checkpoints
4. Update the specification if needed based on implementation findings
5. Prepare for the next phase of development after successful completion