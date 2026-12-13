from fastapi.testclient import TestClient

from app.config import settings
from app.main import app

client = TestClient(app)

SAMPLE_REQUEST = (
    "We need a modern brand redesign and marketing site ready for launch on October 14th. "
    "It should look clean, work smoothly on mobile, and let us update blog posts quickly without a dev."
)


def test_health_endpoint() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_analyze_basic_mode_without_api_key() -> None:
    response = client.post("/analyze", json={"text": SAMPLE_REQUEST})
    assert response.status_code == 200

    data = response.json()
    assert data["mode"] == "basic"
    assert data["notice"] == "AI unavailable, running Basic mode"
    assert isinstance(data["items"], list) and len(data["items"]) > 0
    assert isinstance(data["questions"], list) and len(data["questions"]) > 0
    assert len(data["brief"]["sections"]) == 7

    # Every quoted item must match the exact slice in the original text
    for item in data["items"]:
        if item["quote"] is not None:
            start, end = item["start"], item["end"]
            assert SAMPLE_REQUEST[start:end] == item["quote"]


def test_analyze_rejects_empty_text() -> None:
    response = client.post("/analyze", json={"text": "   \n\t  "})
    assert response.status_code == 422
    assert "empty" in response.json()["detail"].lower()


def test_analyze_rejects_text_over_max_length() -> None:
    too_long = "a" * (settings.max_input_chars + 1)
    response = client.post("/analyze", json={"text": too_long})
    assert response.status_code == 422
    assert str(settings.max_input_chars) in response.json()["detail"]