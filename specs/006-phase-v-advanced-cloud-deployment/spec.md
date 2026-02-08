# Todo App – Phase V: Advanced Cloud Deployment & Event-Driven Architecture Specification
## Document Metadata
- **Phase**: Phase V – Advanced Cloud Deployment & Event-Driven Architecture
- **Version**: 1.0
- **Status**: Draft
- **Last Updated**: 2026-02-03
- **Author**: Specification Architect

## 1. Purpose and Scope
This specification addresses the transformation of the Todo application into a production-grade, event-driven, microservices-based system deployed on Kubernetes. The system will utilize full Dapr integration, Kafka/Redpanda event streaming, advanced features (recurring tasks, due dates, priorities, tags, search), CI/CD, monitoring, and logging. The solution will support deployment from local Minikube to cloud platforms (AKS/GKE/Oracle OKE) while maintaining loose coupling through event-driven architecture and Dapr abstractions.

## 2. User Stories
- As a user, I want to create recurring tasks so that I don't have to manually re-enter repetitive tasks
- As a user, I want to set due dates on tasks so that I can prioritize and track deadlines effectively
- As a user, I want to assign priorities to tasks so that I can focus on the most important items first
- As a user, I want to tag tasks with custom labels so that I can organize and filter them by category
- As a user, I want to search and filter tasks so that I can quickly find what I need
- As a user, I want real-time notifications for upcoming deadlines so that I never miss important tasks
- As an administrator, I want comprehensive monitoring and logging so that I can maintain system health and performance
- As a developer, I want event-driven architecture so that services remain loosely coupled and scalable
- As an operations team member, I want automated CI/CD pipelines so that deployments are consistent and reliable

## 3. Functional Requirements
1. The system SHALL support creating tasks with recurring rules (daily, weekly, monthly, yearly) using RRULE format
2. The system SHALL allow users to assign due dates and times to tasks with timezone support
3. The system SHALL support task priorities (Low, Medium, High, Urgent) with appropriate sorting
4. The system SHALL allow users to add multiple tags to tasks with autocomplete suggestions
5. The system SHALL provide full-text search capability across task titles, descriptions, and tags
6. The system SHALL support advanced filtering by due date, priority, tags, and completion status
7. The system SHALL generate reminder notifications before task due dates based on user preferences
8. The system SHALL publish task-related events to Kafka/Redpanda for downstream processing
9. The system SHALL consume events from Kafka/Redpanda to trigger notifications and recurring task generation
10. The system SHALL persist all data through Dapr State Management abstraction
11. The system SHALL authenticate all requests using Better Auth and JWT tokens
12. The system SHALL ensure user data isolation so that users cannot access each other's data
13. The system SHALL provide real-time updates to the frontend via WebSocket connections
14. The system SHALL maintain audit logs for all user actions through Dapr Bindings

## 4. Non-Functional Requirements
### Performance
- Task creation, update, and deletion operations SHALL complete within 500ms under normal load
- Search operations SHALL return results within 1 second for up to 10,000 tasks
- Event processing SHALL have maximum 2-second latency from publication to consumption
- System SHALL handle 1,000 concurrent users with response times under 1 second

### Scalability & Throughput
- System SHALL support horizontal scaling of services independently
- System SHALL handle 10,000 task creation operations per hour
- Event processing pipeline SHALL handle 5,000 events per minute
- System SHALL maintain performance under 5x load spikes

### Reliability & Fault Tolerance
- System SHALL maintain 99.5% uptime during business hours
- Event delivery SHALL be at-least-once with dead letter queue for failed events
- System SHALL automatically recover from individual service failures
- Data SHALL be replicated with no single point of failure

### Security & Privacy
- All communications SHALL use TLS 1.3 encryption
- JWT tokens SHALL expire within 15 minutes with refresh tokens for extended sessions
- User data SHALL be encrypted at rest
- System SHALL prevent SQL injection, XSS, and CSRF attacks

### Observability (logging, metrics, tracing)
- All services SHALL emit structured logs with correlation IDs
- System SHALL provide metrics for request rates, error rates, and latencies
- Distributed tracing SHALL be implemented for cross-service request tracking
- System SHALL provide real-time dashboards for operational visibility

