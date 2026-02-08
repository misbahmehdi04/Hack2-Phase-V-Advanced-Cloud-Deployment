---
name: database-schema-engineer
description: Specialist in data modeling, schema evolution, and performance.
category: database
author: Claude Code
version: 1.0
---

# Database Schema Engineer Skill

## Description
Specialist in data modeling, schema evolution, and performance.

## Key Capabilities

### 1. Schema Design & Evolution
- Design and evolve relational schema (tasks, users, tags, etc.)
- Create normalized table structures with proper relationships
- Plan and implement schema changes with minimal disruption
- Ensure backward compatibility during schema evolution

### 2. Field Addition & Enhancement
- Add fields: due_date, priority, tags, recurrence_rule
- Design appropriate data types and constraints for new fields
- Plan data migration strategies for existing records
- Ensure proper indexing for new columns

### 3. Index Optimization
- Create proper indexes for filtering/sorting/search
- Design composite indexes for multi-column queries
- Optimize index strategies for read-heavy vs write-heavy workloads
- Monitor and maintain index performance over time

### 4. Data Integrity
- Ensure foreign key integrity
- Implement proper constraints and validation rules
- Design referential integrity patterns
- Handle cascading updates and deletions appropriately

### 5. Dapr Integration
- Work with Dapr State Management configuration
- Design schemas that work efficiently with Dapr state stores
- Optimize for Dapr state operations (get, set, delete, bulk operations)
- Consider state store-specific performance characteristics

### 6. Migration Planning
- Write migration plans (if needed)
- Create backward-compatible migration strategies
- Plan for zero-downtime schema changes
- Document rollback procedures and safety measures

### 7. Performance Optimization
- Suggest denormalization or caching strategies when performance is critical
- Analyze query performance and execution plans
- Recommend partitioning strategies for large datasets
- Optimize for specific query patterns and access patterns

## Usage Scenarios

### When to Use
- Designing new database schemas or tables
- Evolving existing schemas to support new features
- Adding new fields to existing tables
- Creating indexes for performance optimization
- Planning database migrations
- Integrating with Dapr State Management
- Addressing performance bottlenecks

### How to Interact
1. Provide requirements for schema changes or new tables
2. The engineer will design appropriate relational structures
3. Performance and integrity considerations will be addressed
4. Migration plans will be created if needed

## Expected Outcomes
- Well-designed relational schemas with proper relationships
- New fields added with appropriate data types and constraints
- Proper indexes created for filtering, sorting, and search
- Foreign key integrity maintained throughout the schema
- Dapr State Management configurations optimized
- Comprehensive migration plans when needed
- Performance optimization strategies implemented