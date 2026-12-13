from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.schemas import AnalysisItem

client = TestClient(app)


def test_items_include_rule_field() -> None:
    response = client.post(
        "/analyze",
        json={"text": "We need a modern marketing site by October 14th."},
    )
    assert response.status_code == 200
    data = response.json()
    for item in data["items"]:
        assert item["rule"] is not None


def test_contradictions_detected_for_dates_and_scope_vs_timeline() -> None:
    text = (
        "We need a full redesign and e-commerce store ASAP, launch on October 14th "
        "or maybe November 2nd on a tight budget with a premium feel."
    )
    response = client.post("/analyze", json={"text": text})
    assert response.status_code == 200
    types = {c["type"] for c in response.json()["contradictions"]}
    assert "deadline_conflict" in types
    assert "scope_vs_timeline" in types
    assert "budget_vs_scope" in types


def test_trust_panel_counts_dropped_invented_quotes() -> None:
    text = "We need a marketing site ready for launch on October 14th."
    mocked_ai = [
        AnalysisItem(
            label="confirmed",
            category="deliverable",
            quote="marketing site",
            reason="Valid quote.",
            rule="ai_gemini_proposal",
        ),
        AnalysisItem(
            label="confirmed",
            category="scope",
            quote="Hallucinated native iOS app",
            reason="Not in text.",
            rule="ai_gemini_proposal",
        ),
    ]
    with patch("app.pipeline.propose_items_with_gemini", return_value=mocked_ai):
        response = client.post("/analyze", json={"text": text})

    assert response.status_code == 200
    stats = response.json()["trust_stats"]
    assert stats["dropped"] == 1
    assert stats["proposed"] == stats["verified"] + stats["dropped"]


def test_resolve_endpoint_resolves_missing_categories() -> None:
    original = "We need a modern marketing site by October 14th."
    reply = "Our team will provide the logo, color palette, and final text. Sign-off is Lighthouse 90+."
    response = client.post(
        "/resolve",
        json={"original_text": original, "reply_text": reply},
    )
    assert response.status_code == 200
    data = response.json()
    assert "brand_assets" in data["resolved_categories"]
    assert "content_owner" in data["resolved_categories"]
    assert "definition_of_done" in data["resolved_categories"]