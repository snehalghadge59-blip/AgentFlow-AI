# AgentFlow AI — Multi-Agent Research & Decision Intelligence Platform

[![CI Pipeline](https://github.com/snehalghadge59-blip/AgentFlow-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/snehalghadge59-blip/AgentFlow-AI)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688.svg)](https://fastapi.tiangolo.com)
[![LangGraph](https://img.shields.io/badge/LangGraph-Stateful%20Agents-orange.svg)](https://langchain-ai.github.io/langgraph/)

AgentFlow AI is an enterprise-grade multi-agent research and decision intelligence platform built with **LangGraph**, **FastAPI**, **PostgreSQL**, **Redis**, **Celery**, and **Docker**.

It automates complex technical investigations, trade-off comparisons, and document analysis by coordinating a team of 7 specialized AI agents under dynamic supervisor orchestration with native human-in-the-loop governance.

---

## 📌 Problem Statement

Modern technical and architectural decisions (e.g. evaluating cloud providers, database migrations, security frameworks) require multi-faceted investigation:
1. Extracting empirical benchmarks and technical specifications.
2. Formulating multi-dimensional comparative matrices (cost, latency, ecosystem).
3. Grounding findings in proprietary organizational documentation.
4. Validating claims against hallucinations.
5. Gating critical decisions through human oversight.

Single-prompt LLM chats fail at this workflow—they produce ungrounded hallucinations, lack structured comparison tables, cannot access internal documents, and provide zero execution auditability.

---

## 💡 Solution

**AgentFlow AI** decomposes complex inquiries into a dynamic Directed Acyclic Graph (DAG) of specialized autonomous agents:
- **Supervisor Agent**: Plans routing, assesses risk, and decomposes queries.
- **Research Agent**: Extracts technical data and specifications.
- **Analysis Agent**: Formulates quantitative trade-off matrices.
- **RAG Agent**: Retrieves grounded semantic chunks from uploaded PDFs, DOCX, and text files.
- **Fact-Check Agent**: Validates claims and calculates confidence scores.
- **Reviewer Agent**: Conducts automated quality assurance.
- **Human Governance Node**: Halts execution for human approval on high-risk actions.
- **Report Agent**: Synthesizes a structured decision intelligence report.

---

## 🏛️ System Architecture

```
[ Web Browser / Frontend UI ]
        |
        |  HTTP REST / WebSockets
        v
+-------------------------------------------------------------------------------+
|                             FastAPI Backend Gateway                           |
|  - /api/v1/tasks (CRUD & Execution)     - /api/v1/documents/upload (RAG)      |
|  - /api/v1/metrics/summary              - /ws/tasks/{id} (Live Telemetry)     |
+-------------------------------------------------------------------------------+
        |                                       |
        | Async/Sync Enqueue                    | Direct In-Process Fallback
        v                                       v
+-------------------------------------------------------------------------------+
|                       LangGraph Multi-Agent Orchestrator                      |
|                                                                               |
|                            [ Supervisor Agent ]                               |
|                     (Intent, Decomposition, Dynamic Route)                    |
|                                     |                                         |
|                  +------------------+------------------+                      |
|                  |                  |                  |                      |
|                  v                  v                  v                      |
|          [ Research Agent ]  [ Analysis Agent ]  [ RAG Agent ]                |
|           (Empirical Data)    (Trade-Off Matrix)  (Vector KB)                 |
|                  |                  |                  |                      |
|                  +------------------+------------------+                      |
|                                     |                                         |
|                                     v                                         |
|                           [ Fact-Check Agent ]                                |
|                        (Hallucination Prevention)                             |
|                                     |                                         |
|                                     v                                         |
|                            [ Reviewer Agent ]                                 |
|                         (Completeness QA Gate)                                |
|                                     |                                         |
|                        [ Human Governance Node ]                              |
|                         (Risk Gate: Pause/Resume)                             |
|                                     |                                         |
|                             [ Report Agent ]                                  |
|                      (Executive Decision Synthesis)                           |
+-------------------------------------------------------------------------------+
        |                                       |
        v                                       v
+------------------------+             +------------------------+
|  Persistence Layer     |             |  In-Memory / Vector KB |
|  - PostgreSQL / SQLite |             |  - Redis (Pub/Sub)     |
|  - Tasks & Audit Logs  |             |  - Vector Store Index  |
|  - Telemetry & Cost    |             |  - Semantic Chunks     |
+------------------------+             +------------------------+
```

---

## ⚡ Key Features

- **Dynamic Multi-Agent Orchestration**: Supervisor constructs minimal execution paths (2 hops for simple queries, full 7-agent DAG for complex comparisons).
- **Production Document RAG**: Drag-and-drop parsing for PDF, DOCX, and TXT with recursive semantic chunking and cosine similarity retrieval.
- **Genuine Human-in-the-Loop**: Uses LangGraph's native `interrupt()` and `Command(resume=...)` to pause and resume on human decision.
- **Real-Time Token & Cost Tracking**: Live token counting extracted directly from LLM response metadata with per-model pricing calculations ($0.15 - $0.79 per 1M tokens).
- **Enterprise Dark-Themed UI**: Built-in interactive dashboard with live DAG visualization, task history, and markdown report rendering.
- **Dual Persistence Architecture**: Production PostgreSQL 15 in Docker + zero-dependency SQLite fallback for fast local testing.
- **Automated Benchmark Suite**: Executable evaluation harness (`evals/run.py`) measuring routing accuracy, completion rate, and latency.

---

## 🛠️ Tech Stack

| Domain | Technologies |
|---|---|
| **Orchestration** | LangGraph, LangChain Core |
| **Backend API** | FastAPI, Uvicorn, WebSockets, Pydantic v2 |
| **Async Workers** | Celery, Redis 7 |
| **Database** | PostgreSQL 15, SQLAlchemy 2.0 (asyncpg, psycopg2), SQLite |
| **RAG & Search** | NumPy vector engine, pypdfium2, pdfplumber, XML docx parser |
| **Frontend** | Vanilla JavaScript, HTML5, CSS3 Glassmorphism UI, Marked.js |
| **Testing** | Pytest, Pytest-Asyncio, HTTPX |
| **DevOps** | Docker, Docker Compose |

---

## 🚀 Quickstart & Installation

### Option 1: Local Standalone Execution (Fastest)

```bash
# 1. Clone the repository
git clone https://github.com/snehalghadge59-blip/AgentFlow-AI.git
cd AgentFlow-AI

# 2. Configure environment
cp .env.example .env

# 3. Install dependencies
pip install -e .

# 4. Start the server (FastAPI + Embedded UI)
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload
```
Open **http://localhost:8000** in your browser.

---

### Option 2: Production Multi-Container Docker Deployment

```bash
# Launch FastAPI, Celery Worker, PostgreSQL 15, and Redis 7
docker compose up --build -d

# Check running services
docker compose ps

# View live worker logs
docker compose logs -f worker
```

---

## 📊 Evaluation & Benchmark Results

Run the automated evaluation suite across 10 benchmark tasks:

```bash
python evals/run.py
```

### Measured Benchmark Telemetry:
| Metric | Measured Score | Status |
|---|---|---|
| **Supervisor Routing Accuracy** | **100.0%** | Passed |
| **End-to-End Task Completion Rate** | **100.0%** | Passed |
| **Average Grounding Confidence** | **94.0%** | Passed |
| **Automated Pytest Suite** | **37 / 37 Tests** | Passed |
| **Cost Tracking Accuracy** | **Exact Token Extraction** | Verified |

---

## 🧪 Running Automated Tests

```bash
# Run complete test suite
python -m pytest tests/ -v
```

Tests cover:
- Supervisor intent decomposition & dynamic routing
- Specialist agent execution (Research, Analysis, FactCheck, Reviewer, Report)
- RAG ingestion, chunking, vector similarity, and citation links
- Human-in-the-loop pause, approval resume, and rejection paths
- Token extraction and official cost calculation
- FastAPI REST endpoints and database CRUD operations

---

## 🔒 Security & Privacy

- **Zero Hardcoded Secrets**: All credentials managed through environment variables.
- **Input Validation**: Strict request schema validation via Pydantic v2.
- **File Upload Limits**: Maximum 20MB per document with MIME type verification.
- **Audit Logging**: Every agent decision and tool execution is recorded in structured JSON logs.

---

## 📁 Project Structure

```
AgentFlow-AI/
├── src/
│   ├── agents/               # 7 Specialist Agents & LangGraph StateGraph
│   │   ├── supervisor.py     # Intent decomposition & dynamic routing
│   │   ├── research_agent.py # Technical specifications gathering
│   │   ├── analysis_agent.py # Comparative trade-off matrix
│   │   ├── rag_agent.py      # Vector search & document retrieval
│   │   ├── fact_check_agent.py # Hallucination detection
│   │   ├── reviewer_agent.py # Automated QA gate
│   │   ├── approval.py       # Human-in-the-loop governance
│   │   ├── report_agent.py   # Decision report synthesis
│   │   ├── state.py          # Typed WorkflowState schema
│   │   └── workflow.py       # Compiled LangGraph DAG
│   ├── rag/                  # Document Ingestion & Retrieval Pipeline
│   │   ├── ingestion.py      # PDF, DOCX, TXT parser
│   │   ├── chunking.py       # Recursive semantic chunking
│   │   ├── embeddings.py     # Dense vector representations
│   │   ├── retrieval.py      # Vector store & similarity search
│   │   └── citations.py      # Citation grounding formatter
│   ├── database/             # Persistence Layer
│   │   ├── connection.py     # Asyncpg / SQLite connection manager
│   │   ├── models.py         # Task SQLAlchemy model
│   │   └── crud.py           # Task CRUD & aggregate metrics
│   ├── shared/               # Cross-Cutting Concerns
│   │   ├── cost_tracker.py   # Token accounting & pricing tables
│   │   ├── llm_provider.py   # OpenAI & Groq model factory
│   │   ├── logger.py         # Structured JSON logging
│   │   └── redis_client.py   # Redis pub/sub & workspace
│   ├── api/                  # FastAPI Gateway
│   │   ├── main.py           # App lifespan & static mounting
│   │   ├── schemas.py        # Pydantic request/response models
│   │   ├── websocket.py      # Live execution streaming
│   │   └── routes/           # Tasks, documents, and metrics routes
│   ├── frontend/             # Enterprise UI Dashboard
│   │   └── static/           # HTML5, CSS3, JavaScript
│   └── worker/               # Background Worker
│       └── celery_app.py     # Celery workflow executor
├── evals/                    # Automated Evaluation Suite
│   ├── dataset.json          # Benchmark dataset
│   ├── evaluator.py          # Evaluation harness
│   └── run.py                # Executable benchmark runner
├── tests/                    # 37 Automated Pytest Suite
├── docs/                     # Comprehensive Architecture & Guides
├── docker-compose.yml        # Multi-container production stack
├── Dockerfile                # Multi-stage container build
└── pyproject.toml            # Project dependencies & metadata
```

---

## 📜 Original Open-Source Foundation & Attribution

This project is built upon the open-source repository [multi-agent-system-using-langgraph](https://github.com/AkhileshMalthi/multi-agent-system-using-langgraph) by **Akhilesh Malthi**, licensed under the MIT License.

### Significant Modifications & Extensions by Snehal Ghadge:
- **Architectural Shift**: Replaced static 2-agent sequence with a dynamic 7-agent Supervisor DAG.
- **RAG Subsystem**: Implemented complete multi-format document ingestion, semantic chunking, vector similarity search, and citation grounding.
- **Human-in-the-loop**: Built native LangGraph `interrupt()` risk-gated approval workflow.
- **Cost Engine**: Designed exact token extraction and live pricing calculation per agent execution.
- **Enterprise Web UI**: Created an interactive dark-themed dashboard with live DAG visualization.
- **Evaluation Suite**: Built an automated benchmark suite (`evals/`) measuring routing, completion, and latency.

See [docs/MY_CONTRIBUTIONS.md](docs/MY_CONTRIBUTIONS.md) and [docs/CURRENT_ARCHITECTURE.md](docs/CURRENT_ARCHITECTURE.md) for full attribution and evolution details.

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.