# Current Architecture Analysis: Multi-Agent System (LangGraph Foundation)

## 1. Executive Summary & Attribution
This document captures the complete architectural baseline of the original open-source repository:
- **Source Repository**: `https://github.com/AkhileshMalthi/multi-agent-system-using-langgraph`
- **Original Author**: Akhilesh Malthi
- **License**: MIT License
- **Transformation Target**: **AgentFlow AI — Multi-Agent Research & Decision Intelligence Platform**

---

## 2. Existing Architecture Overview

The base repository implements a foundational 3-agent orchestration pipeline designed to research topics (primarily LangGraph vs CrewAI or keyword-extracted topics), draft a technical summary, pause for human approval, and complete the workflow.

```
[User / API Client]
       | (POST /api/v1/tasks)
       v
  [FastAPI API] ---- (Enqueues Celery Task) ----> [Redis Broker]
       |                                                |
       v (Stores task PENDING)                          v
 [PostgreSQL DB]                                 [Celery Worker]
                                                        |
                                                        v
                                             [LangGraph StateGraph]
                                                        |
                                       +----------------+----------------+
                                       |                                 |
                                       v                                 v
                               [Research Agent]                 [Writing Agent]
                                (LLM / Search)                    (Synthesis)
                                       |                                 |
                                       +----------------+----------------+
                                                        |
                                                        v
                                                 [Approval Node]
                                              (interrupt / resume)
                                                        |
                                          +-------------+-------------+
                                          |                           |
                                          v                           v
                                   [Finalize Node]              [Failed Node]
                                    (COMPLETED)                   (FAILED)
```

---

## 3. Existing Components & Directory Structure

```
├── .devcontainer/             # Devcontainer configuration
├── .github/workflows/ci.yml   # Basic GitHub actions CI
├── assets/                    # System architecture diagram
├── scripts/demo_client.py     # Python script demonstrating polling API
├── src/
│   ├── agents/
│   │   ├── prompt_analyzer.py # Keyword and basic LLM prompt parser
│   │   ├── research_agent.py  # Research node with retry logic
│   │   ├── state.py           # WorkflowState TypedDict and status enum
│   │   ├── tools.py           # llm_research, search_general with flaky mock
│   │   ├── workflow.py        # LangGraph StateGraph, MemorySaver checkpointer
│   │   └── writing_agent.py   # Writing node with 4 template formats
│   ├── api/
│   │   ├── routes/tasks.py    # POST /tasks, GET /tasks/{id}, POST /tasks/{id}/approve
│   │   ├── main.py            # FastAPI entry point, lifespan, /health, /ws/tasks/{id}
│   │   ├── schemas.py         # Pydantic schemas for request/response
│   │   └── websocket.py       # WebSocket connection manager and Redis subscriber
│   ├── database/
│   │   ├── connection.py      # Async and Sync SQLAlchemy engine sessions
│   │   ├── crud.py            # Async CRUD helper functions
│   │   └── models.py          # Task SQLAlchemy model (id, prompt, status, result, agent_logs)
│   ├── shared/
│   │   ├── llm_provider.py    # OpenAI and Groq chat model factory
│   │   ├── logger.py          # Structured logging and Redis event publishing
│   │   └── redis_client.py    # Redis workspace caching and pub/sub helpers
│   └── worker/
│       └── celery_app.py      # Celery task runner for execute_workflow and resume_workflow
├── tests/
│   ├── conftest.py            # SQLite test engine fixtures
│   ├── test_api.py            # API endpoint integration tests
│   ├── test_database.py       # SQLAlchemy CRUD model tests
│   ├── test_e2e.py            # End-to-end simulated workflow tests
│   └── test_workflow.py       # Tool, state, and node unit tests
├── docker-compose.yml         # Postgres, Redis, FastAPI, Celery
├── Dockerfile                 # Python 3.13 / uv based container
└── pyproject.toml             # Dependencies declaration
```

---

## 4. Existing Technologies & Capabilities

| Layer | Technologies Used | Notes |
|---|---|---|
| **Orchestration** | LangGraph 1.0+, LangChain 1.2+ | StateGraph, `interrupt()`, `Command(resume=...)` |
| **Backend API** | FastAPI 0.128+, Uvicorn, WebSockets | Async routes, WebSocket live streaming |
| **Worker / Queue** | Celery 5.6+, Redis 7 | Asynchronous workflow execution |
| **Database** | PostgreSQL 15, SQLAlchemy 2.0+ (asyncpg, psycopg2) | Single `tasks` table with JSONB logs |
| **Cache & Pub/Sub**| Redis 7 | Workspace key-value store + task channel pub/sub |
| **LLM Integrations**| Groq (`llama-3.3-70b-versatile`), OpenAI (`gpt-4o-mini`) | Basic fallback switch |
| **Testing** | Pytest, Pytest-Asyncio, In-Memory SQLite | Unit and mock-based E2E tests |

