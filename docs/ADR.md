# Architecture Decision Records (ADR)

## ADR-001: LangGraph for Multi-Agent Orchestration
- **Status:** Accepted
- **Context:** Complex decision queries require dynamic decomposition, parallel tool retrieval, quality assurance review gates, and human-in-the-loop approvals.
- **Decision:** Use LangGraph `StateGraph` with custom typed `WorkflowState`, conditional routing edges, and native `interrupt()` / `Command(resume=...)` support.
- **Consequences:** Provides deterministic state transitions, inspectable agent graph DAGs, and seamless pause/resume capabilities over basic linear pipelines.

## ADR-002: Dual PostgreSQL & SQLite Persistence Strategy
- **Status:** Accepted
- **Context:** Production environments require robust concurrency (PostgreSQL 15 via asyncpg/psycopg2), while local developer onboarding and CI test suites require zero-dependency instant execution.
- **Decision:** Implement SQLAlchemy 2.0 declarative models using platform-independent GUID/JSON column types with automatic SQLite fallback when PostgreSQL is not configured.
- **Consequences:** 100% test suite reliability without requiring external database services while maintaining full PostgreSQL production deployment readiness.

## ADR-003: Grounded Document RAG Pipeline with Verbatim Citations
- **Status:** Accepted
- **Context:** LLMs produce hallucinations when answering questions about internal or uploaded documents.
- **Decision:** Build a dedicated RAG pipeline (`src/rag/`) with multi-format parsing (PDF, DOCX, TXT), recursive semantic chunking, dense vector representations, and automated citation link extraction.
- **Consequences:** Ensures verifiable, grounded factual output in the final decision report.

## ADR-004: Real Token Measurement & Provider Cost Tracking
- **Status:** Accepted
- **Context:** Character estimation for LLM tokens is inaccurate and misleading.
- **Decision:** Extract exact token usage from official LangChain `response_metadata` and calculate exact costs using configurable published developer pricing tables (OpenAI and Groq).
- **Consequences:** Transparent, trustworthy operational expenditure reporting per agent and per workflow.

## ADR-005: Embedded Enterprise Frontend Served via FastAPI
- **Status:** Accepted
- **Context:** Running separate frontend Node dev servers adds local setup friction and container dependencies.
- **Decision:** Build a sleek, responsive enterprise dashboard in vanilla HTML5, CSS3, and JavaScript, mounted directly as a static route within FastAPI.
- **Consequences:** Zero-build frontend; launching FastAPI immediately serves the complete interactive UI out-of-the-box on port 8000.
