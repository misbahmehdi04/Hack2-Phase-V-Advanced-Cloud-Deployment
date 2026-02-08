# Research Document: Phase III Backend Implementation

## Technology Decisions

### Decision: MCP SDK Integration Approach
**Rationale**: The Official MCP SDK will be integrated as a standalone server component that communicates with the FastAPI backend. This approach ensures separation of concerns between the AI agent logic and the web API, allowing for independent scaling and maintenance.
**Alternatives considered**: Direct integration within FastAPI app vs. separate MCP server process. Separate server was chosen to maintain clean architecture and allow for MCP-specific optimizations.

### Decision: Database Connection Strategy
**Rationale**: Using SQLModel with async SQLAlchemy for database operations to match FastAPI's async nature. Neon PostgreSQL will be accessed via connection pooling for optimal performance in serverless environment.
**Alternatives considered**: Synchronous connections vs. async connections, raw SQL vs. ORM vs. SQLModel. SQLModel was selected for its balance of safety and flexibility with Pydantic compatibility.

### Decision: Authentication Method
**Rationale**: Better Auth integration will be implemented using middleware to extract user context from JWT tokens. This provides secure, standardized authentication that integrates well with the existing auth system.
**Alternatives considered**: Custom JWT implementation vs. Better Auth vs. OAuth2. Better Auth was selected to maintain consistency with existing auth infrastructure.

### Decision: AI Agent Configuration
**Rationale**: OpenAI Agents SDK will be configured to use OpenRouter as the LLM gateway, with specific instructions for tool selection and natural language processing. The agent will be stateless, relying on the database for conversation context.
**Alternatives considered**: OpenAI native API vs. OpenRouter vs. other providers. OpenRouter was selected as required by the specification.

### Decision: Conversation State Reconstruction
**Rationale**: Each request to the chat endpoint will reconstruct the conversation history from the database, ensuring stateless operation while maintaining context. This involves fetching recent messages and building the agent's context dynamically.
**Alternatives considered**: In-memory caching vs. pure database retrieval vs. hybrid approach. Pure database retrieval was chosen to maintain statelessness as required.

## Unknown Resolutions

### Unknown: Specific OpenRouter Model Selection
**Resolution**: Will use gpt-4 or equivalent model available through OpenRouter, configurable via environment variables. This allows flexibility while meeting the requirement to use OpenRouter exclusively.

### Unknown: MCP Tool Schema Definition
**Resolution**: MCP tools will follow the standard schema for the specified operations (add_task, list_tasks, update_task, complete_task, delete_task) with proper input/output validation using Pydantic models.

### Unknown: Error Handling Strategy
**Resolution**: Will implement comprehensive error handling with appropriate HTTP status codes, detailed error messages for debugging, and graceful degradation for external service failures (OpenRouter, database).