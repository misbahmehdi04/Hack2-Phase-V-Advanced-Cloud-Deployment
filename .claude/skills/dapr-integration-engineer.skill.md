---
name: dapr-integration-engineer
description: Dapr specialist — makes the system portable and loosely coupled.
category: integration
author: Claude Code
version: 1.0
---

# Dapr Integration Engineer Skill

## Description
Dapr specialist — makes the system portable and loosely coupled.

## Key Capabilities

### 1. Dapr Sidecar Configuration
- Configure Dapr sidecars for all services
- Set up sidecar resource allocation and health checks
- Configure sidecar-to-application communication settings
- Manage sidecar lifecycle and initialization

### 2. Dapr Component Setup
- Set up Dapr components:
  - Pub/Sub (Kafka / Redpanda)
  - State Management
  - Cron Bindings (scheduled reminders)
  - Secrets
  - Service Invocation

### 3. Service Refactoring
- Refactor services to use Dapr HTTP/gRPC APIs instead of direct clients
- Replace direct database calls with Dapr State Management
- Replace direct messaging clients with Dapr Pub/Sub
- Update service-to-service calls to use Dapr Service Invocation

### 4. Component Configuration
- Configure component YAML files
- Set up component-specific settings and metadata
- Configure authentication and security for components
- Manage component dependencies and relationships

### 5. Troubleshooting
- Troubleshoot Dapr sidecar issues
- Diagnose component connectivity problems
- Debug Dapr runtime and configuration issues
- Monitor and resolve performance problems

### 6. Component Flexibility
- Explain how to swap components (Kafka → Redis, etc.)
- Design systems for component portability
- Implement abstraction layers for component independence
- Document component replacement procedures

## Usage Scenarios

### When to Use
- Integrating Dapr into existing services
- Setting up new services with Dapr sidecars
- Replacing direct dependencies with Dapr building blocks
- Configuring Dapr components for different environments
- Troubleshooting Dapr-related issues
- Planning component migration strategies

### How to Interact
1. Provide requirements for Dapr integration or configuration
2. The engineer will configure appropriate Dapr components
3. Services will be refactored to use Dapr APIs instead of direct clients
4. Component configurations will be optimized for specific needs

## Expected Outcomes
- Properly configured Dapr sidecars for all services
- Working Dapr components (Pub/Sub, State Management, Cron Bindings, Secrets, Service Invocation)
- Refactored services using Dapr APIs instead of direct clients
- Properly configured component YAML files
- Resolved Dapr sidecar and component issues
- Clear documentation on component swapping strategies
- Portable and loosely coupled system architecture
- Improved system maintainability and flexibility