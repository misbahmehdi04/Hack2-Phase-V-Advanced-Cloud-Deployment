---
id: 007
title: Connect backend to Neon DB
stage: general
date: 2026-01-08
surface: agent
model: Claude Opus 4.5 (claude-opus-4-5-20251101)
feature: none
branch: 001-phase2-backend-spec
user: unknown
command: none
labels: ["database","neon","backend"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
 - C:\Q4 HAckathon 2 all phases\phase 2\Phase 2 Hackathon 2\.env
tests:
 - python backend/init_db.py
 - manual: POST /api/auth/login then GET /api/tasks/ via requests
---

## Prompt

acha ab isko neon db sy connect krna pryga ya krdiya tmny?

meny neon db ka url .env ki file me database url me save krdiya h

ruk q gye

## Response snapshot

- Confirmed backend was previously using SQLite (DATABASE_URL default `sqlite:///./todo_app.db`).
- Verified `.env` now contains a Neon Postgres connection string.
- Confirmed `backend.db` uses the Neon URL when environment is loaded before importing (`dotenv` works).
- Initialized Neon database schema and demo user via `backend/init_db.py`.
- Verified tables exist in Neon (`public.users`, `public.tasks`) and performed login + tasks list smoke test successfully.

Notes:
- The running uvicorn process needs a restart to pick up updated `.env` (otherwise it keeps the old sqlite engine).

## Outcome

- ✅ Impact: Backend is now connected to Neon Postgres when started with the updated `.env`.
- 🧪 Tests: init_db ran successfully; login + tasks list endpoint returned data.
- 📁 Files: `.env` updated by user.
- 🔁 Next prompts: Restart backend and confirm UI reads tasks from Neon.
- 🧠 Reflection: Engine is constructed at import-time in `backend/db.py`, so process restart is required after changing DATABASE_URL.

## Evaluation notes (flywheel)

- Failure modes observed: Backend process can keep old DB engine if not restarted after `.env` change.
- Graders run and results (PASS/FAIL): not run
- Prompt variant (if applicable): none
- Next experiment (smallest change to try): Restart uvicorn and re-login in browser to confirm tasks load.
