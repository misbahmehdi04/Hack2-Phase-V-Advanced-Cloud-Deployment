# Quickstart Guide: Phase III ChatKit Frontend Implementation

## Prerequisites

- Node.js 18+ and npm/yarn/pnpm
- Access to the backend API (Phase III backend must be running)
- OpenAI API key (for ChatKit components)
- Better Auth configured for authentication

## Setup Instructions

### 1. Clone and Navigate
```bash
git clone <repository-url>
cd <repository-directory>
git checkout 003-chatkit-frontend-integration
```

### 2. Install Dependencies
```bash
cd chatbot/frontend
npm install
# or
yarn install
# or
pnpm install
```

### 3. Configure Environment Variables
Create a `.env.local` file based on `.env.example`:
```bash
cp .env.example .env.local
# Edit .env.local with your actual values:
NEXT_PUBLIC_BACKEND_API_URL=your_backend_api_url
NEXT_PUBLIC_OPENAI_API_KEY=your_openai_api_key
NEXT_PUBLIC_BETTER_AUTH_URL=your_auth_url
```

### 4. Run Development Server
```bash
npm run dev
# or
yarn dev
# or
pnpm dev
```

### 5. Access the Application
Visit `http://localhost:3000/chat` in your browser

## Architecture Overview

### Component Structure
1. **ChatInterface**: Main container component that orchestrates the chat experience
2. **MessageDisplay**: Displays individual messages with proper formatting
3. **ConversationHistory**: Manages and displays conversation history
4. **ErrorMessage**: Handles and displays error messages to users
5. **API Service**: Manages communication with the backend API

### Data Flow
1. User interacts with ChatKit UI component
2. Authentication token is validated
3. Request is sent to backend API at POST /api/{user_id}/chat
4. Backend processes natural language and executes MCP tools
5. Response is returned with conversation_id and tool calls
6. UI updates with new messages and maintains conversation state

### State Management
- Global state for user authentication managed by Better Auth
- Conversation state managed by Zustand store
- Message state handled within ChatInterface component
- Conversation continuity maintained via backend reconstruction (localStorage for temporary UI state only)

## Key Files

### Pages
- `app/chat/page.tsx`: Main chat interface page
- `app/layout.tsx`: Application layout with authentication context

### Components
- `app/chat/components/ChatInterface.tsx`: Main chat component
- `app/chat/components/MessageDisplay.tsx`: Message rendering component
- `app/chat/components/ConversationHistory.tsx`: Conversation history component
- `app/chat/components/ErrorMessage.tsx`: Error display component

### Services
- `app/chat/api/chat-service.ts`: API communication layer
- `lib/auth/auth-utils.ts`: Authentication utilities
- `lib/store/conversation-store.ts`: State management for conversations

### Types
- `lib/types/chat-types.ts`: TypeScript type definitions

## Deployment

### Vercel Deployment
1. Link your Vercel project:
   ```bash
   vercel
   ```
2. Set environment variables in Vercel dashboard
3. Configure domain allowlist for OpenAI ChatKit
4. Deploy:
   ```bash
   vercel --prod
   ```

### Environment Variables for Production
- `NEXT_PUBLIC_BACKEND_API_URL`: Production backend API URL
- `NEXT_PUBLIC_OPENAI_API_KEY`: Production OpenAI API key
- `NEXT_PUBLIC_BETTER_AUTH_URL`: Production auth URL
- `VERCEL_PROJECT_PRODUCTION_URL`: For domain allowlist configuration

## Testing

### Development Testing
```bash
npm run test
# or for watch mode
npm run test:watch
```

### Component Testing
```bash
npm run test:components
```

### Integration Testing
```bash
npm run test:integration
```

## Troubleshooting

### Common Issues
- **API Connection Errors**: Verify BACKEND_API_URL is correct and backend is running
- **Authentication Issues**: Ensure Better Auth is properly configured and tokens are valid
- **ChatKit Loading**: Verify OpenAI API key is valid and domain is allowlisted
- **Conversation Continuity**: Verify backend API is returning conversation_id and history correctly (localStorage is only for temporary UI state)

### Logs
- Client-side: Browser console for UI errors
- Network: Browser dev tools for API request/response inspection
- Server-side: Backend logs for API error details