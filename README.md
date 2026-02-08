# Task Management Application

A full-stack Next.js 14 application for managing tasks with authentication, filtering, sorting, and AI-powered chatbot capabilities.

## Features

- **Task Management**: Create, read, update, and delete tasks
- **Authentication**: JWT-based authentication system
- **Filtering & Sorting**: Filter tasks by status and sort by various criteria
- **AI Chatbot**: Natural language interface for managing tasks with intuitive UI and visual indicators (accessible at /chat)
- **Responsive Design**: Mobile-friendly UI using Tailwind CSS
- **Animations**: Smooth animations using Framer Motion
- **Type Safety**: Full TypeScript support
- **Form Validation**: Client-side validation using Zod and React Hook Form

## Tech Stack

- Next.js 14 (App Router)
- TypeScript
- Tailwind CSS
- Framer Motion
- React Hook Form
- Zod (validation)
- Node.js

## Getting Started

### Prerequisites

- Node.js 18+
- npm or yarn

### Installation

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd <repository-name>
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Run the development server:
   ```bash
   npm run dev
   ```

4. Open [http://localhost:3000](http://localhost:3000) in your browser.

### Demo Credentials

For testing purposes, you can use the following credentials:

- Email: `user@example.com`
- Password: `password123`

## API Endpoints

### Authentication

- `POST /api/auth` - Login and get JWT token
- `GET /api/auth` - Verify token and get user info

### Tasks

- `GET /api/tasks` - Get all tasks (with optional status and sort query params)
- `POST /api/tasks` - Create a new task
- `GET /api/tasks/:id` - Get a specific task
- `PUT /api/tasks/:id` - Update a task
- `DELETE /api/tasks/:id` - Delete a task

### Chat

- `POST /api/chat` - Interact with the AI chatbot for task management

## Environment Variables

The application uses the following environment variables:

- `NEXT_PUBLIC_API_URL` - Base URL for API calls (defaults to `/api`)
- `NEXT_PUBLIC_BASE_URL` - Base URL for the application (defaults to `http://localhost:3000`)

## Project Structure

```
├── app/                    # Next.js app router pages
│   ├── api/               # API routes
│   │   ├── auth/          # Authentication endpoints
│   │   └── tasks/         # Task management endpoints
│   ├── chat/              # AI chatbot page
│   ├── tasks/             # Tasks page
│   └── page.tsx           # Home page (login)
├── components/            # React components
│   └── chatbot/           # Chatbot UI components
├── hooks/                 # Custom React hooks
├── lib/                   # Utility functions and API client
│   └── chatbot/           # Chatbot client-side logic
├── types/                 # TypeScript type definitions
└── validation/            # Zod validation schemas
```

## Development

The project follows a spec-driven development approach with comprehensive type safety and validation. All API calls are type-safe, and form inputs are validated using Zod schemas.

### Development Workflow

1. **Install dependencies**:
   ```bash
   npm install
   ```

2. **Run the development server**:
   ```bash
   npm run dev
   ```

3. **API Integration**:
   - All API calls go through the centralized API client in `lib/api.ts`
   - Authentication tokens are automatically included in requests
   - Type-safe API methods are available in the `taskApi` object

4. **Component Architecture**:
   - Server components fetch initial data in `app/tasks/page.tsx`
   - Client components handle user interactions and state
   - Hooks manage business logic (e.g., `useCreateTask`, `useTaskFilters`)
   - Components are organized in the `components/` directory

## Security

- JWT-based authentication
- Input validation on both frontend and backend
- Secure token handling
- Protection against common vulnerabilities

## Testing

To test the application:

1. Navigate to the home page and log in using the demo credentials
2. Create new tasks using the form
3. Filter and sort tasks using the controls
4. Update or delete existing tasks