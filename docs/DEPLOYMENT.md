# Deployment & Operations Guide

## 1. Quick Local Execution (Zero-Docker Mode)

```bash
# 1. Clone repository
git clone https://github.com/snehalghadge59-blip/AgentFlow-AI.git
cd AgentFlow-AI

# 2. Copy environment file
cp .env.example .env

# 3. Install dependencies
pip install -e .

# 4. Start FastAPI server with embedded UI
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload

# Open browser at: http://localhost:8000
```

---

## 2. Production Multi-Container Deployment (Docker Compose)

```bash
# Build and launch all services: FastAPI, Celery, PostgreSQL 15, Redis 7
docker compose up --build -d

# Check service health
docker compose ps

# View live worker logs
docker compose logs -f worker
```

### Exposed Container Ports:
- **FastAPI API & Dashboard UI**: `http://localhost:8000`
- **PostgreSQL Database**: `localhost:5432`
- **Redis Broker / Cache**: `localhost:6379`

---

## 3. Running Automated Tests & Evaluation

```bash
# Run complete test suite (37 tests)
python -m pytest tests/ -v

# Run evaluation benchmark suite
python evals/run.py
```
