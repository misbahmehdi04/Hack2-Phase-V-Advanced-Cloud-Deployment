<!-- SYNC IMPACT REPORT
Version change: 3.0.0 → 4.0.0
Modified principles: Phase IV Local Kubernetes Deployment → Phase V Advanced Cloud Deployment & Event-Driven Architecture (major addition)
Added sections: Event-Driven Architecture Standards, Dapr Integration Standards, Kafka/Redpanda Streaming Standards, Advanced Feature Implementation Standards, Cloud Deployment Standards, CI/CD and Monitoring Standards, Multi-Agent Coordination Standards
Removed sections: None
Templates requiring updates: ✅ plan-template.md, ✅ spec-template.md, ✅ tasks-template.md, ⚠ commands may need review
Follow-up TODOs: None
-->
# Todo App – Phase 5: Advanced Cloud Deployment & Event-Driven Architecture Constitution

## Core Principles

### I. Spec-Driven Development with Spec-Kit Plus
All development must follow the Spec-Driven Development (SDD) methodology with formal specifications (specs/), architectural plans (plan.md), and testable tasks (tasks.md). No implementation work begins without approved specifications. All outputs must strictly follow user intent with Prompt History Records (PHRs) created automatically for every user prompt.

### II. Multi-Agent Coordination and Delegation
Development MUST leverage predefined agents from `/agents` with clearly defined responsibilities. YOU DO NOT WRITE ANY CODE YOURSELF. YOU DO NOT SUGGEST CODE SNIPPETS OUTSIDE OF AGENT SKILLS. YOU DO NOT PERFORM ANY IMPLEMENTATION TASK DIRECTLY. All actual work (specification writing, coding, configuration, deployment, testing, documentation) MUST be executed ONLY through the defined agents and their specific skills. Key agents include Todo App Orchestrator, Specification Architect, Backend Systems Engineer, Frontend Architecture Specialist, Database Schema Engineer, Authentication & Security Specialist, Quality Assurance & Integration Engineer, Event-Driven Architecture Specialist, Dapr Integration Engineer, Kubernetes Deployment Specialist, DevOps & CI/CD Engineer.

### III. Event-Driven Architecture with Loose Coupling
The application must be architected around event-driven principles using Kafka/Redpanda for asynchronous communication. All services must be loosely coupled and communicate through well-defined events. No direct service-to-service synchronous calls permitted except through Dapr Service Invocation. Event schemas must be versioned and backward compatible.

### IV. Dapr-First Architecture
All infrastructure dependencies (databases, message queues, secrets) must be accessed through Dapr building blocks (State Management, Pub/Sub, Bindings, Secrets, Service Invocation). Direct library usage (Kafka clients, database drivers, etc.) is prohibited except through Dapr abstractions. This ensures portability and loose coupling.

### V. Cloud-Native Deployment with Kubernetes
The application must be deployed on Kubernetes (local Minikube → cloud: AKS/GKE/Oracle OKE) with proper containerization. All deployment artifacts must be managed through Helm charts. Prefer Oracle OKE for cloud deployments due to always-free tier unless user specifically asks for AKS or GKE. All services must be properly scaled and monitored.

### VI. Advanced Feature Implementation
Implement advanced features including recurring tasks, due dates, priorities, tags, search, filtering, and sorting. All features must be implemented with proper event-driven patterns and maintain consistency across the system. Feature development must follow the spec-first → implement → test → iterate workflow.

### VII. Security, Correctness, and Authentication
Security, correctness, and proper authentication are non-negotiable standards. All requests require authenticated user context through Better Auth and JWT. User identity must be derived from authentication system, not client input. Secrets must be managed through Dapr Secrets and never committed to version control.

### VIII. Professional Delegation and Zero Manual Coding
Tasks MUST be executed using skills from `/skills` including agent-delegation, task-decomposition, workflow-sequencing, context-documentation-retrieval, rest-api-implementation, database-schema-design, acceptance-criteria-definition. No manual code edits or hot fixes permitted. Any scope change requires spec updates.

## Technical Standards

### Backend Requirements
- FastAPI framework with proper async support for stateless operations
- Pydantic models for all request/response schemas with strict validation
- SQLModel for database ORM operations with Neon Serverless PostgreSQL
- RESTful API design with proper authentication and authorization
- JWT token validation and user context management from Better Auth
- Dapr integration for all infrastructure dependencies (State, Pub/Sub, Secrets, Service Invocation)

### Database Standards
- Required models: Task, User, Tag, RecurringRule, Notification
- All records must be scoped by authenticated user_id
- Indexes on frequently queried fields (user_id, due_date, priority, created_at)
- Proper foreign key constraints between entities
- Migration strategy for schema changes
- Data validation at the database level
- Dapr State Management compatibility for all data operations

