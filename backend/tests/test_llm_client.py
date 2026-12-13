from unittest.mock import patch

from app.llm_client import LLMClientError, propose_items_with_gemini
from app.pipeline import run_analysis_pipeline
from app.schemas import AnalysisItem

SAMPLE_TEXT = "We need a marketing site ready for launch on October 14th."


def test_pipeline_falls_back_to_basic_mode_on_llm_error() -> None:
    with patch(
        "app.pipeline.propose_items_with_gemini",
        side_effect=LLMClientError("Simulated 429 or missing key"),
    ):
        result = run_analysis_pipeline(SAMPLE_TEXT)

    assert result.mode == "basic"
    assert result.notice == "AI unavailable, running Basic mode"
    assert len(result.items) > 0


def test_pipeline_ai_mode_drops_invented_quotes_and_keeps_verified_ones() -> None:
    mocked_ai_proposals = [
        AnalysisItem(
            label="confirmed",
            category="scope",
            quote="marketing site",
            reason="Explicitly stated deliverable.",
        ),
        AnalysisItem(
            label="confirmed",
            category="scope",
            quote="Native iOS app with offline sync",
            reason="Invented quote not in text.",
        ),
    ]

    with patch("app.pipeline.propose_items_with_gemini", return_value=mocked_ai_proposals):
        result = run_analysis_pipeline(SAMPLE_TEXT)

    assert result.mode == "ai"
    assert result.notice is None

    quotes = [item.quote for item in result.items if item.quote is not None]
    assert "marketing site" in quotes
    assert "Native iOS app with offline sync" not in quotes

    for item in result.items:
        if item.quote is not None:
            assert item.start is not None and item.end is not None
            assert SAMPLE_TEXT[item.start : item.end] == item.quote


def test_propose_items_raises_when_api_key_missing() -> None:
    with patch("app.llm_client.settings.gemini_api_key", None):
        try:
            propose_items_with_gemini("Need a website")
            assert False, "Expected LLMClientError when API key is missing"
        except LLMClientError as exc:
            assert "GEMINI_API_KEY" in str(exc)