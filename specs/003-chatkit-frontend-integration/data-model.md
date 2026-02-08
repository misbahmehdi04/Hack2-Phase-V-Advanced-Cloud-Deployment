# Data Model: Phase III Frontend Implementation

## Entity Definitions

### ChatMessage Entity
**Description**: Represents a message in the conversation between user and AI assistant
**Fields**:
- id (string/number): Unique identifier for the message
- role (string): Sender of the message ('user' or 'assistant')
- content (string): The actual message content
- timestamp (Date/string): When the message was sent/received
- status (string): Status of the message ('sending', 'sent', 'delivered', 'error')

**Relationships**:
- Belongs to one Conversation (via conversation_id foreign key in client state)
- Ordered chronologically within a conversation

**Validation Rules**:
- content must not be empty
- role must be one of 'user' or 'assistant'
- timestamp is required

### ConversationState Entity
**Description**: Represents the current state of a conversation
**Fields**:
- id (string): Unique identifier for the conversation
- userId (string): ID of the authenticated user
- messages (array): Array of ChatMessage objects
- createdAt (Date/string): When the conversation was started
- updatedAt (Date/string): When the conversation was last updated

**Relationships**:
- Contains many ChatMessages (one-to-many relationship in client state)
- Belongs to one User (via userId foreign key)

**Validation Rules**:
- id is required
- userId must match authenticated user
- messages array must be valid

### APIResponse Entity
**Description**: Represents responses received from the backend API
**Fields**:
- response (string): The AI-generated response to the user's request
- tool_calls (array): List of MCP tools invoked during processing
  - tool_name (string): Name of the tool that was called
  - arguments (object): Arguments passed to the tool
  - result (object): Result returned by the tool
- conversation_id (string): Unique identifier for the conversation
- timestamp (Date/string): When the response was generated

**Relationships**:
- Associated with one Conversation (via conversation_id)
- May contain multiple tool call results

**Validation Rules**:
- response or tool_calls must be present
- conversation_id is required
- tool_calls must be properly formatted if present

### UserContext Entity
**Description**: Represents the authenticated user context
**Fields**:
- id (string): Unique identifier for the user
- token (string): JWT authentication token
- permissions (array): List of user permissions
- createdAt (Date/string): When the user account was created

**Relationships**:
- Owns many Conversations (one-to-many relationship)
- Sends many ChatMessages (one-to-many relationship)

**Validation Rules**:
- id is required
- token must be valid JWT
- permissions must be properly formatted

## State Transitions

### ChatMessage State Transitions
- `created` → `sending` → `sent` → `delivered`: Normal message flow
- `created` → `sending` → `error`: Network error during transmission

### ConversationState Updates
- `empty` → `initialized`: When user starts first message
- `initialized` → `ongoing`: With each new message exchange
- `ongoing` → `paused`: When user navigates away (optional)
- `paused` → `ongoing`: When user returns to conversation

## Client-Side Storage Patterns

### Conversation State Management
- Use localStorage for temporary UI state only (e.g., caching conversation_id)
- Backend is the single source of truth for conversation history
- Implement conversation reconstruction from backend on page load

### User Session Management
- Store authentication token securely in httpOnly cookies (server-side) or secure local storage (client-side)
- Implement token refresh mechanisms
- Handle authentication state across page reloads

## Access Control Rules

### Client-Side Validation
- Verify user authentication before sending requests
- Validate conversation ownership before displaying messages
- Ensure user cannot access other users' conversations

### API Request Validation
- Include user authentication token in all API requests
- Verify conversation_id matches authenticated user context
- Validate request format before sending to backend