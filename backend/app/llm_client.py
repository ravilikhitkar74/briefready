import json
from typing import Literal

from google import genai
from google.genai import types
from pydantic import BaseModel, Field, ValidationError

from app.config import settings
from app.schemas import AnalysisItem

SYSTEM_INSTRUCTION = """You analyze client project requests for BriefReady.
Return ONLY valid JSON matching the requested schema.
Rules:
1. Extract candidate items with label in {"confirmed", "unclear", "missing"}, category, quote, and reason.
2. For "confirmed" or "unclear" items, copy "quote" CHARACTER-FOR-CHARACTER from the client text. Never paraphrase or invent quotes.
3. For "missing" items, set "quote" to null.
4. Keep "reason" concise and factual."""


class LLMClientError(Exception):
    """Raised when Gemini cannot complete a valid structured response."""


class RawAIItem(BaseModel):
    """Schema requested from Gemini for each proposed item."""

    label: Literal["confirmed", "unclear", "missing"]
    category: str = Field(min_length=1)
    quote: str | None = None
    reason: str = Field(min_length=1)


class RawAIResult(BaseModel):
    """Top-level structured response expected from Gemini."""

    items: list[RawAIItem] = Field(default_factory=list)


def propose_items_with_gemini(text: str) -> list[AnalysisItem]:
    """Call Gemini with structured JSON output and validate returned items."""
    if not settings.gemini_api_key:
        print("GEMINI ERROR: GEMINI_API_KEY is not configured.", flush=True)
        raise LLMClientError("GEMINI_API_KEY is not configured.")

    if not settings.gemini_model:
        print("GEMINI ERROR: GEMINI_MODEL is not configured.", flush=True)
        raise LLMClientError("GEMINI_MODEL is not configured.")

    try:
        client = genai.Client(api_key=settings.gemini_api_key)
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=f"Client request:\n{text}",
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
                response_schema=RawAIResult,
            ),
        )
    except Exception as exc:
        print(
            f"GEMINI ERROR (model={settings.gemini_model}): {exc}",
            flush=True,
        )
        raise LLMClientError(f"Gemini API request failed: {exc}") from exc

    raw_text = getattr(response, "text", None)
    if not raw_text:
        print("GEMINI ERROR: Gemini returned an empty response.", flush=True)
        raise LLMClientError("Gemini returned an empty response.")

    try:
        parsed_json = json.loads(raw_text)
        validated = RawAIResult.model_validate(parsed_json)
    except (json.JSONDecodeError, ValidationError) as exc:
        print(f"GEMINI ERROR (invalid JSON): {exc} | raw={raw_text}", flush=True)
        raise LLMClientError(f"Gemini returned invalid structured JSON: {exc}") from exc

    proposed: list[AnalysisItem] = []
    for item in validated.items:
        proposed.append(
            AnalysisItem(
                label=item.label,
                category=item.category,
                quote=item.quote,
                start=None,
                end=None,
                reason=item.reason,
                rule="ai_gemini_proposal",
            )
        )

    return proposed