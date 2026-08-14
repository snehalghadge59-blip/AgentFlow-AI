# Security & Governance Specification

## 1. Zero Secret Invalidation Policy
- No API keys, passwords, private keys, or tokens are committed to source control.
- All secrets are injected dynamically via environment variables (`.env` or container runtime secrets).
- `.gitignore` strictly blocks all `.env` files while tracking `.env.example` with placeholder values only.

## 2. Human-in-the-Loop Governance Guardrails
- High-risk tasks (e.g. migration, deletions, production changes, budget allocations) trigger an automatic execution halt via LangGraph `interrupt()`.
- Resuming requires explicit human approval via `POST /api/v1/tasks/{id}/approve` with full audit logs.

## 3. Input Validation & File Upload Security
- Strict payload validation using Pydantic v2 schemas.
- File upload limits enforced (maximum 20MB per document).
- MIME type and file extension validation on uploaded documents (PDF, DOCX, TXT, MD).

## 4. CORS & API Hardening
- Configurable CORS middleware for browser origin access.
- Safe error handling: Internal server errors do not leak stack traces or environment variables to client responses.
