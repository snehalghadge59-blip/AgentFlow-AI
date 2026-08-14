"""Integration tests for FastAPI REST endpoints."""

import io
import uuid
import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient


class TestAPIEndpoints:
    """Test REST API routes."""

    def test_health_check(self, test_client: TestClient):
        response = test_client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"

    def test_create_task_validation_error(self, test_client: TestClient):
        response = test_client.post("/api/v1/tasks", json={})
        assert response.status_code == 422

    @patch("src.api.routes.tasks._run_workflow_background")
    def test_create_task_success(self, mock_bg, test_client: TestClient, sample_prompt: str):
        response = test_client.post(
            "/api/v1/tasks",
            json={"prompt": sample_prompt, "risk_level": "low"}
        )
        assert response.status_code == 202
        data = response.json()
        assert "task_id" in data
        assert data["status"] == "PENDING"

    def test_get_task_not_found(self, test_client: TestClient):
        fake_id = str(uuid.uuid4())
        response = test_client.get(f"/api/v1/tasks/{fake_id}")
        assert response.status_code == 404

    def test_document_upload_and_rag_indexing(self, test_client: TestClient):
        file_content = b"Cloud Architecture Guide: AWS and Azure comparison details."
        file_obj = io.BytesIO(file_content)

        response = test_client.post(
            "/api/v1/documents/upload",
            files={"file": ("cloud_guide.txt", file_obj, "text/plain")}
        )
        assert response.status_code == 201
        data = response.json()
        assert data["chunks_indexed"] >= 1
        assert data["filename"] == "cloud_guide.txt"

    def test_get_system_metrics_summary(self, test_client: TestClient):
        response = test_client.get("/api/v1/metrics/summary")
        assert response.status_code == 200
        data = response.json()
        assert "total_tasks" in data
        assert "total_tokens" in data
        assert "total_cost_usd" in data
