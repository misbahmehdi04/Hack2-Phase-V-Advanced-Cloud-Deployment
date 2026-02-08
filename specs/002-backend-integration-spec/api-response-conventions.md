# API Response Conventions

## Overview
This document defines the standardized response formats for all backend API endpoints to ensure consistency and predictability for frontend integration.

## Standard Response Formats

### Success Responses

#### Authentication Endpoints
**POST /api/auth/signup**
```json
{
  "id": "uuid-string",
  "email": "user@example.com",
  "name": "Optional User Name",
  "token": "jwt-token-string",
  "created_at": "2026-01-05T12:00:00Z"
}
```

**POST /api/auth/login**
```json
{
  "id": "uuid-string",
  "email": "user@example.com",
  "name": "Optional User Name",
  "token": "jwt-token-string",
  "created_at": "2026-01-05T12:00:00Z"
}
```

#### Task Endpoints
**GET /api/tasks (List)**
```json
{
  "data": [
    {
      "id": "uuid-string",
      "title": "Task Title",
      "description": "Optional description",
      "status": "todo",
      "priority": "medium",
      "due_date": "2026-01-10T00:00:00Z",
      "created_at": "2026-01-05T12:00:00Z",
      "updated_at": "2026-01-05T12:00:00Z",
      "user_id": "uuid-string"
    }
  ],
  "total": 42,
  "limit": 20,
  "offset": 0,
  "has_next": true
}
```

**GET /api/tasks/{id} (Single)**
```json
{
  "id": "uuid-string",
  "title": "Task Title",
  "description": "Optional description",
  "status": "todo",
  "priority": "medium",
  "due_date": "2026-01-10T00:00:00Z",
  "created_at": "2026-01-05T12:00:00Z",
  "updated_at": "2026-01-05T12:00:00Z",
  "user_id": "uuid-string"
}
```

**POST /api/tasks (Create)**
```json
{
  "id": "uuid-string",
  "title": "Task Title",
  "description": "Optional description",
  "status": "todo",
  "priority": "medium",
  "due_date": "2026-01-10T00:00:00Z",
  "created_at": "2026-01-05T12:00:00Z",
  "updated_at": "2026-01-05T12:00:00Z",
  "user_id": "uuid-string"
}
```

**PATCH /api/tasks/{id} (Update)**
```json
{
  "id": "uuid-string",
  "title": "Updated Task Title",
  "description": "Optional description",
  "status": "done",
  "priority": "high",
  "due_date": "2026-01-10T00:00:00Z",
  "created_at": "2026-01-05T12:00:00Z",
  "updated_at": "2026-01-05T13:00:00Z",
  "user_id": "uuid-string"
}
```

**DELETE /api/tasks/{id} (Delete)**
```json
{
  "message": "Task deleted successfully"
}
```

### Error Response Format

All error responses follow the same format:
```json
{
  "detail": "Human-readable error message",
  "status": 400
}
```

### HTTP Status Codes

- **200**: Successful GET, PUT, PATCH requests
- **201**: Successful POST requests (resource created)
- **204**: Successful DELETE requests (no content returned)
- **400**: Bad request (validation errors, malformed request)
- **401**: Unauthorized (invalid/expired JWT token)
- **403**: Forbidden (access to resource not allowed)
- **404**: Not found (resource does not exist)
- **409**: Conflict (resource already exists, e.g., duplicate email)
- **500**: Internal server error (unexpected server error)

## Pagination Format

For all list endpoints that support pagination:
- `data`: Array of items
- `total`: Total number of items available
- `limit`: Number of items per page
- `offset`: Current offset (0-indexed)
- `has_next`: Boolean indicating if more pages exist

## Query Parameters

### Filtering
- `status`: Filter by status (`todo`, `done`)
- `priority`: Filter by priority (`low`, `medium`, `high`)
- `due_date_from`: Filter tasks with due date after this date (ISO format)
- `due_date_to`: Filter tasks with due date before this date (ISO format)

### Pagination
- `limit`: Number of items per page (1-100, default 20)
- `offset`: Offset for pagination (default 0)

### Sorting
- `sort_by`: Field to sort by (`created_at`, `due_date`, `priority`, default `created_at`)
- `sort_order`: Sort order (`asc`, `desc`, default `desc`)

## Authorization Headers

All authenticated endpoints require:
```
Authorization: Bearer <jwt-token>
```

## Content-Type

All requests and responses use:
```
Content-Type: application/json
```