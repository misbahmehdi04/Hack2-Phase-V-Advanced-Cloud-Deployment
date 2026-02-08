# Todo App Phase V: Advanced Features Documentation

## Overview

This document provides comprehensive documentation for the advanced features implemented in Phase V of the Todo App. These features include recurring tasks, due dates, priorities, tags, search functionality, and event-driven architecture with Dapr integration.

## Table of Contents
1. [Recurring Tasks](#recurring-tasks)
2. [Due Dates](#due-dates)
3. [Priority Management](#priority-management)
4. [Tagging System](#tagging-system)
5. [Search and Filtering](#search-and-filtering)
6. [Event-Driven Architecture](#event-driven-architecture)
7. [Dapr Integration](#dapr-integration)
8. [API Endpoints](#api-endpoints)
9. [Frontend Components](#frontend-components)
10. [Security Considerations](#security-considerations)

## Recurring Tasks

### Feature Description
The recurring tasks feature allows users to create tasks that automatically generate future instances based on a recurrence rule. This eliminates the need to manually re-enter repetitive tasks.

### Implementation Details
- Uses iCalendar RRULE standard for defining recurrence patterns
- Supports daily, weekly, monthly, and yearly recurrence
- Handles complex recurrence patterns with exclusions and exceptions
- Automatically generates future instances based on the recurrence rule

### Usage Examples
```
# Daily recurring task
FREQ=DAILY;INTERVAL=1

# Weekly recurring task on Mondays and Wednesdays
FREQ=WEEKLY;BYDAY=MO,WE

# Monthly recurring task on the 15th of each month
FREQ=MONTHLY;BYMONTHDAY=15

# Yearly recurring task on January 1st
FREQ=YEARLY;BYMONTH=1;BYMONTHDAY=1
```

### API Usage
```javascript
// Create a recurring task
const recurringTask = {
  title: "Team Standup Meeting",
  description: "Daily team standup meeting",
  recurrenceRule: "FREQ=DAILY;INTERVAL=1",
  dueDate: "2026-02-04T09:00:00Z",
  priority: 1
};

fetch('/api/tasks/', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${token}`
  },
  body: JSON.stringify(recurringTask)
});
```

## Due Dates

### Feature Description
Users can assign due dates to tasks with timezone-aware datetime selection. The system displays due dates correctly in the user's local timezone.

### Implementation Details
- Timezone-aware datetime picker in the frontend
- UTC storage in the backend with proper timezone conversion
- Support for both date and datetime specifications
- Visual indicators for tasks approaching their due date

### API Usage
```javascript
// Create a task with due date
const taskWithDueDate = {
  title: "Submit quarterly report",
  description: "Complete and submit the quarterly financial report",
  dueDate: "2026-03-15T23:59:59Z",  // UTC timestamp
  priority: 2
};

fetch('/api/tasks/', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${token}`
  },
  body: JSON.stringify(taskWithDueDate)
});
```

## Priority Management

### Feature Description
Tasks can be assigned one of four priority levels: Low, Medium, High, Urgent. This helps users focus on the most important items first.

### Priority Levels
- **0 - Low**: Can be done when convenient
- **1 - Medium**: Should be done soon
- **2 - High**: Important to complete soon
- **3 - Urgent**: Requires immediate attention

### Implementation Details
- Priority affects task sorting and display
- Visual indicators for different priority levels
- Sorting algorithms consider priority first, then due date

### API Usage
```javascript
// Create a high priority task
const highPriorityTask = {
  title: "Fix critical bug",
  description: "Fix the critical bug that's preventing user login",
  priority: 2,  // High priority
  dueDate: "2026-02-05T12:00:00Z"
};

fetch('/api/tasks/', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${token}`
  },
  body: JSON.stringify(highPriorityTask)
});
```

## Tagging System

### Feature Description
Users can tag tasks with custom labels for organization and filtering. The system provides autocomplete suggestions based on existing tags.

### Implementation Details
- Tag creation and management
- Autocomplete suggestions based on existing tags
- Multiple tags per task
- Tag-based filtering and search
- Tag validation and normalization

### API Usage
```javascript
// Create a task with tags
const taskWithTags = {
  title: "Prepare presentation",
  description: "Prepare slides for the investor meeting",
  tags: ["work", "presentation", "meeting"],
  dueDate: "2026-02-10T14:00:00Z",
  priority: 2
};

fetch('/api/tasks/', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${token}`
  },
  body: JSON.stringify(taskWithTags)
});

// Filter tasks by tags
fetch('/api/tasks/filter?tags=work,meeting', {
  headers: {
    'Authorization': `Bearer ${token}`
  }
});
```

## Search and Filtering

### Feature Description
The application provides full-text search and advanced filtering capabilities to help users quickly find the tasks they need.

### Search Capabilities
- Full-text search across task titles and descriptions
- Tag-based search
- Priority-based filtering
- Due date range filtering
- Completion status filtering
- Combination of multiple filters

### Implementation Details
- Elasticsearch or database-level full-text search
- Advanced filtering with multiple criteria support
- Search result pagination and sorting
- Performance optimization for large datasets

### API Usage
```javascript
// Search tasks
fetch('/api/search?q=important&priority=2&due_after=2026-02-01', {
  headers: {
    'Authorization': `Bearer ${token}`
  }
});

// Advanced filtering
fetch('/api/tasks/filter?priority_min=1&due_before=2026-02-28&completed=false', {
  headers: {
    'Authorization': `Bearer ${token}`
  }
});
```

## Event-Driven Architecture

### Feature Description
The application uses an event-driven architecture with Kafka/Redpanda for asynchronous communication between services, ensuring loose coupling and scalability.

### Event Types
- **task_created**: Published when a new task is created
- **task_updated**: Published when a task is updated
- **task_completed**: Published when a task is marked as completed
- **task_deleted**: Published when a task is deleted
- **reminder_due**: Published when a task reminder is due
- **recurring_task_generated**: Published when a recurring task instance is generated

### Implementation Details
- Kafka/Redpanda for event streaming
- Event schema validation
- Dead letter queue for failed events
- Event processing guarantees (at-least-once delivery)
- Event replay mechanism for troubleshooting

### Event Schema Example
```json
{
  "event_type": "task_created",
  "task_id": "task_abc123",
  "user_id": "user_xyz789",
  "timestamp": "2026-02-03T15:30:00Z",
  "data": {
    "title": "New Task",
    "description": "Task description",
    "due_date": "2026-02-10T00:00:00Z",
    "priority": 1,
    "tags": ["tag1", "tag2"],
    "recurrence_rule": null
  }
}
```

## Dapr Integration

### Feature Description
The application uses Dapr (Distributed Application Runtime) to provide portable microservices building blocks for state management, pub/sub, service invocation, and secrets management.

### Dapr Components Used
- **State Management**: For data persistence with pluggable state stores
- **Pub/Sub**: For event-driven communication between services
- **Secrets**: For secure credential management
- **Service Invocation**: For service-to-service communication with automatic mTLS
- **Bindings**: For integration with external systems

### Configuration
Dapr components are configured in the `dapr/components/` directory with separate configurations for different environments.

### Service Invocation Example
```python
# Using Dapr Service Invocation in Python
from dapr.clients import DaprClient

with DaprClient() as client:
    # Invoke a method on another service
    response = client.invoke_method(
        app_id='notification-service',
        method_name='send-reminder',
        data={'task_id': 'abc123', 'user_id': 'xyz789'},
        http_verb='POST'
    )
```

### State Management Example
```python
# Using Dapr State Management in Python
from dapr.clients import DaprClient

with DaprClient() as client:
    # Save state
    client.save_state(
        store_name='statestore',
        key='user-profile-123',
        value={'name': 'John Doe', 'settings': {...}}
    )

    # Get state
    state = client.get_state(store_name='statestore', key='user-profile-123')
    profile = state.data
```

## API Endpoints

### Task Management Endpoints
- `GET /api/tasks/` - Get all tasks for the user
- `POST /api/tasks/` - Create a new task
- `GET /api/tasks/{task_id}` - Get a specific task
- `PUT /api/tasks/{task_id}` - Update a task
- `DELETE /api/tasks/{task_id}` - Delete a task
- `PATCH /api/tasks/{task_id}/complete` - Mark task as completed

### Advanced Feature Endpoints
- `GET /api/tasks/search` - Search tasks by content
- `GET /api/tasks/filter` - Filter tasks by multiple criteria
- `POST /api/tags/` - Create a new tag
- `GET /api/tags/` - Get all user tags
- `GET /api/tags/autocomplete` - Get tag suggestions for autocomplete

### Event Endpoints
- `GET /api/events/stream` - Stream events for real-time updates
- `POST /api/events/publish` - Publish an event (internal use)

## Frontend Components

### Task Management Components
- **TaskList**: Displays tasks with due dates, priorities, and tags
- **TaskForm**: Form for creating and editing tasks with all advanced features
- **TaskFilter**: Advanced filtering controls for tasks
- **RecurringTaskConfig**: UI for configuring recurrence rules

### Search and Navigation Components
- **SearchBar**: Full-text search with advanced filtering options
- **TagInput**: Autocomplete-enabled tag input with suggestions
- **PrioritySelector**: Visual priority selection component
- **DueDateSelector**: Timezone-aware due date selection

### Real-time Components
- **WebSocketConnection**: Maintains real-time connection for notifications
- **LiveTaskUpdater**: Updates task lists in real-time based on events
- **NotificationCenter**: Displays real-time notifications

## Security Considerations

### Authentication
- All endpoints require JWT token authentication
- Better Auth integration for user management
- Secure token storage and refresh mechanisms

### Authorization
- User data isolation - users can only access their own tasks
- Role-based access controls for administrative functions
- Proper permission checks for all sensitive operations

### Data Protection
- Encryption in transit with TLS 1.3
- Sensitive data encryption at rest
- Input validation and sanitization to prevent injection attacks
- Rate limiting to prevent abuse

### Event Security
- Secure event publishing and consumption
- Event validation and schema enforcement
- Protection against unauthorized event access

## Deployment Architecture

### Local Development (Minikube)
- Dapr sidecars for all services
- Kafka/Redpanda for event streaming
- PostgreSQL for primary data storage
- Redis for caching and session management

### Cloud Deployment (AKS/GKE/OKE)
- Containerized services with Docker
- Kubernetes deployment with Helm charts
- Ingress configuration for external access
- Horizontal Pod Autoscaler for scaling
- Managed database services
- Cloud-native monitoring and logging

### CI/CD Pipeline
- GitHub Actions for automated builds
- Automated testing at multiple levels
- Security scanning for vulnerabilities
- Automated deployment with rollback capabilities

## Performance Considerations

### Database Optimization
- Proper indexing for common queries
- Connection pooling for database access
- Pagination for large result sets
- Caching for frequently accessed data

### Event Processing
- Asynchronous event processing
- Batch processing for efficiency
- Proper error handling and retry mechanisms
- Dead letter queue for failed events

### Frontend Performance
- Lazy loading of components
- Optimistic updates for better UX
- Proper state management to avoid unnecessary re-renders
- Caching of API responses

## Troubleshooting

### Common Issues
1. **Event processing delays**: Check Kafka/Redpanda cluster health and consumer lag
2. **Dapr sidecar issues**: Verify Dapr runtime is properly installed and configured
3. **Authentication failures**: Check JWT token validity and Better Auth configuration
4. **Performance issues**: Review database indexes and connection pools

### Monitoring and Logging
- Use the provided Grafana dashboards for system health
- Check Loki for application logs
- Monitor event processing metrics
- Review Dapr logs for sidecar issues

## Next Steps

1. Explore the advanced features in the application
2. Review the API documentation for integration possibilities
3. Monitor system performance and adjust configurations as needed
4. Consider implementing additional features based on user feedback

## Support

For additional support, please:
- Check the FAQ section in the main documentation
- Submit issues to the GitHub repository
- Contact the development team through the support channels