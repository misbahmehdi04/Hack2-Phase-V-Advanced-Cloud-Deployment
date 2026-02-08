# Todo Chatbot Helm Chart

This Helm chart deploys the Todo Chatbot application to Kubernetes, consisting of a Next.js frontend and a FastAPI backend.

## Prerequisites

- Kubernetes 1.19+
- Helm 3.0+
- Minikube (for local deployment)

## Configuration

The following table lists the configurable parameters of the todo-app chart and their default values.

### Frontend Parameters

| Parameter                      | Description                                     | Default                             |
| ------------------------------ | ----------------------------------------------- | ----------------------------------- |
| `frontend.replicaCount`        | Number of frontend replicas                     | `1`                                 |
| `frontend.image.repository`    | Frontend image repository                       | `todo-frontend`                     |
| `frontend.image.pullPolicy`    | Frontend image pull policy                      | `IfNotPresent`                      |
| `frontend.image.tag`           | Frontend image tag                              | `""`                                |
| `frontend.service.type`        | Frontend service type                           | `ClusterIP`                         |
| `frontend.service.port`        | Frontend service port                           | `80`                                |

### Backend Parameters

| Parameter                     | Description                                     | Default                             |
| ----------------------------- | ----------------------------------------------- | ----------------------------------- |
| `backend.replicaCount`        | Number of backend replicas                      | `1`                                 |
| `backend.image.repository`    | Backend image repository                        | `todo-backend`                      |
| `backend.image.pullPolicy`    | Backend image pull policy                       | `IfNotPresent`                      |
| `backend.image.tag`           | Backend image tag                               | `""`                                |
| `backend.service.type`        | Backend service type                            | `ClusterIP`                         |
| `backend.service.port`        | Backend service port                            | `80`                                |

### Configuration Parameters

| Parameter                     | Description                                     | Default                             |
| ----------------------------- | ----------------------------------------------- | ----------------------------------- |
| `config.frontend.NEXT_PUBLIC_BASE_URL` | Base URL for frontend API calls            | `"http://localhost:3000"`           |
| `config.frontend.NEXT_PUBLIC_SITE_URL` | Site URL for authentication redirects      | `"http://localhost:3000"`           |
| `config.backend.FRONTEND_URL` | Frontend URL for CORS and redirects             | `"http://localhost:3000"`           |
| `config.backend.BACKEND_URL`  | Backend service URL                             | `"http://localhost:8000"`           |

### Secrets Parameters

| Parameter                     | Description                                     | Default                             |
| ----------------------------- | ----------------------------------------------- | ----------------------------------- |
| `secrets.databaseUrl`         | Database connection string                      | `""`                                |
| `secrets.betterAuthSecret`    | Better Auth secret                              | `""`                                |
| `secrets.openrouterApiKey`    | OpenRouter API key                              | `""`                                |

## Installing the Chart

To install the chart with the release name `todo-app`:

```bash
helm install todo-app ./helm/todo-app --values ./helm/todo-app/values.yaml
```

## Upgrading the Chart

To upgrade the chart:

```bash
helm upgrade todo-app ./helm/todo-app --values ./helm/todo-app/values.yaml
```

## Uninstalling the Chart

To uninstall/delete the `todo-app` release:

```bash
helm delete todo-app
```

## Local Development with Minikube

For local development, you can use the provided script:

```bash
# Make the script executable
chmod +x ./helm/todo-app/deploy-to-minikube.sh

# Run the deployment script
./helm/todo-app/deploy-to-minikube.sh
```

## Troubleshooting

### Accessing Logs

To view logs of the frontend:
```bash
kubectl logs -l app=todo-frontend
```

To view logs of the backend:
```bash
kubectl logs -l app=todo-backend
```

### Port Forwarding

To access the frontend locally:
```bash
kubectl port-forward svc/todo-app-frontend-service 3000:80
```

To access the backend locally:
```bash
kubectl port-forward svc/todo-app-backend-service 8000:80
```