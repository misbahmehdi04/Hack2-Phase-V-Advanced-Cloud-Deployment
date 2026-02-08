# Frontend Integration Guidelines

## Overview
This document provides guidelines for frontend developers integrating with the backend API, covering authentication flow, API usage patterns, error handling, and best practices.

## Getting Started

### Environment Configuration
- Set your frontend origin in the `FRONTEND_URL` environment variable
- The backend CORS is configured to allow this origin by default
- Default development origin: `http://localhost:3000`

### Base API URL
- Development: `http://localhost:8000`
- Production: Your deployed backend URL
- All API endpoints are prefixed with `/api/`

## Authentication Flow

### User Registration
```javascript
// Register a new user
const registerUser = async (email, password, name) => {
  const response = await fetch('http://localhost:8000/api/auth/signup', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      email,
      password,
      name
    })
  });

  if (response.ok) {
    const userData = await response.json();
    // Store JWT token in localStorage or secure storage
    localStorage.setItem('token', userData.token);
    return userData;
  } else {
    const error = await response.json();
    throw new Error(error.detail);
  }
};
```

### User Login
```javascript
// Login existing user
const loginUser = async (email, password) => {
  const response = await fetch('http://localhost:8000/api/auth/login', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      email,
      password
    })
  });

  if (response.ok) {
    const userData = await response.json();
    // Store JWT token in localStorage or secure storage
    localStorage.setItem('token', userData.token);
    return userData;
  } else {
    const error = await response.json();
    throw new Error(error.detail);
  }
};
```

### Token Management
```javascript
// Check if user is authenticated
const isAuthenticated = () => {
  const token = localStorage.getItem('token');
  if (!token) return false;

  // Decode token to check expiration (optional)
  try {
    const payload = JSON.parse(atob(token.split('.')[1]));
    const now = Math.floor(Date.now() / 1000);
    return payload.exp > now;
  } catch (e) {
    return false;
  }
};

// Get authorization header
const getAuthHeader = () => {
  const token = localStorage.getItem('token');
  return {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json'
  };
};

// Logout user
const logoutUser = () => {
  localStorage.removeItem('token');
};
```

## Task Management API

### Create Task
```javascript
const createTask = async (taskData) => {
  const response = await fetch('http://localhost:8000/api/tasks', {
    method: 'POST',
    headers: getAuthHeader(),
    body: JSON.stringify(taskData)
  });

  if (response.ok) {
    return await response.json();
  } else {
    const error = await response.json();
    throw new Error(error.detail);
  }
};
```

### Get Tasks (with filtering and pagination)
```javascript
const getTasks = async (filters = {}) => {
  const params = new URLSearchParams();

  if (filters.status) params.append('status_filter', filters.status);
  if (filters.priority) params.append('priority_filter', filters.priority);
  if (filters.limit) params.append('limit', filters.limit);
  if (filters.offset) params.append('offset', filters.offset);

  const queryString = params.toString();
  const url = `http://localhost:8000/api/tasks${queryString ? '?' + queryString : ''}`;

  const response = await fetch(url, {
    headers: getAuthHeader()
  });

  if (response.ok) {
    return await response.json();
  } else {
    const error = await response.json();
    throw new Error(error.detail);
  }
};
```

### Get Single Task
```javascript
const getTask = async (taskId) => {
  const response = await fetch(`http://localhost:8000/api/tasks/${taskId}`, {
    headers: getAuthHeader()
  });

  if (response.ok) {
    return await response.json();
  } else {
    const error = await response.json();
    throw new Error(error.detail);
  }
};
```

### Update Task
```javascript
const updateTask = async (taskId, updateData) => {
  const response = await fetch(`http://localhost:8000/api/tasks/${taskId}`, {
    method: 'PATCH',
    headers: getAuthHeader(),
    body: JSON.stringify(updateData)
  });

  if (response.ok) {
    return await response.json();
  } else {
    const error = await response.json();
    throw new Error(error.detail);
  }
};
```

### Delete Task
```javascript
const deleteTask = async (taskId) => {
  const response = await fetch(`http://localhost:8000/api/tasks/${taskId}`, {
    method: 'DELETE',
    headers: getAuthHeader()
  });

  if (response.ok) {
    return await response.json();
  } else {
    const error = await response.json();
    throw new Error(error.detail);
  }
};
```

## Error Handling

### Common Error Patterns
```javascript
// Generic API call wrapper with error handling
const apiCall = async (url, options = {}) => {
  try {
    const response = await fetch(url, options);

    // Handle different status codes
    if (response.status === 401) {
      // Token expired or invalid - redirect to login
      localStorage.removeItem('token');
      window.location.href = '/login';
      return null;
    }

    if (response.status === 403) {
      // Forbidden - show access denied message
      throw new Error('Access denied. Please check your permissions.');
    }

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || 'An error occurred');
    }

    return await response.json();
  } catch (error) {
    if (error instanceof TypeError) {
      // Network error
      throw new Error('Network error. Please check your connection.');
    }
    throw error;
  }
};
```

### Error Display Patterns
- Show validation errors near the relevant form fields
- Display general error messages in a toast notification
- Show specific error messages for authentication failures
- Provide clear retry options for network errors

## Loading and Empty States

### Loading States
```javascript
const [loading, setLoading] = useState(false);

