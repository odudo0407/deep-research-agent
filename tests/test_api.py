import sys
from unittest.mock import MagicMock

import pytest

sys.modules["playwright"] = MagicMock()
sys.modules["playwright.async_api"] = MagicMock()


@pytest.fixture
def client():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from api.routes import router

    # Create a test-only app without the playwright lifespan
    test_app = FastAPI(title="Test Deep Research Agent")
    test_app.include_router(router)

    with TestClient(test_app) as c:
        yield c


class TestAPI:
    def test_health(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    def test_start_research(self, client):
        resp = client.post("/research", json={"query": "test query", "max_iterations": 1})
        assert resp.status_code == 202
        data = resp.json()
        assert "research_id" in data
        assert data["query"] == "test query"
        assert data["status"] == "planning"

    def test_get_research_not_found(self, client):
        resp = client.get("/research/nonexistent")
        assert resp.status_code == 404

    def test_get_research_pending(self, client):
        start = client.post("/research", json={"query": "test", "max_iterations": 1})
        rid = start.json()["research_id"]

        resp = client.get(f"/research/{rid}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["research_id"] == rid
        assert data["query"] == "test"

    def test_get_report_not_completed(self, client):
        start = client.post("/research", json={"query": "test", "max_iterations": 1})
        rid = start.json()["research_id"]

        resp = client.get(f"/research/{rid}/report")
        assert resp.status_code == 400

    def test_cancel_research(self, client):
        start = client.post("/research", json={"query": "test", "max_iterations": 1})
        rid = start.json()["research_id"]

        resp = client.delete(f"/research/{rid}")
        assert resp.status_code == 200
        assert resp.json()["research_id"] == rid

    def test_cancel_nonexistent(self, client):
        resp = client.delete("/research/nonexistent")
        assert resp.status_code == 404
