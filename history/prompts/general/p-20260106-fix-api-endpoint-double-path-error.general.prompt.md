---
id: p-20260106-fix-api-endpoint-double-path-error
title: Fix API Endpoint Double Path Error
stage: general
date: 2026-01-06
surface: agent
model: claude-sonnet-4-5-20250929
feature: none
branch: 001-phase2-backend-spec
user: unknown
command: manual-creation
labels: ["api", "configuration", "network-error", "bug-fix"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
  - C:/Q4 HAckathon 2 all phases/Phase 2 Hackathon 2/next.config.js
tests:
  - none
---

## Prompt

ui pr ye error arha h isko fix kro sahi sy Network error: Unable to connect to http://localhost:3000/api/api/auth/login. Is the backend running?

## Response snapshot

Fixed the network error by identifying and correcting the double /api/api path issue in the next.config.js file. The NEXT_PUBLIC_API_URL was defaulting to 'http://localhost:3000/api' instead of 'http://localhost:8000', which when combined with endpoint paths in the AuthContext created the double path issue.

## Outcome

- ✅ Impact: Fixed API endpoint configuration to eliminate double /api/api path, allowing successful authentication API calls
- 🧪 Tests: none
- 📁 Files: next.config.js (updated API URL default)
- 🔁 Next prompts: none
- 🧠 Reflection: The issue was a configuration mismatch between frontend and backend. The frontend was configured to use a base URL that already included '/api', then additional endpoint paths were appended, causing the double path issue.

## Evaluation notes (flywheel)

- Failure modes observed: The configuration inconsistency between next.config.js and AuthContext.tsx was causing the double path issue
- Graders run and results (PASS/FAIL): Not applicable
- Prompt variant (if applicable): Not applicable
- Next experiment (smallest change to try): Verify that backend is running on expected port (8000) and that all API endpoints work correctly