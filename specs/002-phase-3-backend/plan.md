# Implementation Plan: Phase III Spec 1 — Stateless Backend, MCP Server & AI Agent Core

**Branch**: `002-phase-3-backend` | **Date**: 2026-01-17 | **Spec**: specs/002-phase-3-backend/spec.md
**Input**: Feature specification from `/specs/[###-feature-name]/spec.md`

**Note**: This template is filled in by the `/sp.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

Implementation of a stateless backend system for a Todo AI Chatbot using FastAPI, MCP server, and OpenRouter integration. The system will support natural language task management through MCP tools (add_task, list_tasks, update_task, complete_task, delete_task) while maintaining persistent conversation state in Neon PostgreSQL. Authentication is handled via Better Auth with user isolation enforced at both API and database levels.

## Technical Context

**Language/Version**: Python 3.11
**Primary Dependencies**: FastAPI, SQLModel, Better Auth, OpenAI Agents SDK, Official MCP SDK, Neon PostgreSQL
**Storage**: Neon PostgreSQL with SQLModel ORM
**Testing**: pytest for backend and MCP tool testing
**Target Platform**: Linux server (cloud deployment)
**Project Type**: Web application with backend and MCP components
**Performance Goals**: Support 1000 concurrent users with sub-second response times
**Constraints**: Fully stateless architecture with no in-memory session storage, all data persisted to database
**Scale/Scope**: Multi-tenant SaaS with user isolation, horizontal scalability

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Agent-Oriented Architecture**: Development will leverage predefined agents (api-backend-architect, database-schema-engineer, auth-hardening-engineer, fullstack-integration-orchestrator) as specified in constitution
- **Stateless Backend**: Backend will remain stateless with persistent conversation state in database, meeting constitution requirement
- **MCP-Based Tool Execution**: System will expose only the specified tools (add_task, list_tasks, update_task, complete_task, delete_task) via MCP SDK
- **Security & User Isolation**: Better Auth will be used for authentication with user_id scoping at database and API levels
- **AI & Model Standards**: All LLM calls will be routed through OpenRouter exclusively
- **Professional Delegation**: Tasks will be executed using defined skills from `/skills` directory
- **Zero Manual Coding**: Implementation will follow Agentic Dev Stack workflow without manual code edits

## Project Structure

### Documentation (this feature)
```text
specs/002-phase-3-backend/
├── plan.md              # This file (/sp.plan command output)
├── research.md          # Phase 0 output (/sp.plan command)
├── data-model.md        # Phase 1 output (/sp.plan command)
├── quickstart.md        # Phase 1 output (/sp.plan command)
├── contracts/           # Phase 1 output (/sp.plan command)
└── tasks.md             # Phase 2 output (/sp.tasks command - NOT created by /sp.plan)
```

### Source Code (repository root)
```text
chatbot/
├── backend/
│   ├── src/
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── task.py          # Task model with user_id, title, description, completed status
│   │   │   ├── conversation.py  # Conversation model with user_id, timestamps
│   │   │   └── message.py       # Message model with conversation_id, role, content, timestamp
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── database.py      # Database connection and session management
│   │   │   ├── auth.py          # Better Auth integration
│   │   │   └── mcp_server.py    # MCP server implementation
│   │   ├── tools/
│   │   │   ├── __init__.py
│   │   │   ├── add_task.py      # MCP tool for adding tasks
│   │   │   ├── list_tasks.py    # MCP tool for listing tasks
│   │   │   ├── update_task.py   # MCP tool for updating tasks
│   │   │   ├── complete_task.py # MCP tool for completing tasks
│   │   │   └── delete_task.py   # MCP tool for deleting tasks
│   │   ├── agents/
│   │   │   ├── __init__.py
│   │   │   └── todo_agent.py    # AI agent logic using OpenAI Agents SDK
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   └── chat.py          # Single chat endpoint POST /api/{user_id}/chat
│   │   └── main.py              # FastAPI application entry point
│   ├── tests/
│   │   ├── unit/
│   │   ├── integration/
│   │   └── mcp/
│   └── requirements.txt
├── mcp/
│   ├── src/
│   │   ├── server.py            # MCP server implementation
│   │   └── tools/
│   │       └── __init__.py
│   └── requirements.txt
└── .env.example
```

**Structure Decision**: Web application structure with dedicated backend for the AI chatbot functionality, following the constitution's requirement for Phase III code to exist under `/chatbot` directory. The backend implements the stateless architecture with MCP server and AI agent integration.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| N/A | N/A | N/A |