# API Reference Documentation

## Base URL
`http://localhost:8000/api/v1`

---

## 1. Tasks Endpoints

### `POST /api/v1/tasks`
Create and launch a multi-agent workflow.

**Request Body:**
```json
{
  "prompt": "Compare AWS, Azure and Google Cloud for deploying an AI application considering cost and GPU availability.",
  "task_type": "comparison",
  "risk_level": "low"
}
```

**Response (HTTP 202 Accepted):**
```json
{
  "task_id": "a647d7c1-4328-4e89-9831-294709191024",
  "status": "PENDING",
  "message": "Task queued and multi-agent workflow started."
}
```

---

### `GET /api/v1/tasks/{task_id}`
Retrieve full task state, agent execution audit logs, cost telemetry, and final report.

**Response (HTTP 200 OK):**
```json
{
  "id": "a647d7c1-4328-4e89-9831-294709191024",
  "prompt": "Compare AWS, Azure and Google Cloud...",
  "status": "COMPLETED",
  "task_type": "comparison",
  "risk_level": "low",
  "result": "# Executive Decision Intelligence Report...",
  "agent_logs": [
    {
      "agent": "SupervisorAgent",
      "action": "Selected routing: research -> analysis -> rag -> fact_check -> reviewer -> report",
      "timestamp": "2026-08-15T00:10:00Z"
    }
  ],
  "total_tokens": 1420,
  "estimated_cost": 0.001850,
  "execution_time_ms": 1820.5,
  "confidence_score": 0.95,
  "citations": [],
  "created_at": "2026-08-15T00:09:58Z",
  "updated_at": "2026-08-15T00:10:02Z"
}
```

---

### `POST /api/v1/tasks/{task_id}/approve`
Submit human decision for a task paused at `AWAITING_APPROVAL`.

**Request Body:**
```json
{
  "approved": true,
  "feedback": "Architecture approved for production deployment."
}
```

---

## 2. Document Knowledge Base Endpoints

### `POST /api/v1/documents/upload`
Upload and index a document (`.pdf`, `.docx`, `.txt`, `.md`) for RAG retrieval.

**Multipart Form Data:**
- `file`: binary file upload

**Response (HTTP 201 Created):**
```json
{
  "doc_id": "42618991-8201-419b-8191-008172635102",
  "filename": "cloud_pricing_guide.pdf",
  "chunks_indexed": 8,
  "char_count": 3950,
  "message": "Successfully indexed 8 chunk(s) from 'cloud_pricing_guide.pdf' into RAG knowledge base."
}
```

---

## 3. Metrics & Monitoring Endpoints

### `GET /api/v1/metrics/summary`
Retrieve aggregate system KPIs.

**Response (HTTP 200 OK):**
```json
{
  "total_tasks": 12,
  "completed_tasks": 12,
  "failed_tasks": 0,
  "total_tokens": 18450,
  "total_cost_usd": 0.0241,
  "avg_latency_ms": 1650.4
}
```

---

## 4. WebSocket Streaming

### `WS /ws/tasks/{task_id}`
Connect to receive real-time task status updates and agent execution logs.
