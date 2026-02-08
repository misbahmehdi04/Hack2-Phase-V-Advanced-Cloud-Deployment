# API Contract: Frontend-Backend Integration

## Endpoint: POST `/api/{user_id}/chat`

### Description
Frontend-to-backend API endpoint for sending chat messages to the AI assistant. This endpoint handles natural language processing for todo management operations and returns AI-generated responses with tool call information.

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

### Frontend Integration Requirements

#### Authentication
- Frontend must obtain JWT token from Better Auth client
- Token must be included in Authorization header for each request
- Frontend must handle token expiration and refresh

#### Error Handling
- Frontend must gracefully handle all error responses
- 4xx errors should be displayed as user-friendly messages
- 5xx errors should trigger retry mechanisms or display system error notices
- Network errors should be caught and handled with appropriate messaging

#### State Management
- Frontend maintains temporary UI state only (e.g., caching conversation_id)
- conversation_id from responses should be stored and used for continuity
- Message history is retrieved from backend on page load (backend is single source of truth)
- localStorage used only for temporary UI state, not for storing business data

#### Performance Expectations
- Requests should timeout after 30 seconds if no response
- Frontend should display loading indicators during API calls
- Response time expectations: <2 seconds for typical interactions

## Frontend Components Interface

### ChatInterface Component
- Accepts user_id from authentication context
- Manages message input and submission
- Displays message history
- Handles API communication via chat-service

### Chat Service
- Encapsulates API communication logic
- Formats requests according to contract
- Parses and validates responses
- Handles error states and retries

### Message Display Component
- Renders user and assistant messages
- Shows tool call information when available
- Displays error messages appropriately
- Maintains message ordering and timestamps

## Security Requirements

### Data Protection
- Authentication tokens must be stored securely
- No sensitive data should be logged in client-side code
- API endpoints must be validated before requests

### Rate Limiting
- Frontend should implement basic rate limiting to prevent spam
- Concurrent request handling should be managed appropriately
- User feedback should be provided during rate-limited periods