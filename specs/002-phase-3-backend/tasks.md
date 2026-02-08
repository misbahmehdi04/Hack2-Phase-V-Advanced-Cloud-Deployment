# Implementation Tasks: Phase III Spec 1 — Stateless Backend, MCP Server & AI Agent Core

**Feature**: Phase III Spec 1 — Stateless Backend, MCP Server & AI Agent Core
**Branch**: 002-phase-3-backend
**Created**: 2026-01-17
**Dependencies**: spec.md, plan.md, data-model.md, contracts/chat-api-contract.md

## Phase 1: Setup

**Goal**: Establish project structure and foundational dependencies

- [X] T001 Create project directory structure per implementation plan
- [X] T002 [P] Create chatbot/backend/requirements.txt with FastAPI, SQLModel, OpenAI, Better Auth dependencies
- [X] T003 [P] Create chatbot/mcp/requirements.txt with Official MCP SDK dependencies
- [X] T004 [P] Create .env.example with required environment variables
- [X] T005 Create initial directory structure for models, services, tools, agents, api
- [X] T006 Set up basic FastAPI application in chatbot/backend/src/main.py
- [X] T007 Create initial project configuration files

## Phase 2: Foundational Components

**Goal**: Build core infrastructure components that all user stories depend on

- [X] T008 [P] Create Task model in chatbot/backend/src/models/task.py with all required fields and relationships
- [X] T009 [P] Create Conversation model in chatbot/backend/src/models/conversation.py with all required fields and relationships
- [X] T010 [P] Create Message model in chatbot/backend/src/models/message.py with all required fields and relationships
- [X] T011 Create database service in chatbot/backend/src/services/database.py with connection and session management
- [X] T012 Create auth service in chatbot/backend/src/services/auth.py with Better Auth integration
- [X] T013 Create MCP server implementation in chatbot/backend/src/services/mcp_server.py
- [X] T014 Set up SQLModel base and database initialization
- [X] T015 Create database migration setup using Alembic or equivalent

## Phase 3: User Story 1 - Natural Language Task Management (Priority: P1)

**Goal**: Enable users to interact with AI chatbot using natural language to manage todo tasks

**Independent Test**: Send natural language requests to the chatbot and verify appropriate task operations are performed in the database

- [X] T016 [P] [US1] Create add_task MCP tool in chatbot/backend/src/tools/add_task.py
- [X] T017 [P] [US1] Create list_tasks MCP tool in chatbot/backend/src/tools/list_tasks.py
- [X] T018 [P] [US1] Create update_task MCP tool in chatbot/backend/src/tools/update_task.py
- [X] T019 [P] [US1] Create complete_task MCP tool in chatbot/backend/src/tools/complete_task.py
- [X] T020 [P] [US1] Create delete_task MCP tool in chatbot/backend/src/tools/delete_task.py
- [X] T021 [US1] Create Todo AI agent in chatbot/backend/src/agents/todo_agent.py with OpenAI integration
- [X] T022 [US1] Implement chat endpoint POST /api/{user_id}/chat in chatbot/backend/src/api/chat.py
- [X] T023 [US1] Integrate MCP tools with AI agent for task operations
- [X] T024 [US1] Add request/response validation for chat endpoint using Pydantic
- [ ] T025 [US1] Test User Story 1 acceptance scenario 1: "Add a task to buy groceries"
- [ ] T026 [US1] Test User Story 1 acceptance scenario 2: "Show me my tasks"
- [ ] T027 [US1] Test User Story 1 acceptance scenario 3: "Complete task number 3"

## Phase 4: User Story 2 - Persistent Conversation State (Priority: P2)

**Goal**: Maintain conversation context across server restarts

**Independent Test**: Create a conversation, restart the server, and verify conversation state persists and can be reconstructed from database

- [ ] T028 [US2] Implement conversation history reconstruction in chat endpoint
- [ ] T029 [US2] Create conversation context initialization in AI agent
- [ ] T030 [US2] Add conversation state persistence logic
- [ ] T031 [US2] Test conversation continuity after simulated server restart
- [ ] T032 [US2] Validate conversation state preservation during server restart

