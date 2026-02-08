---
id: 001
title: "Update constitution for Phase III AI Chatbot"
stage: constitution
date_iso: 2026-01-17
surface: agent
model: claude-opus-4-5-20251101
feature: "none"
branch: 001-phase2-backend-spec
user: user
command: "/sp.constitution"
labels:
  - constitution
  - phase3
  - ai-chatbot
  - mcp
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files_yaml:
  - ".specify/memory/constitution.md"
tests_yaml:
  - "None"
---

# Prompt Text
```text
/sp.constitution

Project: Todo AI Chatbot (Phase III) — MCP-Based Stateless Conversational System

Core principles:
- Spec-driven development using Spec-Kit Plus
- Agent-oriented architecture with clearly defined responsibilities
- Stateless backend with persistent database-backed conversation state
- Tool-based AI execution via MCP (Model Context Protocol)
- Professional delegation using predefined agents and skills
- Security, correctness, and user isolation as non-negotiable standards
- Zero manual coding (all implementation via Claude Code)

Scope definition:
- This constitution applies exclusively to Phase III (AI Chatbot)
- All chatbot-related code MUST reside under a dedicated `/chatbot` directory
- Existing Phase I & II code must remain untouched unless explicitly required for integration

Technology & architecture standards:
- Frontend: OpenAI ChatKit
- Backend: Python FastAPI
- AI Framework: OpenAI Agents SDK
- Model Provider: OpenRouter (OpenAI-compatible API)
- Tool Layer: Official MCP SDK
- ORM: SQLModel
- Database: Neon Serverless PostgreSQL
- Authentication: Better Auth (authenticated user context required)

Agent utilization standards:
- Development MUST leverage predefined agents from `/agents`
- Agents must operate strictly within their documented responsibilities
- Key agents include (but are not limited to):
  - api-backend-architect
  - database-schema-engineer
  - auth-hardening-engineer
  - fullstack-integration-orchestrator
  - todo-orchestrator
  - specification-architect
  - quality-integration-engineer
- No agent may perform tasks outside its defined scope
- Cross-agent coordination must be explicit and reviewable

Skill utilization standards:
- Tasks MUST be executed using skills from `/skills`
- Relevant skills include:
  - agent-delegation
  - task-decomposition
  - workflow-sequencing
  - context7-documentation-retrieval
  - rest-api-implementation
  - database-schema-design
  - acceptance-criteria-definition
  - sp.constitution / sp.specify / sp.plan
- Skills must be applied deliberately, not implicitly
- Skill usage must align with the current Agentic Dev Stack phase

AI & model standards:
- All LLM calls MUST be routed through OpenRouter
- No hardcoded API keys or model names
- Model configuration must be environment-driven
- AI agents must not directly access the database
- All task mutations must occur through MCP tools only

MCP standards:
- MCP server must expose ONLY the following tools:
  - add_task
  - list_tasks
  - update_task
  - complete_task
  - delete_task
- MCP tools must be stateless
- All state changes must persist to the database
- Tool input/output schemas must be strictly enforced
- MCP server must be independently testable and auditable

Chatbot API standards:
- Single stateless endpoint:
  POST /api/{user_id}/chat
- No in-memory session storage permitted
- Conversation history must be reconstructed from the database per request
- User messages, assistant responses, and tool calls must be persisted
- Tool invocation logs must be traceable for debugging and review

Database standards:
- Required models:
  - Task
  - Conversation
  - Message
- All records must be scoped by authenticated user_id
- Conversation continuity must survive server restarts
- No cross-user data leakage permitted

Security standards:
- All chatbot requests require authenticated user context
- User identity must be derived from Better Auth, not client input
- OpenRouter API keys stored only in environment variables
- Secrets must never be committed to version control
- MCP tools must enforce user ownership checks internally

Process constraints:
- Agentic Dev Stack workflow is mandatory:
  1. sp.constitution
  2. sp.specify
  3. sp.plan
  4. sp.tasks
  5. sp.implement
- No phase may be skipped
- No manual code edits or hot fixes
- Any scope change requires spec updates
- Each spec must be independently reviewable

Folder & organization constraints:
- All Phase III code must exist under:
  /chatbot
    /frontend
    /backend
    /agents
    /mcp
    /specs
```

# Response Text
Updated the constitution file at `.specify/memory/constitution.md` to reflect the requirements for Phase III AI Chatbot instead of Phase II Full-Stack Todo App. The new constitution includes all the specified principles for the AI Chatbot project, including spec-driven development, agent-oriented architecture, stateless backend, MCP-based tool execution, security standards, and professional delegation. The technical standards now cover backend requirements, database standards, AI & model standards, MCP standards, chatbot API standards, agent utilization standards, and skill utilization standards as specified.

# Outcome
Successfully updated the project constitution to align with Phase III requirements for the AI Chatbot project.

# Evaluation
The updated constitution accurately reflects all the requirements specified in the user's input, including all core principles, technical standards, and governance guidelines for the Phase III AI Chatbot project.