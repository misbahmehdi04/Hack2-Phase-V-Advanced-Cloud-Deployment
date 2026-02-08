# Phase IV Quickstart Guide

## Prerequisites

Before deploying the Todo Chatbot application to Kubernetes, ensure you have the following installed:

- Docker
- Minikube
- Helm
- kubectl

## Setup Instructions

### 1. Start Minikube

```bash
minikube start
```

### 2. Build Docker Images

First, build the Docker images for both frontend and backend:

```bash
# Build frontend image
cd app
docker build -t todo-frontend:latest .
cd ..

# Build backend image
cd backend
docker build -t todo-backend:latest .
cd ..
```

### 3. Load Images into Minikube

```bash
# Load frontend image
minikube image load todo-frontend:latest

# Load backend image
minikube image load todo-backend:latest
```

### 4. Create Helm Values File

Create a `values.yaml` file with your configuration:

```yaml
frontend:
  replicaCount: 1
  image:
    repository: todo-frontend
    tag: latest
  service:
    port: 80
  resources:
    requests:
      cpu: 100m
      memory: 128Mi
    limits:
      cpu: 500m
      memory: 512Mi

backend:
  replicaCount: 1
  image:
    repository: todo-backend
    tag: latest
  service:
    port: 80
  resources:
    requests:
      cpu: 100m
      memory: 256Mi
    limits:
      cpu: 1000m
      memory: 1Gi

config:
  frontend:
    NEXT_PUBLIC_BASE_URL: "http://localhost:3000"
    NEXT_PUBLIC_SITE_URL: "http://localhost:3000"
  backend:
    FRONTEND_URL: "http://localhost:3000"
    BACKEND_URL: "http://localhost:8000"

secrets:
  DATABASE_URL: "your-neon-db-url"
  BETTER_AUTH_SECRET: "your-auth-secret"
  OPENROUTER_API_KEY: "your-openrouter-key"
```

### 5. Install the Helm Chart

```bash
helm install todo-app ./helm/todo-app -f values.yaml
```

### 6. Access the Application

Enable ingress addon in Minikube:

```bash
minikube addons enable ingress
```

Access the application:

```bash
minikube tunnel
```

Then visit `http://localhost` to access the application.

## Verification Steps

1. Check if all pods are running:
   ```bash
   kubectl get pods
   ```

2. Check if services are available:
   ```bash
   kubectl get services
   ```

3. Check if ingress is configured:
   ```bash
   kubectl get ingress
   ```

4. Verify application functionality by accessing the frontend and testing all features.

## Troubleshooting

### Pods not starting
- Check pod logs: `kubectl logs <pod-name>`
- Verify image exists: `kubectl describe pod <pod-name>`

### Ingress not working
- Ensure minikube tunnel is running
- Check ingress status: `kubectl get ingress`

### Environment variables not set
- Verify ConfigMaps and Secrets: `kubectl get configmaps,secrets`
- Check values file for correct formatting