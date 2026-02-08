---
id: 002
title: task decomposition skill
stage: general
date: 2026-01-04
surface: agent
model: claude-sonnet-4-5-20250929
feature: none
branch: master
user: user
command: none
labels: ["skills","planning"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
 - .claude/skills/task-decomposition.md
 - .claude/skills/next js/skill.md
 - history/prompts/general/001-create-next-js-skill.general.prompt.md
 - history/prompts/general/002-task-decomposition-skill.general.prompt.md
tests:
 - none
---

## Prompt

Task Decomposition Skill

File Path

.claude/skills/task-decomposition.md


Description
High-level user requests ko chhote, actionable sub-tasks mein break karta hai (specs, backend, frontend, testing). Ye skill ensure karti hai ke koi bhi feature bina planning ke implement na ho.

Used by

Todo App Orchestrator Agent

## Response snapshot

Created/updated `.claude/skills/task-decomposition.md` with the requested Hindi description and usage note.

## Outcome

- ✅ Impact: Added Task Decomposition skill description
- 🧪 Tests: not run (not applicable)
- 📁 Files: .claude/skills/task-decomposition.md updated
- 🔁 Next prompts: none
- 🧠 Reflection: Straightforward documentation addition

## Evaluation notes (flywheel)

- Failure modes observed: none
- Graders run and results (PASS/FAIL): none
- Prompt variant (if applicable): none
- Next experiment (smallest change to try): none