---

## 5. Existing APIs & Endpoints

- `POST /api/v1/tasks`: Submit a prompt, creates a DB record with status `PENDING`, queues Celery task, returns HTTP 202.
- `GET /api/v1/tasks/{task_id}`: Retrieve task status, draft/result, and agent audit logs.
- `POST /api/v1/tasks/{task_id}/approve`: Submit human decision (`approved: bool`, `feedback: str`), resumes workflow via Celery.
- `GET /health`: Basic health check (`{"status": "healthy"}`).
- `WS /ws/tasks/{task_id}`: WebSocket connection streaming real-time status and logs.

---

## 6. Detailed Gap Analysis vs Target "AgentFlow AI" Platform

| Requirement | Existing Foundation | Target AgentFlow AI Transformation |
|---|---|---|
| **Specialist Agents** | 2 agents (Research, Writing) + Analyzer | **7 Specialized Agents**: Supervisor, Research, Analysis, RAG, Fact-Check, Reviewer, Report Agent |
| **Dynamic Routing** | Fixed linear flow (Research -> Writing -> Approval -> Finalize) | **Supervisor-led dynamic DAG** routing based on intent (Simple, Comparison, Document RAG, Deep Decision) |
| **RAG Pipeline** | None | **Full RAG System (`src/rag/`)**: Multi-format parser (PDF, TXT, DOCX), semantic chunking, vector embeddings, similarity search, citations |
| **Persistent Memory & State** | Basic TypedDict with minimal fields | **Rich typed WorkflowState**: Subtasks, specialist outputs, citations, confidence scores, cost/token metrics, approval metadata |
| **Observability & Cost Tracking** | Plain Redis log strings | **Token & Cost Tracking Engine (`src/shared/cost_tracker.py`)**: Real measurements per agent, model cost calculation, execution timelines |
| **Frontend UI** | None (CLI script only) | **Full Enterprise Dashboard**: Modern Dark/Glassmorphism UI, pipeline DAG visualizer, approval panel, document uploader, report generator |
| **Evaluation Suite** | None | **Executable benchmark suite (`evals/run.py`)**: Automated metrics for routing, RAG retrieval, citations, fact-checking, and cost |
| **Database Models** | Single `tasks` table | Enhanced tasks schema + document metadata + execution metrics |

---

## 7. Migration & Preservation Strategy

### What Will Be Retained:
1. Core PostgreSQL + Redis + Celery + FastAPI async architecture.
2. LangGraph `StateGraph`, `interrupt()`, and `Command` human-in-the-loop paradigm.
3. Original MIT License and attribution to `AkhileshMalthi`.
4. Existing test patterns and async database fixtures.

### What Will Be Substantially Modified:
1. `src/agents/workflow.py` & `src/agents/state.py`: Enhanced into a dynamic multi-agent DAG with supervisor routing, parallel nodes, and reviewer loops.
2. `src/agents/research_agent.py` & `src/agents/writing_agent.py`: Upgraded to produce structured evidence, citations, and analytical decision matrices.
3. `src/database/models.py` & `crud.py`: Extended with token metrics, cost tracking, document links, and evaluation results.
4. `src/worker/celery_app.py`: Upgraded to handle multi-agent state transitions, RAG queries, and token tracking.

### What Will Be Added (New Components):
1. `src/agents/supervisor.py`: Supervisor agent decomposing tasks and routing dynamically.
2. `src/agents/analysis_agent.py`: Decision matrix and comparative analysis specialist.
3. `src/agents/rag_agent.py`: Knowledge retrieval specialist with source grounding.
4. `src/agents/fact_check_agent.py`: Evidence verification and hallucination detection.
5. `src/agents/reviewer_agent.py`: Quality control, completeness, and rework-triggering agent.
6. `src/agents/report_agent.py`: Comprehensive decision intelligence report generator.
7. `src/rag/`: Complete RAG pipeline (`ingestion.py`, `chunking.py`, `embeddings.py`, `retrieval.py`, `citations.py`).
8. `src/shared/cost_tracker.py`: Real token measurement, cost calculation, and latency tracking.
9. `src/frontend/`: Full-featured modern enterprise web UI with live execution streaming.
10. `evals/`: Evaluation benchmark dataset and executable evaluation suite (`run.py`).
11. `docs/`: Comprehensive architecture, workflow, API, ADR, security, and deployment documentation.