### Maintainability & Operability
- All infrastructure SHALL be defined as code using Helm charts
- Deployment SHALL be automated through GitHub Actions
- Configuration SHALL be environment-specific with secure secret management
- System SHALL support blue-green deployment strategies

### Compatibility
- System SHALL be compatible with Kubernetes 1.25+ for cloud deployment
- System SHALL work with both Minikube for local development and cloud platforms
- APIs SHALL maintain backward compatibility for 2 minor versions
- System SHALL support modern browsers (Chrome, Firefox, Safari, Edge)

## 5. Acceptance Criteria
**Scenario:** Create a recurring task
- Given a user is authenticated and on the task creation page
- When the user creates a task with recurring rules (weekly)
- Then the system SHALL create the initial task instance and schedule future instances
- And the user SHALL see the recurring task in their task list
- And the system SHALL publish a "task_created" event to Kafka

**Scenario:** Search tasks with filters
- Given a user has multiple tasks with different priorities, tags, and due dates
- When the user enters search terms and applies filters
- Then the system SHALL return only tasks matching all criteria
- And the results SHALL be sorted by due date and priority
- And the search operation SHALL complete within 1 second

**Scenario:** Receive due date reminder notification
- Given a task exists with a due date in 24 hours
- When the reminder scheduler processes the task
- Then the system SHALL publish a "reminder_due" event to Kafka
- And the notification service SHALL send an appropriate notification to the user
- And the user SHALL receive the notification via their preferred channel

**Scenario:** Process recurring task generation
- Given a recurring task exists with a weekly rule
- When the current week's task instance is completed
- Then the system SHALL automatically generate the next occurrence
- And the new task instance SHALL inherit all properties from the recurring rule
- And the system SHALL publish a "recurring_task_generated" event to Kafka

**Scenario:** Deploy to cloud environment
- Given the application code and configurations are in the repository
- When the CI/CD pipeline is triggered
- Then the system SHALL build container images and push to registry
- And the system SHALL deploy updated services to the Kubernetes cluster
- And the deployment SHALL complete with zero downtime
- And all health checks SHALL pass before traffic routing

## 6. Data & Schema Definitions
### Database Table Changes
| Table | Field | Type | Constraints | Indexes | Description |
|-------|-------|------|-------------|---------|-------------|
| tasks | due_date | timestamp | nullable | idx_tasks_due_date | Date and time when task is due |
| tasks | priority | integer | 0-3 range | idx_tasks_priority | Priority level (0=Low, 1=Medium, 2=High, 3=Urgent) |
| tasks | tags | jsonb | max 10 tags | idx_tasks_tags_gin | Array of tag strings for categorization |
| tasks | recurrence_rule | text | nullable, RRULE format | - | iCalendar RRULE for recurring tasks |
| tasks | next_occurrence | timestamp | nullable | idx_tasks_next_occurrence | When the next occurrence is due |
| tasks | parent_task_id | uuid | foreign key to tasks | - | Links recurring instances to master task |

### Event Schemas
| Event Type | Field | Type | Required | Description | Example |
|------------|-------|------|----------|-------------|---------|
| task_created | event_type | string | Yes | Type of event | "task_created" |
| task_created | task_id | string | Yes | Unique task identifier | "task_abc123" |
| task_created | user_id | string | Yes | Authenticated user who triggered event | "usr_def456" |
| task_created | due_date | string | No | ISO 8601 formatted due date | "2026-02-04T10:00:00Z" |
| task_created | priority | integer | No | Priority level (0-3) | 2 |
| task_created | tags | array | No | Array of tag strings | ["work", "urgent"] |
| task_created | recurrence_rule | string | No | RRULE for recurring tasks | "FREQ=WEEKLY;BYDAY=MO" |

| Event Type | Field | Type | Required | Description | Example |
|------------|-------|------|----------|-------------|---------|
| reminder_due | event_type | string | Yes | Type of event | "reminder_due" |
| reminder_due | task_id | string | Yes | Unique task identifier | "task_abc123" |
| reminder_due | user_id | string | Yes | User to notify | "usr_def456" |
| reminder_due | due_date | string | Yes | ISO 8601 formatted due date | "2026-02-04T10:00:00Z" |
| reminder_due | task_title | string | Yes | Title of the task | "Submit quarterly report" |
| reminder_due | notification_method | string | Yes | Preferred notification method | "email" |

