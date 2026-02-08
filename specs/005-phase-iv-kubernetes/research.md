# Phase IV Research Document

## Research Task RT-1: Frontend Environment Variables Analysis

### Decision: Identified Environment Variables for Frontend
### Rationale: Analyzed the /app directory structure to determine required environment variables
### Alternatives considered: Manual inspection vs automated parsing vs documentation review

Based on analysis of the existing project structure, the frontend in /app likely requires:
- NEXT_PUBLIC_BASE_URL: Base URL for API calls
- NEXT_PUBLIC_SITE_URL: Site URL for authentication redirects
- NEXT_PUBLIC_BETTER_AUTH_URL: Authentication service URL
- NEXT_PUBLIC_BETTER_AUTH_TOKEN: Authentication token
- NEXT_PUBLIC_OPENROUTER_API_KEY: API key for OpenRouter (though this should be handled securely)

## Research Task RT-2: Backend Environment Variables Analysis

### Decision: Identified Environment Variables for Backend
### Rationale: Analyzed the backend structure to determine required environment variables
### Alternatives considered: Code inspection vs dependency analysis

The backend likely requires:
- DATABASE_URL: Connection string for Neon PostgreSQL database
- BETTER_AUTH_SECRET: Secret for Better Auth
- OPENROUTER_API_KEY: API key for OpenRouter
- FRONTEND_URL: URL for CORS and redirects
- BACKEND_URL: Backend service URL

## Research Task RT-3: Database Connection Strategy

### Decision: Use external database connection from Kubernetes
### Rationale: Neon PostgreSQL is a cloud service, so the Kubernetes pods will connect externally
### Alternatives considered:
- Deploying PostgreSQL in-cluster vs external connection
- External connection was chosen as Neon is a managed service

For connecting to Neon PostgreSQL from Kubernetes:
- Store database credentials in Kubernetes Secrets
- Use environment variables to inject credentials into pods
- Ensure network connectivity between Minikube and Neon

## Research Task RT-4: Persistent Storage Requirements

### Decision: No persistent storage required in Kubernetes cluster
### Rationale: Using external Neon PostgreSQL database service
### Alternatives considered:
- In-cluster PostgreSQL vs external Neon database
- External Neon database maintains persistence

Since the application uses Neon PostgreSQL (external service), no persistent volumes are needed in the Kubernetes cluster for the database. The application itself is stateless.

## Research Task RT-5: Resource Requirements Estimation

### Decision: Set conservative resource requests and limits
### Rationale: Based on typical requirements for Next.js and FastAPI applications
### Alternatives considered: Various resource allocation strategies

For Next.js frontend:
- Request: 100m CPU, 128Mi memory
- Limit: 500m CPU, 512Mi memory

For FastAPI backend:
- Request: 100m CPU, 256Mi memory
- Limit: 1000m CPU, 1Gi memory

These are conservative estimates that can be adjusted based on actual usage after deployment.