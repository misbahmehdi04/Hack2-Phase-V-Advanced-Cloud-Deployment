# Quickstart Guide: Phase III AI Chatbot Backend

## Prerequisites

- Python 3.11+
- uv (or pip) for dependency management
- Neon PostgreSQL account and database
- Better Auth configured for authentication
- OpenRouter API key for AI access

## Setup Instructions

### 1. Clone and Navigate
```bash
git clone <repository-url>
cd <repository-directory>
git checkout 002-phase-3-backend
```

### 2. Install Dependencies
```bash
cd chatbot/backend
uv pip install -r requirements.txt
# Or if uv is not available:
pip install -r requirements.txt
```

### 3. Configure Environment Variables
Create a `.env` file based on `.env.example`:
```bash
cp .env.example .env
# Edit .env with your actual values:
OPENROUTER_API_KEY=your_openrouter_key_here
DATABASE_URL=your_neon_postgres_url
AUTH_SECRET=your_auth_secret
```

### 4. Initialize Database
```bash
# Run database migrations
python -m chatbot.backend.src.services.database migrate
```

### 5. Start Services
```bash
# Terminal 1: Start MCP server
cd chatbot/mcp
python -m src.server

# Terminal 2: Start FastAPI backend
cd chatbot/backend
uvicorn src.main:app --reload --port 8000
```

## Architecture Overview

### Service Components
1. **MCP Server**: Runs MCP tools (add_task, list_tasks, update_task, complete_task, delete_task)
2. **FastAPI Backend**: Handles API requests and orchestrates AI agent interactions
3. **Database**: Neon PostgreSQL storing Tasks, Conversations, and Messages
4. **Authentication**: Better Auth providing JWT tokens

### Request Flow
1. Client sends POST request to `/api/{user_id}/chat` with JWT token
2. Authentication middleware validates token and extracts user context
3. Database service retrieves conversation history
4. AI agent is initialized with conversation context
5. MCP tools are registered for the agent
6. Agent processes natural language request and may invoke tools
7. Tool results are recorded in database
8. Agent response is returned to client
9. Entire conversation is persisted to database

## Key Endpoints

### POST `/api/{user_id}/chat`
- **Purpose**: Main chat endpoint for AI interactions
- **Auth**: JWT token required (extracted from Authorization header)
- **Request Body**: `{ "message": "natural language request" }`
- **Response**: `{ "response": "AI response", "tool_calls": [...] }`

## Testing

### Unit Tests
```bash
cd chatbot/backend
pytest tests/unit/
```

### Integration Tests
```bash
cd chatbot/backend
pytest tests/integration/
```

### MCP Tool Tests
```bash
cd chatbot/backend
pytest tests/mcp/
```

## Troubleshooting

### Common Issues
- **Database Connection**: Verify DATABASE_URL is correct and database is accessible
- **Authentication**: Ensure JWT tokens are properly formatted and valid
- **OpenRouter**: Confirm API key is valid and has sufficient quota
- **MCP Server**: Verify MCP server is running before starting FastAPI backend

### Logs
- Application logs: Check console output from `uvicorn` command
- Database queries: Enable SQL logging via environment variable
- MCP interactions: MCP server logs will show tool invocations