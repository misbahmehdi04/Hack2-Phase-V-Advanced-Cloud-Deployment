---
id: "005"
title: "Fix authentication flow"
stage: "implement"
date: "2026-01-05"
surface: "agent"
model: "claude-sonnet-4-5-20250929"
feature: "none"
branch: "001-phase2-backend-spec"
user: "Human"
command: "sp.implement"
labels: ["authentication","frontend","jwt","fastapi"]
links:
  spec: "null"
  ticket: "null"
  adr: "null"
  pr: "null"
files:
  - "app/context/AuthContext.tsx"
  - "app/page.tsx"
  - "app/tasks/page.tsx"
  - "app/lib/api.ts"
  - "lib/api.ts"
  - "backend/routes/auth.py"
tests: []
---

## Prompt

Fix the authentication flow so that users can successfully sign in and access the task management UI after login.

Context:
- Frontend: Next.js 14 (App Router) + Tailwind CSS
- Backend: FastAPI with JWT-based authentication
- Login API returns a JWT token on success
- UI renders correctly, but login does not complete
- After clicking "Sign In", user remains on login page

Problem Statement:
The frontend is not completing the authentication flow after a successful login.
Either the token is not stored, the redirect is missing, or authenticated state
is not being recognized.

Your Task:

1. Verify Login API Call
   - Ensure the sign-in form submits to the correct backend endpoint
   - Confirm request body matches backend expectations (email + password)
   - Handle success and error responses explicitly

2. Token Handling (CRITICAL)
   On successful login:
   - Extract JWT token from response
   - Store token securely:
     - Prefer `localStorage` or `cookies` (consistent with project setup)
   - Persist authentication state across page reloads

3. Redirect After Login (CRITICAL)
   - Immediately redirect user to the task dashboard after successful login
   - Example routes:
     - `/tasks`
     - `/dashboard`
   - Do NOT keep user on `/login` once authenticated

4. Auth State Management
   - Implement a centralized auth state check:
     - `isAuthenticated = token exists && token valid`
   - On app load:
     - If token exists → allow protected routes
     - If no token → redirect to `/login`

5. Protected Routes
   - Protect task pages so they:
     - Render only when authenticated
     - Redirect unauthenticated users to login
   - Do NOT hide UI silently — enforce routing logic

6. API Authorization Headers
   - Ensure all task-related API requests include:
     ```
     Authorization: Bearer <JWT_TOKEN>
     ```
   - Centralize this logic in an API client or fetch wrapper

7. Error Handling & Feedback
   - Show user-friendly error messages:
     - Invalid credentials
     - Token expired
   - Do NOT fail silently

## Response snapshot

Implemented complete authentication flow fix:

1. **Updated AuthContext** (`app/context/AuthContext.tsx`):
   - Changed API endpoint from `/api/auth` to FastAPI backend at `http://localhost:8000/api/auth/login`
   - Added token validation with `/api/auth/me` endpoint
   - Properly stores JWT token in localStorage
   - Added `loading` state to prevent race conditions
   - Redirects to `/tasks` on successful login

2. **Added /me endpoint** (`backend/routes/auth.py`):
   - New `GET /api/auth/me` endpoint to validate tokens and fetch user info
   - Uses `get_current_user` dependency for authentication

3. **Fixed home page race condition** (`app/page.tsx`):
   - Added `loading` state check to prevent premature redirects
   - Only redirects after auth state is fully determined

4. **Updated tasks page** (`app/tasks/page.tsx`):
   - Uses centralized API client for task operations
   - Proper auth check with redirect to login if not authenticated
   - Added user info display and logout button in header
   - Handles session expiry gracefully

5. **Created API client** (`app/lib/api.ts`):
   - Centralized auth header handling with `Bearer <token>` format
   - All task-related requests include Authorization header
   - Error handling for 401 (session expired) redirects to login
   - Configurable API base URL via `NEXT_PUBLIC_API_URL`

6. **Updated existing API client** (`lib/api.ts`):
   - Changed API base URL to FastAPI backend
   - Updated endpoints to use `/api/tasks` paths
   - Fixed HTTP method for update (PATCH instead of PUT)
   - Added handling for PaginatedResponse format

## Outcome

- ✅ Impact: Fixed authentication flow enabling users to login and access task management UI with proper redirects and protected routes
- 🧪 Tests: No tests added
- 📁 Files: 6 files modified/created
- 🔁 Next prompts: None
- 🧠 Reflection: Key issue was frontend calling Next.js mock API instead of FastAPI backend. Fixed by updating all API clients to use `http://localhost:8000` base URL and proper endpoint paths.
