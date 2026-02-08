# Data Model: Phase III Backend Implementation

## Entity Definitions

### Task Entity
**Description**: Represents a user's todo item
**Fields**:
- id (UUID/int): Primary key, auto-generated
- user_id (UUID/string): Foreign key linking to authenticated user
- title (string): Task title/description (max 255 chars)
- description (string): Optional detailed description (text field)
- completed (boolean): Status indicating if task is completed
- created_at (timestamp): Auto-set on creation
- updated_at (timestamp): Auto-updated on modification

**Relationships**:
- Belongs to one User (via user_id foreign key)
- Indexed on user_id and completed for efficient queries

**Validation Rules**:
- Title is required and cannot be empty
- user_id must reference an existing user
- completed defaults to false

### Conversation Entity
**Description**: Represents a user's chat session with the AI agent
**Fields**:
- id (UUID/int): Primary key, auto-generated
- user_id (UUID/string): Foreign key linking to authenticated user
- created_at (timestamp): Auto-set on creation
- updated_at (timestamp): Auto-updated when new messages are added

**Relationships**:
- Belongs to one User (via user_id foreign key)
- Has many Messages (one-to-many relationship)
- Indexed on user_id for efficient user-specific queries

**Validation Rules**:
- user_id must reference an existing user
- created_at is required and auto-generated

### Message Entity
**Description**: Represents individual messages in a conversation
**Fields**:
- id (UUID/int): Primary key, auto-generated
- conversation_id (UUID/int): Foreign key linking to Conversation
- role (string): Role of the message sender ('user', 'assistant', 'tool')
- content (text): The actual message content
- timestamp (timestamp): When the message was created

**Relationships**:
- Belongs to one Conversation (via conversation_id foreign key)
- Indexed on conversation_id and timestamp for chronological ordering

**Validation Rules**:
- conversation_id must reference an existing conversation
- role must be one of 'user', 'assistant', or 'tool'
- content is required and cannot be empty

## State Transitions

### Task State Transitions
- `created` → `completed`: When user marks task as complete via complete_task tool
- `completed` → `active`: When user reactivates task via update_task tool

### Message Role Flow
- `user` → `assistant` → `tool` → `assistant` → `user`: Standard conversation flow
- `tool` role indicates MCP tool invocations and their results

## Database Constraints

### Foreign Key Constraints
- Task.user_id → User.id (enforces user ownership)
- Message.conversation_id → Conversation.id (ensures message belongs to valid conversation)
- Message.user_id → User.id (enforces user access control)

### Indexes
- Task: (user_id, completed) - for efficient user task queries
- Conversation: (user_id, created_at) - for user conversation history
- Message: (conversation_id, timestamp) - for chronological message retrieval

## Access Control Rules

### User Isolation
- All queries must filter by user_id to prevent cross-user data access
- MCP tools must validate user ownership before operations
- Authentication must be validated before any database operations