const fetchTasks = async () => {
  setLoading(true);
  try {
    const tasks = await getTasks();
    setTasks(tasks.data);
  } finally {
    setLoading(false);
  }
};
```

### Empty States
```javascript
const TaskList = ({ tasks }) => {
  if (tasks.length === 0) {
    return (
      <div className="empty-state">
        <h3>No tasks yet</h3>
        <p>Get started by creating your first task!</p>
      </div>
    );
  }

  return (
    <div className="task-list">
      {tasks.map(task => (
        <TaskItem key={task.id} task={task} />
      ))}
    </div>
  );
};
```

## Pagination Implementation
```javascript
const [tasks, setTasks] = useState([]);
const [pagination, setPagination] = useState({
  total: 0,
  limit: 20,
  offset: 0,
  has_next: false
});

const loadTasks = async (page = 0) => {
  setLoading(true);
  try {
    const offset = page * pagination.limit;
    const result = await getTasks({
      limit: pagination.limit,
      offset
    });

    setTasks(result.data);
    setPagination({
      total: result.total,
      limit: result.limit,
      offset: result.offset,
      has_next: result.has_next
    });
  } finally {
    setLoading(false);
  }
};
```

## Best Practices

### HTTP Client Setup
```javascript
// Create a reusable API client
class ApiClient {
  constructor(baseURL) {
    this.baseURL = baseURL;
  }

  async request(endpoint, options = {}) {
    const url = `${this.baseURL}${endpoint}`;
    const defaultOptions = {
      headers: {
        'Content-Type': 'application/json',
      }
    };

    // Add auth header if token exists
    const token = localStorage.getItem('token');
    if (token) {
      defaultOptions.headers.Authorization = `Bearer ${token}`;
    }

    const config = { ...defaultOptions, ...options };

    const response = await fetch(url, config);

    if (response.status === 401) {
      // Handle unauthorized access
      localStorage.removeItem('token');
      window.location.href = '/login';
      throw new Error('Authentication required');
    }

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || `HTTP error! status: ${response.status}`);
    }

    return await response.json();
  }

  // Specific API methods
  auth = {
    login: (credentials) => this.request('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify(credentials)
    }),
    signup: (userData) => this.request('/api/auth/signup', {
      method: 'POST',
      body: JSON.stringify(userData)
    })
  };

  tasks = {
    get: (filters) => {
      const params = new URLSearchParams();
      Object.entries(filters).forEach(([key, value]) => {
        if (value !== undefined && value !== null) {
          params.append(key, value);
        }
      });
      const queryString = params.toString();
      return this.request(`/api/tasks${queryString ? '?' + queryString : ''}`);
    },
    create: (taskData) => this.request('/api/tasks', {
      method: 'POST',
      body: JSON.stringify(taskData)
    }),
    update: (taskId, updateData) => this.request(`/api/tasks/${taskId}`, {
      method: 'PATCH',
      body: JSON.stringify(updateData)
    }),
    delete: (taskId) => this.request(`/api/tasks/${taskId}`, {
      method: 'DELETE'
    })
  };
}

// Usage
const api = new ApiClient('http://localhost:8000');
```

### State Management
- Use consistent state patterns for loading, error, and data states
- Implement optimistic updates for better UX where appropriate
- Handle authentication state globally in your application
- Implement proper cleanup for subscriptions and listeners

### Security Considerations
- Never store JWT tokens in plain text files
- Consider using httpOnly cookies for production (current implementation uses localStorage)
- Validate token expiration on the frontend for better UX
- Implement proper logout functionality that clears all user data

### Performance Tips
- Implement caching for frequently accessed data
- Use pagination to limit data transfer
- Implement proper error boundaries
- Consider implementing request deduplication
- Use efficient data structures for large lists