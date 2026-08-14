# System Architecture Specification
## AgentFlow AI — Multi-Agent Research & Decision Intelligence Platform

---

## 1. High-Level Architecture Diagram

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

## 2. Core Architectural Pillars

### 1. Dynamic Directed Acyclic Graph (DAG) Orchestration
Unlike static linear agent chains, AgentFlow AI implements conditional routing based on query complexity, domain intent, and risk level. Simple inquiries execute in 2 hops, while complex architectural comparisons dynamically activate all 7 specialist agents.

### 2. Grounded Document RAG Pipeline
Ingests PDF, DOCX, and text documents, generates dense vector representations with semantic chunking, and provides verbatim citations with confidence indicators in the final decision report.

### 3. Native Human-in-the-Loop Governance
For critical decision workflows (such as cloud migrations or production infrastructure changes), LangGraph `interrupt()` halts graph progression until explicit human approval or rejection is provided via the REST API or UI.

### 4. Observability & Token Cost Accounting
Tracks exact token usage and latency per agent invocation directly from model response metadata, computing live dollar cost using official pricing models for OpenAI and Groq.
