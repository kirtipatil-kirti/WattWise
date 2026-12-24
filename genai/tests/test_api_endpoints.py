"""Integration tests for FastAPI endpoints using TestClient."""

from fastapi.testclient import TestClient

from genai.config import Settings, get_settings
from genai.main import app


def _override_mock_settings() -> Settings:
    return Settings(AI_MOCK_MODE=True)


app.dependency_overrides[get_settings] = _override_mock_settings
client = TestClient(app)


def test_health_endpoint_does_not_leak_secrets():
    resp = client.get("/ai/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["service"] == "wattwise-genai"
    assert data["provider"] == "google-gemini"
    assert data["mode"] == "mock"
    assert "gemini_api_key" not in data
    assert data["datasets_available"]["synthetic_indian"] is True


def test_chat_endpoint_success_and_404():
    resp = client.post(
        "/ai/chat",
        json={
            "household_id": "IN_HOME_001",
            "message": "When do I consume the most electricity?",
            "tariff_per_kwh": 7.5,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["household_id"] == "IN_HOME_001"
    assert body["is_mock_ai"] is True
    assert body["authoritative_metrics"]["overall"]["total_kwh"] > 0

    not_found = client.post(
        "/ai/chat",
        json={"household_id": "UNKNOWN_HOME_999", "message": "Hello"},
    )
    assert not_found.status_code == 404


def test_recommendations_endpoint_success():
    resp = client.post(
        "/ai/recommendations",
        json={"household_id": "IN_HOME_001", "max_recommendations": 3},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["recommendations"]) <= 3
    assert body["recommendations"][0]["supporting_evidence"]


def test_monthly_report_endpoint_success_and_validation_error():
    resp = client.post(
        "/ai/monthly-report",
        json={
            "household_id": "IN_HOME_001",
            "year": 2026,
            "month": 6,
            "tariff_per_kwh": 7.5,
            "include_markdown": True,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["reporting_period"] == "2026-06"
    assert body["previous_month_comparison"] is not None
    assert body["estimated_electricity_cost"] is not None
    assert body["markdown_report"] is not None

    bad_req = client.post(
        "/ai/monthly-report",
        json={"household_id": "IN_HOME_001", "year": 2026, "month": 13},
    )
    assert bad_req.status_code == 422
