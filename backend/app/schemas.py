from typing import Literal
from pydantic import BaseModel, Field

SourceType = Literal["paste", "pdf", "docx", "txt", "md", "chat_thread"]


class AnalyzeRequest(BaseModel):
    """Request payload for POST /analyze."""

    text: str


class ResolveRequest(BaseModel):
    """Request payload for POST /resolve (Reply-to-Resolve)."""

    original_text: str
    reply_text: str


class SourceUnit(BaseModel):
    """One indexed chunk of input text used for provenance tags."""

    id: str
    source_type: SourceType = "paste"
    label: str
    filename: str | None = None
    page: int | None = None
    paragraph: int | None = None
    sender: str | None = None
    timestamp: str | None = None
    order: int = 0
    text: str
    start: int
    end: int


class DocumentIngestMeta(BaseModel):
    """Metadata describing how input text or files were ingested."""

    source_type: SourceType = "paste"
    filename: str | None = None
    total_units: int = 1
    total_pages: int | None = None
    total_chars: int = 0
    truncated: bool = False
    warnings: list[str] = Field(default_factory=list)


class AnalysisItem(BaseModel):
    """A single confirmed, unclear, or missing finding."""

    label: Literal["confirmed", "unclear", "missing"]
    category: str
    quote: str | None = None
    start: int | None = None
    end: int | None = None
    reason: str
    rule: str | None = None
    # Round 3 optional provenance & alignment fields
    source_unit_id: str | None = None
    source_label: str | None = None
    match_type: Literal["exact", "normalized"] | None = None
    superseded_by: str | None = None


class ContradictionItem(BaseModel):
    """A detected contradiction or scope-risk tension between two quotes."""

    type: str
    quote_a: str
    quote_b: str
    explanation: str
    severity: Literal["high", "medium", "low"] = "high"
    # Round 3 optional provenance & update fields
    is_chronological_update: bool = False
    source_a_label: str | None = None
    source_b_label: str | None = None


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
    """Response payload returned by POST /analyze and POST /analyze-file."""

    mode: Literal["ai", "basic"]
    notice: str | None = None
    items: list[AnalysisItem] = Field(default_factory=list)
    questions: list[ClarifyingQuestion] = Field(default_factory=list)
    brief: DraftBrief
    contradictions: list[ContradictionItem] = Field(default_factory=list)
    trust_stats: TrustStats = Field(default_factory=TrustStats)
    # Round 3 optional provenance fields
    source_text: str | None = None
    source_units: list[SourceUnit] = Field(default_factory=list)
    ingest_meta: DocumentIngestMeta | None = None


class ResolveResponse(AnalyzeResponse):
    """Response payload returned by POST /resolve."""

    resolved_categories: list[str] = Field(default_factory=list)
    remaining_questions_count: int = 0