import re
import unicodedata

from app.schemas import (
    AnalysisItem,
    BriefSection,
    ClarifyingQuestion,
    DraftBrief,
)
from app.vague_words import ALL_VAGUE_WORDS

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

DEFAULT_MISSING_QUESTIONS_HI: dict[str, tuple[str, str]] = {
    "scope": (
        "high",
        "शुरुआती स्कोप में कौन से पक्के पेज, स्क्रीन या मुख्य फीचर्स शामिल होंगे?",
    ),
    "deadline": (
        "high",
        "लॉन्च की पक्की तारीख या मुख्य माइलस्टोन डेडलाइन क्या है?",
    ),
    "brand_assets": (
        "high",
        "क्या आपके पास पहले से लोगो, कलर पैलेट, फॉन्ट या ब्रांड गाइडलाइंस मौजूद हैं?",
    ),
    "content_owner": (
        "medium",
        "अंतिम टेक्स्ट, इमेज और मीडिया कौन उपलब्ध कराएगा और स्वीकृत करेगा?",
    ),
    "definition_of_done": (
        "medium",
        "काम पूरा (done) मानने के लिए कौन से चेक, ब्राउज़र या अप्रूवल मानदंड तय हैं?",
    ),
    "constraints": (
        "low",
        "क्या कोई तकनीकी, बजट, होस्टिंग या अनुपालन संबंधी सीमाएँ ध्यान में रखनी हैं?",
    ),
}

DEFAULT_MISSING_QUESTIONS_HINGLISH: dict[str, tuple[str, str]] = {
    "scope": (
        "high",
        "Initial scope mein kaunse exact pages, screens ya core features chahiye?",
    ),
    "deadline": (
        "high",
        "Exact target launch date ya main milestone deadline kya hai?",
    ),
    "brand_assets": (
        "high",
        "Kya aapke paas logo, color palette, fonts ya brand guidelines ready hain?",
    ),
    "content_owner": (
        "medium",
        "Final text, photos aur media kaun share aur approve karega?",
    ),
    "definition_of_done": (
        "medium",
        "Kaam complete (done) maanne ke liye kaunse checks ya final approval criteria honge?",
    ),
    "constraints": (
        "low",
        "Koi technical, budget, hosting ya compliance constraint hai jo humein dhyan rakhna chahiye?",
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


def _normalize_quote_key(quote: str | None) -> str:
    """Normalize Unicode NFC and collapse whitespace for lexicon lookup."""
    if not quote:
        return ""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", quote.strip().lower()))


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


def _question_for_unclear(item: AnalysisItem, language: str = "en") -> tuple[str, str]:
    """Return (priority, question) for an 'unclear' finding."""
    norm_cat = _normalize_category(item.category)
    quote_key = _normalize_quote_key(item.quote)

    if quote_key in ALL_VAGUE_WORDS:
        spec = ALL_VAGUE_WORDS[quote_key]
        priority = (
            "medium"
            if spec.category in {"brand_assets", "scope", "definition_of_done"}
            else "low"
        )
        if language in {"hi", "hinglish"} and spec.question_hi:
            return priority, spec.question_hi
        return priority, spec.question

    priority = (
        "medium"
        if norm_cat in {"brand_assets", "scope", "definition_of_done"}
        else "low"
    )
    quoted_label = f"'{item.quote}'" if item.quote else f"the {norm_cat} details"
    if language == "hi":
        return priority, f"क्या आप {quoted_label} को स्पष्ट कर सकते हैं?"
    if language == "hinglish":
        return priority, f"Kya aap {quoted_label} ko thoda clear kar sakte hain?"
    return priority, f"Can you clarify {quoted_label} ({item.reason})?"


def _question_for_missing(item: AnalysisItem, language: str = "en") -> tuple[str, str]:
    """Return (priority, question) for a 'missing' checklist item."""
    norm_cat = _normalize_category(item.category)
    if language == "hi":
        table = DEFAULT_MISSING_QUESTIONS_HI
    elif language == "hinglish":
        table = DEFAULT_MISSING_QUESTIONS_HINGLISH
    else:
        table = DEFAULT_MISSING_QUESTIONS

    if norm_cat in table:
        return table[norm_cat]

    readable = norm_cat.replace("_", " ")
    if language == "hi":
        return "low", f"'{readable}' के लिए हमें कौन सी जानकारी नोट करनी चाहिए?"
    if language == "hinglish":
        return "low", f"'{readable}' ke liye kaunsi details confirm karni hain?"
    return "low", f"What details should we capture for {readable}?"


def build_questions(
    items: list[AnalysisItem],
    max_questions: int = 10,
    language: str = "en",
) -> list[ClarifyingQuestion]:
    """Generate prioritised clarifying questions from 'unclear' and 'missing' items."""
    candidates: list[ClarifyingQuestion] = []
    seen_questions: set[str] = set()

    for item in items:
        if item.label == "unclear":
            priority, question_text = _question_for_unclear(item, language=language)
        elif item.label == "missing":
            priority, question_text = _question_for_missing(item, language=language)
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