| Event Type | Field | Type | Required | Description | Example |
|------------|-------|------|----------|-------------|---------|
| recurring_task_generated | event_type | string | Yes | Type of event | "recurring_task_generated" |
| recurring_task_generated | task_id | string | Yes | New task instance identifier | "task_new789" |
| recurring_task_generated | parent_task_id | string | Yes | Original recurring task identifier | "task_orig123" |
| recurring_task_generated | user_id | string | Yes | User who owns the task | "usr_def456" |
| recurring_task_generated | recurrence_rule | string | Yes | RRULE that generated this instance | "FREQ=WEEKLY;BYDAY=MO" |

### API Payload Examples
Request to create a recurring task:
```json
{
  "title": "Weekly team meeting",
  "description": "Attend weekly team sync",
  "due_date": "2026-02-09T10:00:00Z",
  "priority": 2,
  "tags": ["work", "meeting"],
  "recurrence_rule": "FREQ=WEEKLY;BYDAY=MO",
  "next_occurrence": "2026-02-16T10:00:00Z"
}
```

Response for task search:
```json
{
  "tasks": [
    {
      "id": "task_abc123",
      "title": "Submit quarterly report",
      "description": "Complete and submit Q4 financial report",
      "due_date": "2026-02-04T17:00:00Z",
      "priority": 3,
      "tags": ["work", "urgent", "finance"],
      "completed": false,
      "recurrence_rule": null,
      "created_at": "2026-01-28T09:00:00Z"
    }
  ],
  "pagination": {
    "page": 1,
    "size": 20,
    "total": 150
  }
}
```

## 7. Constraints & Assumptions
### Technical Constraints
- All services must communicate through Dapr building blocks (State, Pub/Sub, Secrets, Service Invocation)
- Kafka/Redpanda shall be used for all event streaming (prefer Redpanda or Strimzi operator)
- Deployment platform shall support Kubernetes 1.25+ (Minikube locally, cloud providers for production)
- All secrets must be managed through Dapr Secrets, not environment variables

### Business Rules / Invariants
- Users cannot access tasks belonging to other users
- Recurring tasks cannot be marked as completed individually (only instances can be completed)
- Completed recurring task instances trigger generation of next occurrence
- Due date reminders are sent 24 hours before the due time by default

### Assumptions Made
- Users have stable internet connections for real-time synchronization
- Timezone handling will use UTC internally with client-side conversion
- Tags are limited to alphanumeric characters, hyphens, and underscores
- Users will have at most 10,000 tasks per account for performance considerations

### Explicitly Out-of-Scope
- File attachments to tasks
- Collaborative features (sharing tasks with other users)
- Offline synchronization capabilities
- Voice input for task creation
- Advanced analytics or reporting features

## 8. Dependencies & Related Specifications
- @specs/001-phase2-backend-spec - Core backend functionality
- @specs/002-backend-integration-spec - Backend integration patterns
- @specs/003-chatkit-frontend-integration - Frontend integration
- @specs/004-ai-header-auth-nav - Authentication system
- @specs/005-phase-iv-kubernetes - Previous Kubernetes deployment specification

External systems:
- Better Auth for user authentication
- Kafka/Redpanda for event streaming
- Dapr for service mesh and component abstraction
- Neon PostgreSQL for primary data storage
- Kubernetes for container orchestration

## 9. Risks, Open Questions & Decisions Needed
1. **Risk**: Event processing latency could impact real-time user experience - Mitigation: Implement proper monitoring and alerting for event processing delays
2. **Risk**: Complex recurring task logic could lead to performance issues with large datasets - Mitigation: Implement efficient indexing and background processing
3. **Open Question**: What is the maximum frequency allowed for recurring tasks? (hourly, daily minimum?)

## 10. Change Log
- 2026-02-03 – Version 1.0 – Initial specification for Phase V Advanced Cloud Deployment – Specification Architect