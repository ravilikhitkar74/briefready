from typing import Literal
from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    """Request payload for POST /analyze."""

    text: str


class ResolveRequest(BaseModel):
    """Request payload for POST /resolve (Reply-to-Resolve)."""

    original_text: str
    reply_text: str


class AnalysisItem(BaseModel):
    """A single confirmed, unclear, or missing finding."""

    label: Literal["confirmed", "unclear", "missing"]
    category: str
    quote: str | None = None
    start: int | None = None
    end: int | None = None
    reason: str
    rule: str | None = None


class ContradictionItem(BaseModel):
    """A detected contradiction or scope-risk tension between two quotes."""

    type: str
    quote_a: str
    quote_b: str
    explanation: str
    severity: Literal["high", "medium", "low"] = "high"


class TrustStats(BaseModel):
    """Quote-verification counters for the Trust Panel."""

    proposed: int = 0
    verified: int = 0
    dropped: int = 0


class ClarifyingQuestion(BaseModel):
    """A prioritised question to ask the client."""

    priority: Literal["high", "medium", "low"]
    question: str
    related_category: str


class BriefSection(BaseModel):
    """One section inside the draft project brief."""

    title: str
    content: str
    status: Literal["confirmed", "to_be_confirmed"]


class DraftBrief(BaseModel):
    """Structured draft brief built from confirmed facts."""

    sections: list[BriefSection] = Field(default_factory=list)


class AnalyzeResponse(BaseModel):
    """Response payload returned by POST /analyze."""

    mode: Literal["ai", "basic"]
    notice: str | None = None
    items: list[AnalysisItem] = Field(default_factory=list)
    questions: list[ClarifyingQuestion] = Field(default_factory=list)
    brief: DraftBrief
    contradictions: list[ContradictionItem] = Field(default_factory=list)
    trust_stats: TrustStats = Field(default_factory=TrustStats)


class ResolveResponse(AnalyzeResponse):
    """Response payload returned by POST /resolve."""

    resolved_categories: list[str] = Field(default_factory=list)
    remaining_questions_count: int = 0