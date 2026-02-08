#!/bin/bash

# Script to deploy the Todo Chatbot application to Minikube

set -e  # Exit on any error

echo "Starting deployment to Minikube..."

# Check if Minikube is running
if ! minikube status &>/dev/null; then
    echo "Minikube is not running. Starting Minikube..."
    minikube start
fi

# Enable ingress addon in Minikube
echo "Enabling ingress addon..."
minikube addons enable ingress

# Load Docker images into Minikube
echo "Loading Docker images into Minikube..."
eval $(minikube docker-env)
docker build -t todo-frontend:latest ../app
docker build -t todo-backend:latest ../backend

# Navigate to the Helm chart directory
cd ../..

# Install or upgrade the Helm release
echo "Installing/upgrading Helm release..."
helm upgrade --install todo-app ./helm/todo-app --values ./helm/todo-app/values.yaml --set frontend.image.tag=latest --set backend.image.tag=latest

echo "Deployment completed!"
echo "To access the application, run: minikube tunnel (in a separate terminal)"
echo "Then visit http://localhost in your browser."