---
id: 001
title: "Update to Phase IV"
stage: constitution
date_iso: "2026-02-03"
surface: "agent"
model: "claude-opus-4-5-20251101"
feature: "none"
branch: "003-chatkit-frontend-integration"
user: "user"
command: "/sp.constitution"
labels:
  - "constitution"
  - "phase-iv"
  - "kubernetes"
  - "deployment"

links:
  spec: null
  ticket: null
  adr: null
  pr: null

files_yaml:
  - ".specify/memory/constitution.md"
  - "history/prompts/constitution/001-update-to-phase-iv.constitution.prompt.md"

tests_yaml:
  - "constitution validation"
  - "template consistency check"

outcome: "Successfully updated constitution to incorporate Phase IV (Local Kubernetes Deployment) while preserving all existing Phase I-III rules"
evaluation: "Constitution properly updated with new Phase IV principles while maintaining backward compatibility"
---

## PROMPT_TEXT

Update /sp.constitution to formally incorporate Phase IV (Local Kubernetes Deployment) as an authoritative execution phase while preserving all existing Phase I–III rules without modification. The updated constitution must explicitly enforce that Phase IV work is infrastructure-only and strictly limited to containerization, Docker image management, Helm chart creation, and Minikube-based Kubernetes deployment of the existing frontend and backend. Claude Code must follow a spec-driven, agentic workflow (read → specify → plan → task → implement) with no manual coding, and must use existing agents and skills for Docker, Kubernetes, Helm, debugging, and validation wherever applicable. The constitution must mandate local deployment using Minikube, Docker Desktop, Helm charts, and AI-assisted DevOps tools (kubectl-ai, kagent, and Docker AI Agent Gordon when available), enforce a clean and predefined project structure, prohibit UI or business-logic changes, and require reproducible, prompt-only execution.

## RESPONSE_TEXT

Updated the project constitution to incorporate Phase IV (Local Kubernetes Deployment) while preserving all existing Phase I-III rules. The new constitution includes:

- Added Core Principle VII: Infrastructure-Only Containerization and Deployment
- Added comprehensive Kubernetes Deployment Standards
- Added Docker Image Management requirements
- Added Helm Chart Creation standards
- Added Minikube Standards
- Added AI-Assisted DevOps Tool Integration requirements
- Updated version from 2.0.0 to 3.0.0
- Maintained all existing principles and technical standards from Phase III
- Preserved the agentic workflow requirements
- Enforced infrastructure-only scope with prohibition of UI/business logic changes