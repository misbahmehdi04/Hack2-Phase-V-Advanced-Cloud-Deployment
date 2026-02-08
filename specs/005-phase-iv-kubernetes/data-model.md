# Phase IV Data Model

## Kubernetes Resources

### Frontend Deployment
- **kind**: Deployment
- **name**: todo-frontend
- **containers**:
  - name: frontend
  - image: todo-frontend:latest
  - ports: [3000]
  - envFrom: [ConfigMap, Secret references]
- **replicas**: 1 (configurable)
- **resources**:
  - requests: {cpu: "100m", memory: "128Mi"}
  - limits: {cpu: "500m", memory: "512Mi"}

### Backend Deployment
- **kind**: Deployment
- **name**: todo-backend
- **containers**:
  - name: backend
  - image: todo-backend:latest
  - ports: [8000]
  - envFrom: [ConfigMap, Secret references]
- **replicas**: 1 (configurable)
- **resources**:
  - requests: {cpu: "100m", memory: "256Mi"}
  - limits: {cpu: "1000m", memory: "1Gi"}

### Frontend Service
- **kind**: Service
- **name**: todo-frontend-service
- **selector**: app=todo-frontend
- **ports**:
  - port: 80
  - targetPort: 3000
- **type**: ClusterIP

### Backend Service
- **kind**: Service
- **name**: todo-backend-service
- **selector**: app=todo-backend
- **ports**:
  - port: 80
  - targetPort: 8000
- **type**: ClusterIP

### Frontend ConfigMap
- **kind**: ConfigMap
- **name**: todo-frontend-config
- **data**:
  - NEXT_PUBLIC_BASE_URL: {value}
  - NEXT_PUBLIC_SITE_URL: {value}

### Backend ConfigMap
- **kind**: ConfigMap
- **name**: todo-backend-config
- **data**:
  - FRONTEND_URL: {value}
  - BACKEND_URL: {value}

### Backend Secret
- **kind**: Secret
- **name**: todo-backend-secret
- **data**:
  - DATABASE_URL: {encrypted}
  - BETTER_AUTH_SECRET: {encrypted}
  - OPENROUTER_API_KEY: {encrypted}

### Ingress
- **kind**: Ingress
- **name**: todo-app-ingress
- **rules**:
  - host: localhost
  - paths:
    - path: /
      pathType: Prefix
      backend:
        service:
          name: todo-frontend-service
          port:
            number: 80
    - path: /api
      pathType: Prefix
      backend:
        service:
          name: todo-backend-service
          port:
            number: 80

## Docker Image Specifications

### Frontend Image
- **Dockerfile location**: /app/Dockerfile
- **Build context**: /app
- **Base image**: node:18-alpine (or similar lightweight image)
- **Exposed port**: 3000
- **Environment variables**: NEXT_PUBLIC_* variables

### Backend Image
- **Dockerfile location**: /backend/Dockerfile
- **Build context**: /backend
- **Base image**: python:3.11-slim (or similar lightweight image)
- **Exposed port**: 8000
- **Environment variables**: All non-public configuration variables

## Validation Rules

### Deployment Validation
- All required environment variables must be provided
- Resource limits must not exceed cluster capacity
- Image pull secrets must be valid if using private registries

### Service Validation
- Service ports must match container ports
- Selectors must match deployment labels
- No port conflicts with other services

### Security Validation
- Sensitive data must be stored in Secrets, not ConfigMaps
- Images must come from trusted sources
- Minimal privileges must be granted to containers