### Event-Driven Architecture Standards
- Kafka/Redpanda topics for all event streams (task-events, reminders, notifications)
- Well-defined event schemas with proper versioning
- At-least-once or exactly-once delivery semantics as appropriate
- Proper event ordering where required
- Dead letter queues for failed events
- Event sourcing patterns where appropriate
- Prefer Redpanda (self-hosted or cloud serverless) or Strimzi operator in-cluster for Kafka

### Dapr Integration Standards
- Dapr sidecar injection for all services
- Dapr Pub/Sub component for event streaming
- Dapr State Management for data persistence
- Dapr Secrets for secure credential management
- Dapr Bindings for external system integration
- Dapr Service Invocation for service-to-service communication
- Proper component configuration YAML files
- Sidecar health checks and monitoring

### Kafka/Redpanda Streaming Standards
- Proper topic structure and naming conventions
- Event schema definition and validation
- Reliable producer and consumer implementation
- Event ordering and partitioning strategies
- Error handling and retry mechanisms
- Dead letter queue handling
- Monitoring and metrics for stream processing

### Advanced Feature Implementation Standards
- Recurring task generation with proper scheduling
- Due date management with timezone considerations
- Priority systems with proper categorization
- Tagging systems with efficient storage and retrieval
- Search capabilities with full-text search or filtering
- Filtering and sorting mechanisms for efficient data retrieval
- Proper validation and business logic for all features

### Cloud Deployment Standards
- Local deployment using Minikube as development platform
- Containerization of all services using Docker
- Multi-stage Docker builds to minimize image size
- Helm chart creation for consistent, reproducible deployments
- Cloud deployment to Oracle OKE (preferred), AKS, or GKE
- Proper resource allocation and scaling configurations
- Ingress configuration for external access
- Service discovery and networking using Kubernetes native services
- Persistent storage configuration for stateful services
- Horizontal Pod Autoscaler for dynamic scaling

### CI/CD and Monitoring Standards
- GitHub Actions workflows for build → test → deploy pipelines
- Automated deployment to Minikube and cloud clusters
- Secret management from GitHub Secrets to Kubernetes
- Monitoring with Prometheus and Grafana
- Logging with Loki or cloud logging solutions
- Health checks and readiness probes for all services
- Rollback procedures for failed deployments
- Automated testing at all pipeline stages

### Authentication & Security Standards
- Better Auth integration for user authentication
- JWT token management with refresh tokens
- Proper authentication and authorization for all endpoints
- Dapr Secrets for secure credential management
- Secure headers and best practices implementation
- Protection against common vulnerabilities (XSS, CSRF, etc.)
- Input validation and sanitization
- Secure configuration management

### Agent Utilization Standards
- Development MUST leverage predefined agents from `/agents`
- Agents must operate strictly within their documented responsibilities
- No agent may perform tasks outside its defined scope
- Cross-agent coordination must be explicit and reviewable
- Proper task delegation from orchestrator to specialized agents
- Consistent communication patterns between agents

### Skill Utilization Standards
- Tasks MUST be executed using skills from `/skills`
- Skills must be applied deliberately, not implicitly
- Skill usage must align with the current Agentic Dev Stack phase
- Proper skill chaining for complex operations
- Consistent skill application across the project

### Development Workflow
- Agentic Dev Stack workflow is mandatory: sp.constitution → sp.specify → sp.plan → sp.tasks → sp.implement
- Isolated virtual environments (UV) for backend and frontend
- Git workflow with feature branches and pull requests
- Pre-commit hooks for code quality and formatting
- Spec-driven task breakdown before implementation
- Reproducible, agent-driven execution for all development activities
- Zero manual implementation - all work through agents and skills

## Development Process

### Feature Implementation
- Specifications must be written and approved before coding begins
- Architectural decisions documented in ADRs when significant
- Tasks broken down into small, testable units
- Code reviews required for all pull requests
- Automated testing coverage for all new functionality
- Adherence to Agentic Dev Stack phases: constitution, specify, plan, tasks, implement
- All implementation work must be performed by specialized agents

### Quality Assurance
- Unit tests for all backend endpoints and business logic
- Integration tests for API-Dapr communication
- End-to-end tests for critical user flows
- Event-driven behavior testing (produce → consume → effect)
- Performance testing for responsive interactions
- Security testing for authentication and authorization
- Full stack validation on Minikube + Dapr
- Consistency validation between spec and implementation

## Governance

This constitution serves as the authoritative guide for all development activities in Phase V. All team members must adhere to these principles. Changes to this constitution require formal approval through the project governance process. All pull requests must demonstrate compliance with these principles. Code reviews will verify adherence to the technical standards outlined herein.

All Phase V infrastructure code must exist under: /k8s/charts, /k8s/manifests, /docker, /helm, /deployments, /dapr, /kafka, /events

**Version**: 4.0.0 | **Ratified**: 2026-01-04 | **Last Amended**: 2026-02-03