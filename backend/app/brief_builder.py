from app.schemas import (
    AnalysisItem,
    BriefSection,
    ClarifyingQuestion,
    DraftBrief,
)
from app.vague_words import VAGUE_WORDS

# Fixed brief section order and mapping from item categories to brief section titles
BRIEF_SECTION_SPECS: list[tuple[str, set[str]]] = [
    ("Deliverable", {"deliverable"}),
    ("Deadline", {"deadline"}),
    ("Scope (pages/features)", {"scope"}),
    ("Brand/design assets", {"brand_assets", "brand"}),
    ("Content owner", {"content_owner", "content"}),
    ("Definition of done", {"definition_of_done", "acceptance"}),
    ("Constraints", {"constraints", "constraint"}),
]

DEFAULT_MISSING_QUESTIONS: dict[str, tuple[str, str]] = {
    "scope": (
        "high",
        "Which specific pages, screens, or core features should be included in the initial scope?",
    ),
    "deadline": (
        "high",
        "What is the exact target launch date or key milestone deadline?",
    ),
    "brand_assets": (
        "high",
        "Do you have an existing logo, color palette, typography, or brand guidelines to share?",
    ),
    "content_owner": (
        "medium",
        "Who on your team will provide and approve the final text, images, and media?",
    ),
    "definition_of_done": (
        "medium",
        "What specific checks, browsers, or sign-off criteria define 'done' for launch?",
    ),
    "constraints": (
        "low",
        "Are there any technical, budget, hosting, or compliance constraints we should account for?",
    ),
}

PRIORITY_RANK: dict[str, int] = {
    "high": 0,
    "medium": 1,
    "low": 2,
}


def _normalize_category(category: str) -> str:
    """Normalize category labels for consistent matching."""
    return category.strip().lower().replace("-", "_").replace(" ", "_")


def build_brief(items: list[AnalysisItem]) -> DraftBrief:
    """Build the draft brief using ONLY 'confirmed' items; mark all else as to_be_confirmed."""
    confirmed_by_section: dict[str, list[str]] = {
        title: [] for title, _ in BRIEF_SECTION_SPECS
    }

    for item in items:
        if item.label != "confirmed":
            continue

        norm_cat = _normalize_category(item.category)
        detail = item.quote if item.quote else item.reason

        for title, matching_categories in BRIEF_SECTION_SPECS:
            if norm_cat in matching_categories:
                if detail and detail not in confirmed_by_section[title]:
                    confirmed_by_section[title].append(detail)
                break

    sections: list[BriefSection] = []
    for title, _ in BRIEF_SECTION_SPECS:
        confirmed_parts = confirmed_by_section[title]
        if confirmed_parts:
            sections.append(
                BriefSection(
                    title=title,
                    content="; ".join(confirmed_parts),
                    status="confirmed",
                )
            )
        else:
            sections.append(
                BriefSection(
                    title=title,
                    content="To be confirmed",
                    status="to_be_confirmed",
                )
            )

    return DraftBrief(sections=sections)


def _question_for_unclear(item: AnalysisItem) -> tuple[str, str]:
    """Return (priority, question) for an 'unclear' finding."""
    norm_cat = _normalize_category(item.category)
    quote_key = (item.quote or "").strip().lower()

    # Check if we have a tailored question in VAGUE_WORDS
    if quote_key in VAGUE_WORDS:
        spec = VAGUE_WORDS[quote_key]
        priority = "medium" if spec.category in {"brand_assets", "scope", "definition_of_done"} else "low"
        return priority, spec.question

    priority = "medium" if norm_cat in {"brand_assets", "scope", "definition_of_done"} else "low"
    quoted_label = f"'{item.quote}'" if item.quote else f"the {norm_cat} details"
    return priority, f"Can you clarify {quoted_label} ({item.reason})?"


def _question_for_missing(item: AnalysisItem) -> tuple[str, str]:
    """Return (priority, question) for a 'missing' checklist item."""
    norm_cat = _normalize_category(item.category)
    if norm_cat in DEFAULT_MISSING_QUESTIONS:
        return DEFAULT_MISSING_QUESTIONS[norm_cat]

    readable = norm_cat.replace("_", " ")
    return "low", f"What details should we capture for {readable}?"


def build_questions(items: list[AnalysisItem], max_questions: int = 10) -> list[ClarifyingQuestion]:
    """Generate prioritised clarifying questions from 'unclear' and 'missing' items."""
    candidates: list[ClarifyingQuestion] = []
    seen_questions: set[str] = set()

    for item in items:
        if item.label == "unclear":
            priority, question_text = _question_for_unclear(item)
        elif item.label == "missing":
            priority, question_text = _question_for_missing(item)
        else:
            continue

        dedupe_key = question_text.strip().lower()
        if dedupe_key in seen_questions:
            continue
        seen_questions.add(dedupe_key)

        candidates.append(
            ClarifyingQuestion(
                priority=priority,  # type: ignore[arg-type]
                question=question_text,
                related_category=_normalize_category(item.category),
            )
        )

    candidates.sort(key=lambda q: PRIORITY_RANK.get(q.priority, 99))
    return candidates[:max_questions]