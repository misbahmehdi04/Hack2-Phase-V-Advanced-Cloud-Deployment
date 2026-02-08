# API Contract: Chat Endpoint

## Endpoint: POST `/api/{user_id}/chat`

### Description
Main chat endpoint for interacting with the AI todo management assistant. Accepts natural language requests and returns AI-generated responses with appropriate task operations performed via MCP tools.

### Request Structure
```
POST /api/{user_id}/chat
Authorization: Bearer {jwt_token}
Content-Type: application/json
```

#### Path Parameters
- `user_id` (string): The authenticated user's ID, must match the JWT token's user context

#### Headers
- `Authorization` (required): Bearer token containing valid JWT from Better Auth
- `Content-Type`: Must be `application/json`

#### Request Body
```json
{
  "message": "Natural language request (e.g., 'Add a task to buy groceries')"
}
```

**Body Schema**:
- `message` (string, required): The user's natural language input to the AI assistant
  - Min length: 1 character
  - Max length: 1000 characters
  - Must be non-empty after trimming whitespace

### Response Structure

#### Success Response (200 OK)
```json
{
  "response": "AI-generated response to the user",
  "tool_calls": [
    {
      "tool_name": "add_task | list_tasks | update_task | complete_task | delete_task",
      "arguments": {},
      "result": {}
    }
  ],
  "conversation_id": "unique conversation identifier",
  "timestamp": "ISO 8601 timestamp"
}
```

**Response Schema**:
- `response` (string): The AI assistant's response to the user's request
- `tool_calls` (array): List of MCP tools invoked during processing
  - `tool_name` (string): Name of the tool that was called
  - `arguments` (object): Arguments passed to the tool
  - `result` (object): Result returned by the tool
- `conversation_id` (string): Unique identifier for the conversation
- `timestamp` (string): ISO 8601 formatted timestamp of the response

#### Error Responses

**400 Bad Request**:
```json
{
  "error": "Invalid request format",
  "details": "Specific error message"
}
```

**401 Unauthorized**:
```json
{
  "error": "Unauthorized",
  "details": "Invalid or missing authentication token"
}
```

**403 Forbidden**:
```json
{
  "error": "Forbidden",
  "details": "User ID in path does not match authenticated user"
}
```

**422 Unprocessable Entity**:
```json
{
  "error": "Validation error",
  "details": "Specific validation error message"
}
```

**500 Internal Server Error**:
```json
{
  "error": "Internal server error",
  "details": "An unexpected error occurred"
}
```

### Authentication & Authorization
- Requires valid JWT token in Authorization header
- Token must match the user_id in the path parameter
- User context is extracted from JWT claims
- All operations are scoped to the authenticated user_id

### Business Logic
1. Validates JWT token and extracts user context
2. Verifies user_id path parameter matches authenticated user
3. Retrieves conversation history from database
4. Initializes AI agent with conversation context
5. Processes user's natural language request
6. Executes appropriate MCP tools based on agent decisions
7. Persists tool invocation results to database
8. Returns AI response with tool call information

### Performance Expectations
- Response time: < 2 seconds for typical requests
- Timeout: 30 seconds for API gateway
- Retry mechanism: Client should implement exponential backoff for 5xx errors

### Rate Limiting
- Per-user rate limit: 100 requests per minute
- Burst allowance: 10 requests