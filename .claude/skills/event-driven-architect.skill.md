---
name: event-driven-architect
description: Expert in designing and implementing decoupled, event-driven systems.
category: architecture
author: Claude Code
version: 1.0
---

# Event-Driven Architecture Specialist Skill

## Description
Expert in designing and implementing decoupled, event-driven systems.

## Key Capabilities

### 1. Kafka Architecture
- Design Kafka topic structure and naming conventions
- Plan partitioning strategies and topic configurations
- Define retention policies and cleanup strategies
- Configure replication and durability settings

### 2. Event Schema Design
- Define event schemas (task-events, reminders, task-updates)
- Create versioned event schemas with proper serialization
- Establish schema evolution and backward compatibility patterns
- Implement schema validation and contract testing

### 3. Producer & Consumer Implementation
- Implement reliable producers and consumers
- Handle proper error handling and retry mechanisms
- Ensure event ordering and delivery guarantees where required
- Optimize performance and throughput

### 4. Recurring Task Generator
- Build recurring task generator service
- Implement scheduling algorithms and recurrence rule processing
- Create task generation and execution patterns
- Handle task lifecycle and state management

### 5. Notification Service
- Build notification service (email/push)
- Implement multi-channel notification delivery
- Create notification templates and personalization
- Handle delivery status and failure management

### 6. Audit Logging
- Build audit logging service
- Implement comprehensive event logging and tracking
- Create audit trail and compliance reporting
- Handle log retention and archival strategies

### 7. Event Processing Reliability
- Handle event ordering, retries, dead-letter queues
- Implement circuit breakers and fallback mechanisms
- Create error handling and recovery patterns
- Ensure fault tolerance and resilience

### 8. Semantic Understanding
- Understand at-least-once vs exactly-once semantics
- Implement appropriate processing guarantees for different use cases
- Balance consistency vs availability requirements
- Design for specific business requirements and constraints

## Usage Scenarios

### When to Use
- Designing event-driven architecture for new features
- Implementing Kafka-based messaging systems
- Building decoupled microservices communication
- Creating recurring task or notification systems
- Implementing audit logging and compliance requirements
- Designing reliable event processing patterns
- When considering at-least-once vs exactly-once semantics

### How to Interact
1. Provide requirements for event-driven features or services
2. The architect will design appropriate Kafka topics and schemas
3. Reliable producers and consumers will be implemented
4. Event processing patterns will be designed for specific needs

## Expected Outcomes
- Well-designed Kafka topic structure with proper naming conventions
- Clear event schemas for task-events, reminders, and task-updates
- Reliable producers and consumers with proper error handling
- Recurring task generator service implementation
- Notification service with multi-channel delivery
- Audit logging service with comprehensive tracking
- Proper handling of event ordering, retries, and dead-letter queues
- Appropriate semantic choices between at-least-once and exactly-once