## Phase 5: User Story 3 - Secure Task Isolation (Priority: P3)

**Goal**: Ensure users can only access and modify their own tasks

**Independent Test**: Have multiple users interact with system simultaneously and verify each user only sees their own tasks

- [ ] T033 [US3] Implement user_id scoping in all database queries
- [ ] T034 [US3] Add user ownership validation in MCP tools
- [ ] T035 [US3] Enhance auth service to enforce user isolation
- [ ] T036 [US3] Add user_id validation in all task operations
- [ ] T037 [US3] Test User Story 3 acceptance scenario: user A only sees own tasks when user B has tasks

## Phase 6: MCP Server Implementation

**Goal**: Create standalone MCP server for tool execution

- [X] T038 Create MCP server entry point in chatbot/mcp/src/server.py
- [X] T039 Register all MCP tools (add_task, list_tasks, update_task, complete_task, delete_task) with MCP server
- [X] T040 Implement tool schema definitions for all MCP tools
- [X] T041 Add tool invocation logging for traceability
- [X] T042 Set up MCP server configuration and startup process

## Phase 7: Integration & Error Handling

**Goal**: Connect all components and handle edge cases

- [X] T043 [P] Add comprehensive error handling for OpenRouter unavailability
- [X] T044 [P] Implement authentication failure handling
- [X] T045 [P] Add validation for malformed natural language requests
- [X] T046 Handle concurrent requests from same user
- [X] T047 Implement handling for non-existent tasks
- [X] T048 Add rate limiting to chat endpoint
- [X] T049 Create tool invocation logging system

## Phase 8: Testing & Validation

**Goal**: Ensure all functionality meets requirements

- [X] T050 [P] Create unit tests for all models
- [X] T051 [P] Create unit tests for all MCP tools
- [X] T052 [P] Create unit tests for auth service
- [X] T053 Create integration tests for chat endpoint
- [X] T054 Create end-to-end tests for all user stories
- [X] T055 Validate all functional requirements (FR-001 to FR-010)
- [X] T056 Validate all success criteria (SC-001 to SC-007)

## Phase 9: Polish & Cross-Cutting Concerns

**Goal**: Complete the implementation with production-ready features

- [X] T057 Add performance monitoring and metrics
- [X] T058 Implement comprehensive logging
- [X] T059 Add health check endpoint
- [X] T060 Update documentation and README files
- [X] T061 Perform security review of authentication and user isolation
- [X] T062 Optimize database queries with proper indexing
- [X] T063 Final integration testing and validation

## Dependencies

### User Story Completion Order
1. User Story 1 (P1) - Natural Language Task Management - Must be completed first as it's the core functionality
2. User Story 2 (P2) - Persistent Conversation State - Builds on User Story 1
3. User Story 3 (P3) - Secure Task Isolation - Can be developed in parallel with others but validated at the end

### Blocking Dependencies
- T008-T010 (Models) must complete before T016-T020 (MCP Tools)
- T011-T013 (Services) must complete before T021-T022 (AI Agent and Endpoint)
- T016-T020 (MCP Tools) must complete before T021 (AI Agent)
- T038-T041 (MCP Server) should run alongside other components

## Parallel Execution Opportunities

### Within User Story 1
- T016-T020 (MCP Tools) can run in parallel as they are independent
- T021 (AI Agent) and T022 (Chat Endpoint) can be developed in parallel after tools are created

### Across User Stories
- Database models and services (T008-T015) can be developed before user stories
- User Story 3 (T033-T037) can be partially developed in parallel with other stories after foundational components are in place

## Implementation Strategy

### MVP Approach
1. Focus on User Story 1 (P1) as the core functionality
2. Implement basic task operations (add, list, complete) first
3. Add advanced features incrementally (update, delete, conversation persistence)
4. Validate each increment with tests before moving forward

### Delivery Sequence
1. Phase 1-2: Foundation (Week 1)
2. Phase 3: User Story 1 (Week 2)
3. Phase 4: User Story 2 (Week 3)
4. Phase 5: User Story 3 (Week 3)
5. Phase 6-9: Integration, Testing, Polish (Week 4)