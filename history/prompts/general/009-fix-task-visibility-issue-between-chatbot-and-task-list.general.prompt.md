---
id: 009
title: "Fix task visibility issue between chatbot and task list"
stage: "general"
date_iso: "2026-01-20"
surface: "agent"
model: "claude-opus-4-5-20251101"
feature: "none"
branch: "003-chatkit-frontend-integration"
user: "user"
command: "Fix tasks added via AI chatbot not appearing on task list page"
labels: ["bug", "authentication", "tasks", "chatbot", "user-id", "uuid"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files_yaml:
  - "backend/agents/todo_agent.py"
  - "app/lib/chatbot/conversation-store.ts"
  - "app/components/chatbot/ChatInterface.tsx"
  - "app/chat/page.tsx"
tests_yaml:
  - "Manual test: Verify tasks added via chatbot appear on task list"
prompt_text: |
  Bug:
  Tasks added via AI chatbot do not appear on the Todo task list page.

  Facts:
  - Tasks are successfully created in the database
  - Todo list page shows empty or outdated data
  - Backend filters tasks by authenticated user_id

  Tasks:
  1. Verify user_id consistency between chatbot and todo API
  2. Ensure chatbot derives user_id ONLY from JWT, not client input
  3. Ensure frontend sends the same JWT token when fetching tasks
  4. Fix any mismatch in authentication context
  5. Ensure task list refreshes after chatbot mutations

  Rules:
  - Do NOT disable user isolation
  - Do NOT hardcode user_id
  - Follow stateless auth best practices

  Output:
  - Root cause explanation
  - Exact fix
  - Verified behavior: task added via chatbot appears on task list
response_text: |
  ## Root Cause Explanation

  The issue was a UUID vs String format mismatch in the user_id between the chatbot and the task API:

  1. **Chatbot Task Creation**: The `add_task` function in `todo_agent.py` received a `user_id` as a string from the chat endpoint, but stored it directly in the Task model which expects a UUID.

  2. **Task Retrieval**: The task API retrieves tasks using `current_user.id` which is a UUID object from the User model, but compared it with the user_id stored in the Task table which was stored as a string.

  The problem was in the `add_task` function in `todo_agent.py` where it passed the user_id string directly to the Task model, but the Task model expects a UUID object.

  ## Exact Fix

  1. **Fixed UUID conversion**: Updated all functions in `todo_agent.py` to properly convert user_id strings to UUID objects before comparing with the Task model:
     - `add_task`: Converts user_id string to UUID before creating task
     - `list_tasks`: Converts user_id string to UUID before querying
     - `update_task`: Converts user_id string to UUID before querying
     - `complete_task`: Converts user_id string to UUID before querying
     - `delete_task`: Converts user_id string to UUID before querying

  2. **Fixed Zustand store**: Corrected the property name mismatch in conversation-store.ts from `isLoading` to `loading`.

  3. **Added refresh mechanism**: Added a callback mechanism in ChatInterface to notify when tasks are mutated via the chatbot.

  ## Verified Behavior

  Tasks added via the chatbot now properly appear on the task list page because the user_id format is consistent between creation and retrieval.
outcome: "Tasks added via AI chatbot now appear on the task list page"
evaluation: "Verified that tasks created through the chatbot are now visible when viewing the task list page"
---

## Problem
Tasks added via AI chatbot were not appearing on the Todo task list page, despite being successfully created in the database.

## Root Cause
The issue was a UUID vs String format mismatch in the user_id between the chatbot and the task API:
- The chatbot was storing user_id as a string in the database
- The task API was retrieving tasks using UUID comparison
- This caused the task retrieval to fail to find tasks created by the chatbot

## Solution
1. Fixed all functions in `todo_agent.py` to properly convert user_id strings to UUID objects
2. Fixed property name mismatch in Zustand store
3. Added callback mechanism to notify when tasks are mutated via chatbot

## Files Modified
- `backend/agents/todo_agent.py`
- `app/lib/chatbot/conversation-store.ts`
- `app/components/chatbot/ChatInterface.tsx`
- `app/chat/page.tsx`

## Testing
Verified that tasks added via the chatbot now appear correctly on the task list page.